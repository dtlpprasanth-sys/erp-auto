import imaplib
import email
import os
import base64
from datetime import datetime, timedelta, timezone
from pymongo import MongoClient
from dotenv import load_dotenv
import fitz  # PyMuPDF for PDF
from PIL import Image
import pytesseract
from io import BytesIO
import requests
import json

load_dotenv()

EMAIL = os.getenv("EMAIL_ADDRESS")
PASSWORD = os.getenv("EMAIL_PASSWORD")
MONGO_URI = os.getenv("MONGO_URI")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
DB_NAME = "erp_auto"

# Connect MongoDB
client = MongoClient(MONGO_URI)
db = client[DB_NAME]

GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent"
ERP_KEYWORDS = ["invoice", "quotation", "po", "purchase order", "rfq"]

def is_erp_subject(subject: str):
    subject = subject.lower()
    return any(keyword in subject for keyword in ERP_KEYWORDS)

def extract_text_from_pdf(data: bytes) -> str:
    try:
        text = ""
        doc = fitz.open(stream=data, filetype="pdf")
        for page in doc:
            text += page.get_text()
        return text
    except Exception as e:
        print(f"❌ PDF extraction error: {e}")
        return ""

def extract_text_from_image(data: bytes) -> str:
    try:
        image = Image.open(BytesIO(data))
        return pytesseract.image_to_string(image)
    except Exception as e:
        print(f"❌ Image OCR error: {e}")
        return ""

def analyze_text(text: str) -> dict:
    if not GEMINI_API_KEY:
        print("❌ Missing GEMINI_API_KEY.")
        return {}

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": GEMINI_API_KEY
    }

    prompt = f"""
You are an AI that extracts ERP-related fields. Detect document type (Invoice, Quotation, PO, RFQ) and return clean JSON.

Examples:

Invoice:
{{
  "document_type": "Invoice",
  "invoice_number": "INV-001",
  "company_name": "ABC Corp",
  "total_amount": "$1500",
  "reference_no": "PO123"
}}

Quotation:
{{
  "document_type": "Quotation",
  "quotation_number": "QTN-2023-045",
  "company_name": "XYZ Ltd",
  "total_amount": "₹55,000",
  "client_name": "Big Co"
}}

Now extract from this:
{text}
"""

    payload = { "contents": [ { "parts": [ { "text": prompt } ] } ] }

    try:
        res = requests.post(GEMINI_API_URL, headers=headers, data=json.dumps(payload))
        result = res.json()

        if "candidates" not in result:
            print("⚠️ Gemini response missing candidates.")
            return {}

        content = result["candidates"][0]["content"]["parts"][0]["text"]
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            print("⚠️ Gemini response not valid JSON:\n", content)
            return {}

    except Exception as e:
        print(f"❌ Gemini error: {e}")
        return {}

def fetch_emails():
    try:
        print("📬 Connecting to Gmail...")
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(EMAIL, PASSWORD)

        since_time = (datetime.now(timezone.utc) - timedelta(hours=5)).strftime("%d-%b-%Y")
        mail.select("INBOX")
        result, data = mail.search(None, f'(SINCE "{since_time}")')

        if result != "OK":
            print("❌ Failed to search INBOX.")
            return

        email_ids = data[0].split()
        print(f"📥 Found {len(email_ids)} emails in last 5 hours.")

        for eid in email_ids[::-1]:
            res, msg_data = mail.fetch(eid, "(RFC822)")
            if res != "OK":
                continue

            msg = email.message_from_bytes(msg_data[0][1])
            subject = msg["Subject"] or ""
            sender = msg.get("From")
            date = msg.get("Date")

            if not is_erp_subject(subject):
                print(f"⏩ Skipping non-ERP email: {subject}")
                continue

            print(f"📨 Processing ERP Email: {subject}")
            content = ""

            if msg.is_multipart():
                for part in msg.walk():
                    ctype = part.get_content_type()
                    if ctype == "text/plain":
                        charset = part.get_content_charset() or "utf-8"
                        content = part.get_payload(decode=True).decode(charset, errors="ignore")
                    elif "application/pdf" in ctype:
                        content = extract_text_from_pdf(part.get_payload(decode=True))
                    elif "image" in ctype:
                        content = extract_text_from_image(part.get_payload(decode=True))
            else:
                content = msg.get_payload(decode=True).decode("utf-8", errors="ignore")

            if not content.strip():
                print("⚠️ No content found.")
                continue

            extracted = analyze_text(content)
            if extracted:
                extracted["source"] = {
                    "subject": subject,
                    "from": sender,
                    "date": date,
                }
                col_name = extracted.get("document_type", "unknown").lower().replace(" ", "_")
                db[col_name].insert_one(extracted)
                print(f"✅ Stored in MongoDB collection: {col_name}")
            else:
                print("⚠️ Skipped: No structured data.")

    except Exception as e:
        print(f"❌ IMAP error: {e}")


if __name__ == "__main__":
    fetch_emails()
