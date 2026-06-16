import logging
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from datetime import datetime
import hashlib
import hmac

from database import init_db, get_db
from config import settings
from models import Invoice, DeliveryLog, ExtractionStatus, QueueStatus, WhatsAppStatus
from gmail_service import GmailService
from invoice_parser import InvoiceParser
from whatsapp_service import WhatsAppService

# Initialize logging
logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="WhatsApp Invoice Delivery", version="0.1.0")

# Initialize services
gmail_service = GmailService()
invoice_parser = InvoiceParser()
whatsapp_service = WhatsAppService()


@app.on_event("startup")
async def startup():
    """Initialize database on startup"""
    init_db()
    logger.info("Database initialized")


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "ok", "service": "whatsapp-invoice-delivery"}


@app.post("/webhook/gmail")
async def gmail_webhook(
    payload: dict,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Webhook endpoint for Gmail notifications

    This endpoint receives webhook calls when new emails are sent.
    Trigger: Email sent → Webhook triggered → Process invoice
    """
    try:
        # Verify webhook signature (optional but recommended)
        # if not _verify_webhook_signature(payload):
        #     raise HTTPException(status_code=401, detail="Invalid webhook signature")

        # Extract email info from webhook payload
        email_info = payload.get('email_info')
        if not email_info:
            raise HTTPException(status_code=400, detail="Missing email_info in payload")

        # Process invoice in background
        background_tasks.add_task(
            process_invoice_from_webhook,
            email_info,
            db
        )

        return {
            "status": "accepted",
            "message": "Invoice processing started",
            "email_id": email_info.get('gmail_message_id')
        }

    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return JSONResponse(
            status_code=400,
            content={"error": str(e)}
        )


async def process_invoice_from_webhook(email_info: dict, db: Session):
    """
    Background task to process invoice from webhook notification

    Flow:
    1. Check if invoice already exists (avoid duplicates)
    2. Download invoice PDF
    3. Extract phone number using Claude
    4. Queue for WhatsApp send or mark for manual review
    """
    try:
        gmail_message_id = email_info.get('gmail_message_id')

        # Check if already processed
        existing = db.query(Invoice).filter(
            Invoice.gmail_message_id == gmail_message_id
        ).first()
        if existing:
            logger.info(f"Invoice {gmail_message_id} already processed, skipping")
            return

        # Download first PDF attachment
        attachment_path = None
        for attachment in email_info.get('attachments', []):
            if attachment.get('mimetype') == 'application/pdf':
                attachment_path = gmail_service.save_attachment_locally(
                    gmail_message_id,
                    attachment['attachment_id'],
                    attachment['filename']
                )
                break

        if not attachment_path:
            logger.warning(f"No PDF found for invoice {gmail_message_id}")
            return

        # Extract phone number from invoice
        phone_number, confidence = invoice_parser.extract_phone_from_invoice(attachment_path)

        # Determine queue status based on extraction success
        queue_status = (
            QueueStatus.READY_TO_SEND if phone_number
            else QueueStatus.MANUAL_REVIEW
        )

        # Create invoice record
        invoice = Invoice(
            gmail_message_id=gmail_message_id,
            customer_name=email_info.get('to', '').split('<')[0].strip(),
            customer_phone=phone_number,
            pdf_path=attachment_path,
            extraction_status=ExtractionStatus.EXTRACTED if phone_number else ExtractionStatus.PENDING_MANUAL,
            extraction_confidence=confidence,
            queue_status=queue_status
        )
        db.add(invoice)
        db.commit()

        logger.info(
            f"Invoice created: {invoice.id}, phone: {phone_number}, queue: {queue_status}"
        )

        # If phone found, create delivery log and queue for sending
        if phone_number:
            delivery_log = DeliveryLog(
                invoice_id=invoice.id,
                whatsapp_status=WhatsAppStatus.QUEUED
            )
            db.add(delivery_log)
            db.commit()

    except Exception as e:
        logger.error(f"Error processing invoice from webhook: {e}", exc_info=True)


@app.get("/invoices")
async def list_invoices(
    status: str = None,
    db: Session = Depends(get_db)
):
    """List invoices with optional filtering by queue status"""
    query = db.query(Invoice)
    if status:
        query = query.filter(Invoice.queue_status == status)

    invoices = query.order_by(Invoice.created_at.desc()).all()
    return {
        "count": len(invoices),
        "invoices": [
            {
                "id": inv.id,
                "customer_name": inv.customer_name,
                "customer_phone": inv.customer_phone,
                "queue_status": inv.queue_status,
                "extraction_status": inv.extraction_status,
                "created_at": inv.created_at.isoformat()
            }
            for inv in invoices
        ]
    }


@app.get("/invoices/{invoice_id}")
async def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
    """Get invoice details"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    return {
        "id": invoice.id,
        "customer_name": invoice.customer_name,
        "customer_phone": invoice.customer_phone,
        "queue_status": invoice.queue_status,
        "extraction_status": invoice.extraction_status,
        "extraction_confidence": invoice.extraction_confidence,
        "created_at": invoice.created_at.isoformat(),
        "delivery_logs": [
            {
                "id": log.id,
                "whatsapp_status": log.whatsapp_status,
                "attempt_count": log.attempt_count,
                "last_error": log.last_error
            }
            for log in invoice.delivery_logs
        ]
    }


@app.patch("/invoices/{invoice_id}/phone")
async def update_invoice_phone(
    invoice_id: int,
    phone: str,
    db: Session = Depends(get_db)
):
    """
    Manually update phone number for invoice

    Used when manager needs to enter phone for invoices without extraction
    """
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    # Validate phone format
    if not phone.startswith('+') or len(phone) < 10:
        raise HTTPException(status_code=400, detail="Invalid phone format")

    invoice.customer_phone = phone
    invoice.queue_status = QueueStatus.READY_TO_SEND
    invoice.extraction_status = ExtractionStatus.EXTRACTED
    db.commit()

    return {"status": "updated", "invoice_id": invoice_id, "phone": phone}


@app.patch("/invoices/{invoice_id}/skip")
async def skip_invoice(invoice_id: int, db: Session = Depends(get_db)):
    """Mark invoice to skip WhatsApp send"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    invoice.queue_status = QueueStatus.FAILED
    db.commit()

    return {"status": "skipped", "invoice_id": invoice_id}


def _verify_webhook_signature(payload: dict) -> bool:
    """
    Verify webhook signature for security

    TODO: Implement proper signature verification
    """
    return True


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level=settings.log_level.lower())
