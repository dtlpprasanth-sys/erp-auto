# FILE: detection_logic.py
# --- FULL CODE FOR NEW FILE ---

from typing import Optional, Dict, Any
from pymongo.database import Database # For type hinting the database connection

# --- Main Entry Point Function ---
def run_all_checks(db: Database, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Runs all detection checks in a specific order and returns the final status.

    This is the primary function to be called from the main application logic.

    Args:
        db: The active PyMongo database connection object.
        invoice_data: A dictionary containing the extracted data from a new invoice.

    Returns:
        A dictionary containing the final 'status' and 'alerts' object.
    """
    # Safety check: If essential data is missing, we can't perform checks.
    if not invoice_data.get("invoice_number") or not invoice_data.get("vendor_name"):
        return {
            "status": "Verified", # Cannot verify, but pass through to avoid errors
            "alerts": {
                "type": "INCOMPLETE_DATA",
                "reason": "Could not perform checks; invoice number or vendor name was missing from AI extraction."
            }
        }
        
    # 1. Check for exact duplicates first. This is the most common issue.
    duplicate_alert = _check_for_duplicate(db, invoice_data)
    if duplicate_alert:
        return {
            "status": "Needs Review",
            "alerts": duplicate_alert
        }
        
    # 2. If it's not a duplicate, proceed to check for more complex fraud risks.
    fraud_alert = _check_for_fraud_risks(db, invoice_data)
    if fraud_alert:
        return {
            "status": "Needs Review",
            "alerts": fraud_alert
        }

    # 3. If no alerts were triggered, the invoice is considered clean.
    return {
        "status": "Verified",
        "alerts": None
    }


# --- Helper Functions for Specific Checks ---

def _check_for_duplicate(db: Database, invoice_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Checks if an identical invoice (same number, same vendor) already exists.

    Args:
        db: The database connection.
        invoice_data: The data for the new invoice.

    Returns:
        An alert dictionary if a duplicate is found, otherwise None.
    """
    try:
        # Query for a document with the same invoice number AND the same vendor name.
        existing_invoice = db.invoices.find_one({
            "invoice_number": invoice_data["invoice_number"],
            "vendor_name": invoice_data["vendor_name"]
        })
        
        if existing_invoice:
            return {
                "type": "DUPLICATE",
                "reason": "An invoice with the same number from this vendor already exists in the system."
            }
    except Exception as e:
        # Log the error if you have a logging system
        print(f"Error during duplicate check: {e}")
    
    return None


def _check_for_fraud_risks(db: Database, invoice_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Runs a series of checks for suspicious patterns that may indicate fraud.

    Args:
        db: The database connection.
        invoice_data: The data for the new invoice.

    Returns:
        An alert dictionary if a fraud risk is found, otherwise None.
    """
    try:
        # Rule 1: Mismatched Vendor for the same Invoice Number
        # This is a major red flag.
        mismatched_invoice = db.invoices.find_one({
            "invoice_number": invoice_data["invoice_number"],
            # Check where the vendor name is NOT ($ne) the one on the new invoice
            "vendor_name": {"$ne": invoice_data["vendor_name"]} 
        })
        
        if mismatched_invoice:
            original_vendor = mismatched_invoice.get('vendor_name', 'Unknown')
            return {
                "type": "FRAUD_RISK",
                "reason": f"This invoice number was previously used by a different vendor: '{original_vendor}'. This is a high-risk indicator."
            }

        # --- Future Enhancement ---
        # Rule 2: Unusual Amount Anomaly (can be added here later)
        # 1. Get historical average for this vendor.
        # 2. Compare new amount to the historical average + standard deviation.
        # 3. If it's an outlier, create an alert.

    except Exception as e:
        print(f"Error during fraud risk check: {e}")

    return None