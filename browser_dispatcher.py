import json
import os
import urllib.parse
import webbrowser
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LEADS_FILE = os.path.join(BASE_DIR, "leads_data.json")

def load_leads():
    with open(LEADS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_leads(leads):
    with open(LEADS_FILE, "w", encoding="utf-8") as f:
        json.dump(leads, f, indent=2, ensure_ascii=False)

def get_next_lead():
    leads = load_leads()
    for l in leads:
        if l.get("primary_email") and (l.get("status") == "Not Contacted" or not l.get("status")):
            return l, leads
    return None, leads

def open_lead_in_gmail(lead=None):
    leads = load_leads()
    if not lead:
        target_lead, _ = get_next_lead()
    else:
        target_lead = lead

    if not target_lead:
        print("[*] No uncontacted leads left!")
        return None

    email = target_lead["primary_email"]
    subject = target_lead["pitch_subject"]
    body = target_lead["pitch_body"]
    company = target_lead["company"]

    # Google Mail Direct Web Compose URL format
    encoded_email = urllib.parse.quote(email)
    encoded_sub = urllib.parse.quote(subject)
    encoded_body = urllib.parse.quote(body)
    
    compose_url = f"https://mail.google.com/mail/?view=cm&fs=1&to={encoded_email}&su={encoded_sub}&body={encoded_body}"

    print(f"\n============================================================")
    print(f" TARGET: {company} ({target_lead.get('role', '')})")
    print(f" EMAIL:  {email}")
    print(f" TOPIC:  {target_lead.get('category_title', '')}")
    print(f"============================================================")
    print(f"[*] Opening Gmail Compose window with pre-filled pitch...")
    
    webbrowser.open(compose_url)
    
    # Mark as contacted in database
    target_lead["status"] = "Contacted"
    target_lead["contacted_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_leads(leads)
    
    print(f"[+] Marked {company} as Contacted in leads database.")
    print(f"[*] Look at your browser: the email is already completely written!")
    print(f"[*] Just click 'Send' (or press Ctrl+Enter) in Gmail!")
    return target_lead

if __name__ == "__main__":
    open_lead_in_gmail()
