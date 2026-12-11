import time
import os
import sys
from datetime import datetime, date
from auto_mail_agent import send_outreach_batch, monitor_inbox, log, load_config, check_credentials_valid

def autonomous_loop():
    log("==========================================================")
    log(" MOHIT'S AUTONOMOUS CLIENT OUTREACH & INBOX AGENT STARTED")
    log("==========================================================")

    last_send_date = None

    while True:
        try:
            config = load_config()
            is_valid, reason = check_credentials_valid(config)
            
            if not is_valid:
                log(f"[WAITING FOR CONFIG] {reason}")
                log("[*] Please update 'mail_config.json' with your Personal Gmail & 16-char App Password.")
                time.sleep(30)
                continue

            today = date.today()
            # Send one batch per day automatically (e.g. 5-10 emails)
            if last_send_date != today:
                log(f"[*] New day detected ({today}). Initiating daily outreach dispatch...")
                send_outreach_batch(count=config.get("daily_send_limit", 10))
                last_send_date = today

            # Check inbox every 10 minutes
            log("[*] Checking inbox for replies from leads...")
            monitor_inbox()

        except Exception as e:
            log(f"[!] Worker exception: {e}")

        # Sleep for 10 minutes (600s) before next check
        log("[*] Sleeping 10 minutes until next inbox inspection. Press Ctrl+C to stop.")
        time.sleep(600)

if __name__ == "__main__":
    autonomous_loop()
