# erp_analyzer.py

import os
import json
import re
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

# Configure Gemini AI
genai.configure(api_key=os.getenv("GOOGLE_API_KEY_3"))
model = genai.GenerativeModel('models/gemini-1.5-flash')

def extract_json_from_text(text):
    """
    Extracts the first JSON object from a given text.
    """
    try:
        match = re.search(r'{.*}', text, re.DOTALL)
        if match:
            json_string = match.group(0)
            return json.loads(json_string)
    except json.JSONDecodeError:
        print("⚠️ Warning: Could not decode JSON from extracted text.")
    except Exception as e:
        print(f"❌ Error during JSON extraction: {e}")
    return None

def build_prompt(text):
    """
    Builds the prompt with ERP schemas and input text.
    """
    schemas = """
You are an intelligent ERP document extractor.

From the given text/email/PDF content, identify if it’s one of the following types:
- RFQ (Request for Quotation)
- PO (Purchase Order)
- Quotation

Then extract the relevant fields into a JSON object based on the type.

### RFQ Fields:
{
  "type": "RFQ",
  "company_name": "",
  "requester_name": "",
  "email": "",
  "rfq_number": "",
  "due_date": "",
  "requested_items": [
    {
      "item_name": "",
      "quantity": "",
      "unit": ""
    }
  ],
  "rfq_portal_link": "",
  "additional_notes": ""
}

### Purchase Order Fields:
{
  "type": "Purchase Order",
  "po_number": "",
  "po_date": "",
  "buyer_company": "",
  "buyer_contact_email": "",
  "items": [
    {
      "item_name": "",
      "quantity": "",
      "unit": "",
      "specifications": ""
    }
  ],
  "delivery_address": "",
  "billing_address": "",
  "remarks": ""
}

### Quotation Fields:
{
  "type": "Quotation",
  "quotation_number": "",
  "quotation_date": "",
  "seller_company": "",
  "contact_email": "",
  "items": [
    {
      "item_name": "",
      "quantity": "",
      "unit_price": "",
      "tax_percent": "",
      "total_price": ""
    }
  ],
  "payment_terms": "",
  "validity": "",
  "delivery_terms": "",
  "additional_notes": ""
}

Return only the appropriate JSON object. If the input is not an ERP document, return: { "type": "Not ERP" }
"""
    return f"{schemas}\n\nText to analyze:\n---\n{text}\n---"

def analyze_erp_document(text):
    """
    Analyzes the provided text using Gemini to extract ERP data.
    """
    try:
        if len(text) > 15000:
            text = text[:15000]  # Truncate to stay under token limits

        prompt = build_prompt(text)
        response = model.generate_content(prompt)

        if not hasattr(response, 'text'):
            print("❌ No valid text response from Gemini.")
            return None

        analyzed_data = extract_json_from_text(response.text)

        if analyzed_data and analyzed_data.get("type") == "Not ERP":
            print("ℹ️ Document identified as Not ERP.")
            return None

        return analyzed_data

    except Exception as e:
        print(f"❌ Error during ERP analysis: {e}")
        return None

for m in genai.list_models():
    print(m.name)

# For quick test
# if __name__ == "__main__":
#     sample = "Sample email or document content..."
#     print(json.dumps(analyze_erp_document(sample), indent=2))
