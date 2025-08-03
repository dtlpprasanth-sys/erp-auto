# email_fetcher.py

import imaplib
import email
from datetime import datetime, timedelta
import os
import json
from dotenv import load_dotenv 
from pymongo import MongoClient

load_dotenv()  



# No longer need get_mongo_collection here, simplifying the file
# from database import get_mongo_collection 

ERP_KEYWORDS = ["invoice", "po", "purchase order", "quotation", "rfq", "Request For Quote","erp"]

def is_erp_subject(subject: str):
    return any(k in subject.lower() for k in ERP_KEYWORDS)

def get_email_body(msg):
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain" and not part.get('Content-Disposition'):
                return part.get_payload(decode=True).decode(errors='ignore')
    else:
        return msg.get_payload(decode=True).decode(errors='ignore')
    return ""

def get_email_attachments(msg):
    attachments = []
    for part in msg.walk():
        if part.get_content_maintype() == 'multipart' or part.get('Content-Disposition') is None:
            continue
        filename = part.get_filename()
        if filename:
            attachments.append({
                'filename': filename,
                'data': part.get_payload(decode=True)
            })
    return attachments

def fetch_recent_emails(days=2, mailbox="inbox"):
    EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
    IMAP_SERVER = "imap.gmail.com"
    
    # --- THIS IS THE CRUCIAL FIX ---
    # It tries different standard names for mailboxes to avoid the SELECT error.
    if mailbox == "sent":
        mailbox_names_to_try = ["[Gmail]/Sent Mail", "Sent"]
    else:
        mailbox_names_to_try = ["INBOX"]

    try:
        mail = imaplib.IMAP4_SSL(IMAP_SERVER)
        mail.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        
        selected_mailbox = False
        for mbox in mailbox_names_to_try:
            try:
                # Using quotes around the mailbox name increases compatibility
                status, _ = mail.select(f'"{mbox}"')
                if status == 'OK':
                    selected_mailbox = True
                    print(f"✅ Successfully selected mailbox: {mbox}")
                    break
            except Exception:
                print(f"ℹ️ Could not select mailbox '{mbox}', trying next...")

        if not selected_mailbox:
            print(f"❌ Critical Error: Could not select any of the mailboxes: {mailbox_names_to_try}. Please check your email account's folder names.")
            mail.logout()
            return []

        since = datetime.now() - timedelta(days=days)
        date_str = since.strftime("%d-%b-%Y")
        status, data = mail.search(None, f'(SINCE "{date_str}")')
        
        if status != 'OK' or not data[0]:
            print(f"ℹ️ No new emails found in the selected mailbox.")
            mail.logout()
            return []

        # Limit the number of emails to process at once to avoid timeouts
        email_ids = data[0].split()
        messages = []
        # Fetch the latest 25 emails
        for eid in reversed(email_ids[-25:]):
            _, msg_data = mail.fetch(eid, "(RFC822)")
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    messages.append(msg)
        mail.logout()
        print(f"✅ Fetched {len(messages)} email(s) from {mbox}.")
        return messages
    except Exception as e:
        print(f"❌ IMAP connection error: {e}")
        return []