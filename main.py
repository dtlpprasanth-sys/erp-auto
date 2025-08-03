# FILE: main.py
# --- FULL UPDATED CODE ---

from fastapi import Query
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from email_fetcher import fetch_recent_emails, is_erp_subject, get_email_body, get_email_attachments
from gemini_extractor import analyze_erp_document
from ocr_utils import extract_text_from_attachment
from database import get_mongo_collection, connect_to_mongodb, get_db ## NEW ## Make sure you import get_db
from datetime import datetime, timedelta
import uuid
from email.utils import parsedate_to_datetime

## NEW ## Import the new detection logic module
from detection_logic import run_all_checks

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

COLLECTION_MAP = {"Invoice": "invoices", "Purchase Order": "purchase_orders", "Quotation": "quotations", "RFQ": "rfqs"}
def mark_as_processed(message_id: str): get_mongo_collection("processed_log").update_one({"_id": message_id}, {"$set": {"timestamp": datetime.utcnow()}}, upsert=True)
def has_been_processed(message_id: str): return get_mongo_collection("processed_log").find_one({"_id": message_id}) is not None

@app.get("/", response_class=RedirectResponse)
async def root(): return RedirectResponse(url="/dashboard")

@app.get("/dashboard", response_class=HTMLResponse)
async def serve_dashboard_page(request: Request): return templates.TemplateResponse("dashboard.html", {"request": request})

@app.get("/api/documents/{doc_type}", response_class=JSONResponse)
def get_document_list(
    doc_type: str,
    search: str = None,
    status: str = None
):
    collection_name_map = {"invoices": "invoices", "purchase_orders": "purchase_orders", "quotations": "quotations", "rfqs": "rfqs"}
    if doc_type not in collection_name_map:
        raise HTTPException(status_code=404, detail="Document type not found")
    
    collection_name = collection_name_map[doc_type]
    
    try:
        collection = get_mongo_collection(collection_name)
        
        query_filter = {}
        if search:
            search_regex = {'$regex': search, '$options': 'i'}
            query_filter['$or'] = [
                {'invoice_number': search_regex},
                {'po_number': search_regex},
                {'quotation_number': search_regex},
                {'rfq_number': search_regex},
                {'vendor_details.company_name': search_regex},
                {'supplier_details.company_name': search_regex},
                {'customer_details.company_name': search_regex},
                {'prepared_for.company_name': search_regex},
                {'source_metadata.email_subject': search_regex},
            ]
        
        if status:
            query_filter['status'] = status
            
        documents = [doc for doc in collection.find(query_filter).sort("source_metadata.email_received_date", -1)]
        for doc in documents: doc["_id"] = str(doc["_id"])
        return documents
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database Error: {str(e)}")

@app.get("/api/invoices/summary", response_class=JSONResponse)
def get_invoice_summary():
    # ... (this function remains unchanged)
    try:
        invoices_collection = get_mongo_collection("invoices")
        now = datetime.utcnow()
        boundaries = [now - timedelta(days=9999), now - timedelta(days=90), now - timedelta(days=60), now - timedelta(days=30), now, now + timedelta(days=365)]
        pipeline = [{'$facet': {'kpi_metrics': [{'$group': {'_id': None, 'total_invoices': {'$sum': 1}, 'total_amount': {'$sum': '$financials.total_amount'}, 'pending_amount': {'$sum': {'$cond': [{'$ne': ['$status', 'Paid']}, '$financials.balance_due', 0]}}}}], 'overdue_count': [{'$match': {'due_date': {'$lt': now.isoformat()}, 'status': {'$ne': 'Paid'}}}, {'$count': 'count'}], 'aging_report': [{'$match': {'status': {'$ne': 'Paid'}}}, {'$bucket': {'groupBy': {'$dateFromString': {'dateString': '$due_date', 'onError': now}}, 'boundaries': boundaries, 'default': 'Future', 'output': {'count': {'$sum': 1}, 'total_balance': {'$sum': '$financials.balance_due'}}}}]}}]
        summary_data = list(invoices_collection.aggregate(pipeline))
        if not summary_data or not summary_data[0].get('kpi_metrics'): return {"total_invoices": 0, "total_amount": 0, "pending_amount": 0, "overdue_invoices": 0, "aging_report": []}
        result, kpi = summary_data[0], summary_data[0]['kpi_metrics'][0]
        overdue = result.get('overdue_count', [{}])[0].get('count', 0)
        category_map = {boundaries[0]: "90+ Days", boundaries[1]: "61-90 Days", boundaries[2]: "31-60 Days", boundaries[3]: "1-30 Days", boundaries[4]: "Current"}
        formatted_aging = [ {"category": category_map.get(b['_id']), "count": b['count'], "total_balance": b['total_balance']} for b in result.get('aging_report', []) if category_map.get(b['_id']) ]
        return {"total_invoices": kpi.get('total_invoices', 0), "total_amount": kpi.get('total_amount', 0), "pending_amount": kpi.get('pending_amount', 0), "overdue_invoices": overdue, "aging_report": formatted_aging}
    except Exception as e: raise HTTPException(status_code=500, detail=f"Aggregation Error: {str(e)}")

@app.get("/api/charts/monthly_summary", response_class=JSONResponse)
def get_monthly_summary():
    # ... (this function remains unchanged)
    try:
        invoices_collection = get_mongo_collection("invoices")
        pipeline = [{'$project': {'year_month': {'$dateToString': {'format': "%Y-%m", 'date': {'$dateFromString': {'dateString': '$invoice_date', 'onError': datetime.utcnow()}}}}, 'total_amount': '$financials.total_amount'}}, {'$group': {'_id': '$year_month', 'monthly_total': {'$sum': '$total_amount'}}}, {'$sort': {'_id': 1}}]
        results = list(invoices_collection.aggregate(pipeline))
        return {"payables": {"labels": [r['_id'] for r in results], "data": [r['monthly_total'] for r in results]}}
    except Exception as e: raise HTTPException(status_code=500, detail=f"Chart Data Error: {str(e)}")

@app.post("/fetch-emails", response_class=JSONResponse)
def trigger_fetch_and_process_emails():
    processed_count = _fetch_and_process_emails_logic()
    return {"message": f"Processing complete. Stored {processed_count} new ERP documents."}

# --- THIS IS THE KEY FUNCTION THAT HAS BEEN MODIFIED ---
def _fetch_and_process_emails_logic():
    ## NEW ## Get the database connection object. This is needed for our checks.
    db = get_db()
    
    all_emails = fetch_recent_emails(days=2, mailbox="inbox") + fetch_recent_emails(days=2, mailbox="sent")
    processed_count = 0
    if not all_emails: return 0
    
    for email_msg in all_emails:
        message_id = email_msg.get('Message-ID', str(uuid.uuid4()))
        if has_been_processed(message_id): continue
        
        subject = email_msg.get('subject', '')
        if not is_erp_subject(subject):
            mark_as_processed(message_id)
            continue
            
        analyzed_data, raw_text, original_filename = (None, "", "Email Body")
        
        body_text = get_email_body(email_msg)
        if body_text and len(body_text) > 100:
            raw_text = body_text
            analyzed_data = analyze_erp_document(raw_text)
            
        if not analyzed_data or analyzed_data.get("document_type") == "Other":
            attachments = get_email_attachments(email_msg)
            for attach in attachments:
                original_filename = attach['filename']
                text_from_attachment = extract_text_from_attachment(attach['data'], original_filename)
                if text_from_attachment and len(text_from_attachment) > 50:
                    raw_text = text_from_attachment
                    analyzed_data = analyze_erp_document(raw_text)
                    if analyzed_data and analyzed_data.get("document_type") in COLLECTION_MAP.keys(): break
                        
        doc_type = analyzed_data.get("document_type") if analyzed_data else None
        
        if doc_type and doc_type in COLLECTION_MAP.keys():
            ## NEW ## Before saving, run the detection checks
            detection_results = run_all_checks(db, analyzed_data)
            
            # Prepare the final document dictionary for insertion
            collection_name = COLLECTION_MAP[doc_type]
            collection = get_mongo_collection(collection_name)
            date_tuple = parsedate_to_datetime(email_msg.get('date'))
            
            ## NEW ## The final dictionary now includes the results from our checks.
            final_document = {
                **analyzed_data,
                "status": detection_results["status"],        # Add status
                "alerts": detection_results["alerts"],        # Add alert details
                "source_metadata": {
                    "message_id": message_id,
                    "email_subject": subject,
                    "email_from": email_msg.get('from'),
                    "email_to": email_msg.get('to'),
                    "email_received_date": date_tuple.isoformat() if date_tuple else datetime.now().isoformat(),
                    "original_filename": original_filename
                },
                "processing_metadata": {
                    "extraction_status": "Success",
                    "processing_timestamp": datetime.utcnow().isoformat()
                },
                "raw_text": raw_text
            }
            
            collection.insert_one(final_document)
            processed_count += 1
            
        mark_as_processed(message_id)
        
    return processed_count

@app.on_event("startup")
def startup_event():
    connect_to_mongodb()
    print("🚀 Application startup complete.")