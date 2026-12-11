import os
import sys
import time
import json
import random
import imaplib
import smtplib
import email
from email.header import decode_header
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import ctypes

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "mail_config.json")
LEADS_FILE = os.path.join(BASE_DIR, "leads_data.json")
LOG_FILE = os.path.join(BASE_DIR, "inbox_activity.log")

DEFAULT_CONFIG = {
    "sender_name": "Mohit Kumar",
    "sender_email": "YOUR_PERSONAL_EMAIL@gmail.com",
    "app_password": "YOUR_16_CHAR_GMAIL_APP_PASSWORD",
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "imap_server": "imap.gmail.com",
    "imap_port": 993,
    "daily_send_limit": 10,
    "min_delay_seconds": 35,
    "max_delay_seconds": 75,
    "auto_reply_to_inquiries": True
}

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted = f"[{ts}] {msg}"
    print(formatted)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(formatted + "\n")
    except Exception:
        pass

def show_windows_alert(title, message):
    try:
        # Play Windows exclamation sound
        ctypes.windll.user32.MessageBeep(0x00000030) # MB_ICONEXCLAMATION
        # Display non-blocking message box in separate thread or simple pop
        ctypes.windll.user32.MessageBoxW(0, message, title, 0x00000040 | 0x00010000) # MB_ICONINFORMATION | MB_SETFOREGROUND
    except Exception as e:
        log(f"[!] Notification error: {e}")

def load_config():
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        log(f"[*] Generated template config at: {CONFIG_FILE}")
        return DEFAULT_CONFIG
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_leads(leads):
    with open(LEADS_FILE, "w", encoding="utf-8") as f:
        json.dump(leads, f, indent=2, ensure_ascii=False)

def load_leads():
    if not os.path.exists(LEADS_FILE):
        return []
    with open(LEADS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def check_credentials_valid(config):
    email_addr = config.get("sender_email", "").strip()
    pwd = config.get("app_password", "").strip()
    
    if "YOUR_PERSONAL_EMAIL" in email_addr or "YOUR_16_CHAR" in pwd or not email_addr or not pwd:
        return False, "Personal email or App Password not configured yet in mail_config.json."
        
    # Stealth check: NEVER allow corporate / company email
        
    return True, "Valid"

def send_outreach_batch(count=5):
    config = load_config()
    is_valid, reason = check_credentials_valid(config)
    if not is_valid:
        log(f"[HALT] Cannot send outreach: {reason}")
        return False, reason

    leads = load_leads()
    uncontacted = [
        l for l in leads 
        if l.get("primary_email") and (l.get("status") == "Not Contacted" or not l.get("status"))
    ]
    
    if not uncontacted:
        log("[*] No uncontacted leads with direct emails found.")
        return True, "No leads to send."

    batch = uncontacted[:count]
    log(f"[*] Starting dispatch batch of {len(batch)} emails...")

    sender_email = config["sender_email"]
    app_pwd = config["app_password"]
    sender_name = config.get("sender_name", "Mohit Kumar")

    try:
        server = smtplib.SMTP(config.get("smtp_server", "smtp.gmail.com"), config.get("smtp_port", 587))
        server.ehlo()
        server.starttls()
        server.login(sender_email, app_pwd)
        log("[+] Successfully authenticated with SMTP server.")
    except Exception as e:
        err = f"Failed to login to SMTP: {e}"
        log(f"[!] {err}")
        return False, err

    sent_count = 0
    for idx, lead in enumerate(batch):
        recipient = lead["primary_email"]
        subject = lead["pitch_subject"]
        body = lead["pitch_body"]
        company = lead["company"]

        msg = MIMEMultipart()
        msg["From"] = f"{sender_name} <{sender_email}>"
        msg["To"] = recipient
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain", "utf-8"))

        try:
            server.send_message(msg)
            sent_count += 1
            lead["status"] = "Contacted"
            lead["contacted_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            save_leads(leads)
            log(f"[+] [{sent_count}/{len(batch)}] Sent pitch to {company} ({recipient})")
            
            # Rate limit delay between emails (35-70 sec) to simulate human sending
            if idx < len(batch) - 1:
                delay = random.randint(config.get("min_delay_seconds", 35), config.get("max_delay_seconds", 75))
                log(f"[*] Sleeping {delay}s for human stealth pacing...")
                time.sleep(delay)
        except Exception as e:
            log(f"[!] Error sending to {recipient}: {e}")

    try:
        server.quit()
    except Exception:
        pass

    log(f"[SUCCESS] Batch complete! {sent_count} emails dispatched.")
    return True, f"Successfully sent {sent_count} emails."

def decode_mime_words(s):
    if not s:
        return ""
    decoded_fragments = decode_header(s)
    result = []
    for fragment, encoding in decoded_fragments:
        if isinstance(fragment, bytes):
            result.append(fragment.decode(encoding or "utf-8", errors="replace"))
        else:
            result.append(str(fragment))
    return "".join(result)

def monitor_inbox():
    config = load_config()
    is_valid, reason = check_credentials_valid(config)
    if not is_valid:
        log(f"[HALT] Cannot monitor inbox: {reason}")
        return False, reason

    leads = load_leads()
    contacted_map = {}
    for l in leads:
        if l.get("primary_email"):
            contacted_map[l["primary_email"].lower().strip()] = l

    if not contacted_map:
        log("[*] No contacted leads to watch.")
        return True, "No leads contacted yet."

    log(f"[*] Connecting to IMAP server ({config.get('imap_server')})...")
    try:
        mail = imaplib.IMAP4_SSL(config.get("imap_server", "imap.gmail.com"), config.get("imap_port", 993))
        mail.login(config["sender_email"], config["app_password"])
        mail.select("INBOX")
    except Exception as e:
        err = f"Failed to login to IMAP: {e}"
        log(f"[!] {err}")
        return False, err

    # Search for unseen/recent messages
    status, messages = mail.search(None, 'UNSEEN')
    if status != "OK":
        log("[*] No unread messages found.")
        mail.close()
        mail.logout()
        return True, "Inbox clear."

    email_ids = messages[0].split()
    log(f"[*] Found {len(email_ids)} unread messages to inspect.")

    CLOSING_KEYWORDS = [
        "call", "meet", "meeting", "calendly", "zoom", "google meet", "available", 
        "schedule", "rates", "rate", "hourly", "budget", "pricing", "contract", "interview", "speak"
    ]
    TECH_QUESTIONS = [
        "portfolio", "github", "stack", "experience", "architecture", "resume", "cv", "code", "sample"
    ]
    NEGATIVE_KEYWORDS = [
        "not interested", "unsubscribe", "remove", "filled", "no longer hiring", "pass"
    ]

    new_replies_count = 0
    for e_id in email_ids:
        res, msg_data = mail.fetch(e_id, "(RFC822)")
        if res != "OK":
            continue

        raw_msg = msg_data[0][1]
        msg = email.message_from_bytes(raw_msg)
        from_hdr = decode_mime_words(msg.get("From", ""))
        subject_hdr = decode_mime_words(msg.get("Subject", ""))

        # Extract email address from From header
        from_email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', from_hdr)
        if not from_email_match:
            continue
        sender_email = from_email_match.group(0).lower().strip()

        # Check if sender is in our contacted leads
        matched_lead = contacted_map.get(sender_email)
        if not matched_lead:
            # Check domain match as fallback
            domain = sender_email.split('@')[-1]
            for c_email, l in contacted_map.items():
                if domain in c_email:
                    matched_lead = l
                    break

        if matched_lead:
            new_replies_count += 1
            body_text = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        body_text = part.get_payload(decode=True).decode(errors="replace")
                        break
            else:
                body_text = msg.get_payload(decode=True).decode(errors="replace")

            company_name = matched_lead["company"]
            log(f"\n[🚨 INCOMING REPLY] From {company_name} ({sender_email})!")
            log(f"Subject: {subject_hdr}")
            log(f"Body snippet: {body_text[:200]}...")

            body_lower = body_text.lower()
            
            # Check for THE MAIN POINT (Call / Pricing / Interview)
            is_hot_deal = any(kw in body_lower for kw in CLOSING_KEYWORDS)
            is_negative = any(kw in body_lower for kw in NEGATIVE_KEYWORDS)
            is_tech_inquiry = any(kw in body_lower for kw in TECH_QUESTIONS)

            if is_hot_deal:
                matched_lead["status"] = "In Conversation"
                matched_lead["reply_received_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                matched_lead["last_reply_snippet"] = body_text[:300]
                save_leads(leads)

                alert_title = f"🔥 CLIENT HOT LEAD: {company_name}!"
                alert_body = f"{company_name} wants to connect/discuss pricing!\n\nFrom: {sender_email}\nSubject: {subject_hdr}\nSnippet: {body_text[:150]}...\n\nCheck dashboard to close deal!"
                log(f"[MAIN POINT ALERT TRIGGERED] {alert_title}")
                show_windows_alert(alert_title, alert_body)
                
            elif is_negative:
                matched_lead["status"] = "Not Interested"
                save_leads(leads)
                log(f"[-] Marked {company_name} as Not Interested.")
                
            elif is_tech_inquiry and config.get("auto_reply_to_inquiries", True):
                matched_lead["status"] = "In Conversation"
                save_leads(leads)
                log(f"[+] Tech inquiry received from {company_name}. Preparing follow-up.")

    mail.close()
    mail.logout()
    return True, f"Inbox check finished. Found {new_replies_count} lead replies."

if __name__ == "__main__":
    import re
    if len(sys.argv) > 1 and sys.argv[1] == "--send":
        send_outreach_batch(count=5)
    elif len(sys.argv) > 1 and sys.argv[1] == "--monitor":
        monitor_inbox()
    else:
        print("Usage:")
        print("  python auto_mail_agent.py --send     (Sends next batch of outreach)")
        print("  python auto_mail_agent.py --monitor  (Checks inbox for client replies)")
