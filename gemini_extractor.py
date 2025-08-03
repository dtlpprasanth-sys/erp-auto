# gemini_extractor.py

import os
import json
import re
import google.generativeai as genai

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is not set in environment variables")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

# --- FIX: Updated the entire prompt with the new, detailed schemas ---
ERP_EXTRACTION_PROMPT = """
You are an intelligent ERP document extractor. From the given text, identify if it’s an RFQ, Purchase Order, Quotation, or Invoice.
Extract the relevant fields into a single, valid JSON object based on the type. Use "N/A" for any fields you cannot find. Do not add explanations or markdown.

### Purchase Order Fields:
{
  "document_type": "Purchase Order",
  "po_number": "N/A",
  "po_date": "N/A",
  "supplier_details": {
    "company_name": "N/A",
    "contact_email": "N/A"
  },
  "items": [
    {
      "item_code": "N/A",
      "description": "N/A",
      "quantity": 0,
      "unit_price": 0.0,
      "line_total": 0.0
    }
  ],
  "financials": {
    "subtotal": 0.0,
    "tax_amount": 0.0,
    "shipping_cost": 0.0,
    "total_amount": 0.0,
    "currency": "N/A"
  },
  "delivery_address": "N/A",
  "payment_terms": "N/A"
}

### Invoice Fields:
{
  "document_type": "Invoice",
  "invoice_number": "N/A",
  "invoice_date": "N/A",
  "due_date": "N/A",
  "po_reference_number": "N/A",
  "vendor_details": {
    "company_name": "N/A",
    "tax_id": "N/A"
  },
  "customer_details": {
    "company_name": "N/A",
    "billing_address": "N/A"
  },
  "line_items": [
    {
      "description": "N/A",
      "quantity": 0,
      "unit_price": 0.0,
      "line_total": 0.0
    }
  ],
  "financials": {
    "subtotal": 0.0,
    "tax_amount": 0.0,
    "total_amount": 0.0,
    "balance_due": 0.0,
    "currency": "N/A"
  },
  "status": "Awaiting Payment"
}

### Quotation Fields:
{
  "document_type": "Quotation",
  "quotation_number": "N/A",
  "quotation_date": "N/A",
  "valid_until": "N/A",
  "prepared_for": {
    "company_name": "N/A",
    "contact_person": "N/A"
  },
  "line_items": [
    { "description": "N/A", "quantity": 0, "unit_price": 0.0, "line_total": 0.0 }
  ],
  "financials": {
    "total_amount": 0.0,
    "currency": "N/A"
  },
  "status": "Sent"
}

### RFQ Fields:
{
    "document_type": "RFQ",
    "rfq_number": "N/A",
    "issue_date": "N/A",
    "submission_deadline": "N/A",
    "requested_items": [
        {
            "item_name": "N/A",
            "quantity": 0,
            "required_specifications": "N/A"
        }
    ]
}

If the document is not a recognized ERP type, return:
{ "document_type": "Other" }

Here is the text to analyze:
"""

def analyze_erp_document(text):
    try:
        # Truncate long text to avoid hitting token limits
        if len(text) > 15000:
            text = text[:15000]

        prompt = ERP_EXTRACTION_PROMPT + "\n" + text.strip()
        response = model.generate_content(prompt)

        if not response.candidates:
            print("⚠️ Gemini response missing candidates.")
            return None

        raw_text = response.text.strip()
        match = re.search(r'\{.*\}', raw_text, re.DOTALL)
        if match:
            json_string = match.group(0)
            return json.loads(json_string)
        else:
            print(f"⚠️ Could not find a JSON object in the response: {raw_text}")
            return None
    except json.JSONDecodeError as e:
        print(f"❌ Gemini JSON decoding failed: {e}. Response was: {raw_text}")
        return None
    except Exception as e:
        print(f"❌ Gemini extraction failed: {e}")
        return None