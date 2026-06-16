# Architecture Overview

## System Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                     GARAGE MANAGER'S COMPUTER                            │
│                                                                           │
│  1. Manager sends invoice via Gmail                                      │
│     (to: customer@example.com)                                          │
└──────────────────────────────┬──────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        GMAIL (Cloud)                                     │
│                                                                           │
│  Invoice lands in "Sent" folder                                         │
│  Make.com watches for new emails                                        │
└──────────────────────────────┬──────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      MAKE.COM (Automation)                               │
│                                                                           │
│  Trigger: New email in [Gmail]/Sent Mail                               │
│  Action: Send webhook POST                                              │
│  Frequency: Check every 5-10 minutes                                    │
│  Payload:                                                                │
│  {                                                                       │
│    "email_info": {                                                       │
│      "gmail_message_id": "abc123",                                      │
│      "subject": "Invoice #001",                                         │
│      "to": "customer@example.com",                                      │
│      "attachments": [                                                    │
│        {"filename": "invoice.pdf", "attachment_id": "xyz"}              │
│      ]                                                                   │
│    }                                                                     │
│  }                                                                       │
└──────────────────────────────┬──────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    BACKEND (Python/FastAPI)                              │
│                  http://localhost:8000                                   │
│                                                                           │
│  POST /webhook/gmail                                                     │
│  ├─ Receives invoice info                                               │
│  ├─ Checks for duplicates (prevents re-processing)                      │
│  ├─ Downloads PDF from Gmail API                                        │
│  ├─ Saves to ./invoices/                                                │
│  └─ Queues for next step (phone extraction)                             │
│                                                                           │
│  Background Jobs:                                                        │
│  ├─ Phone Extractor (uses Claude Vision API)                            │
│  │   ├─ Reads PDF                                                       │
│  │   ├─ Sends to Claude: "Extract customer phone"                       │
│  │   ├─ Validates format (E.164: +972XXXXXXXXX)                         │
│  │   └─ Stores in database                                              │
│  │                                                                       │
│  ├─ Invoice Queue Manager                                               │
│  │   ├─ If phone found: Mark "ready_to_send"                            │
│  │   ├─ If phone missing: Mark "manual_review"                          │
│  │   └─ Create delivery log entry                                       │
│  │                                                                       │
│  └─ WhatsApp Sender (automatic)                                         │
│      ├─ Process "ready_to_send" queue                                   │
│      ├─ Send to WhatsApp Business API                                   │
│      ├─ Log delivery status                                             │
│      ├─ On failure: Add to retry queue                                  │
│      │   ├─ Retry 1: 5 minutes later                                    │
│      │   ├─ Retry 2: 15 minutes later                                   │
│      │   ├─ Retry 3: 1 hour later                                       │
│      │   ├─ Retry 4: 6 hours later                                      │
│      │   └─ Retry 5: 24 hours later (then fail)                         │
│      └─ Success: Update delivery status to "sent" → "delivered" → "read"│
│                                                                           │
│  Database (SQLite):                                                      │
│  ├─ invoices                                                             │
│  │   ├─ id, gmail_message_id (unique)                                   │
│  │   ├─ customer_name, customer_phone                                   │
│  │   ├─ queue_status: ready_to_send | manual_review | sent | failed     │
│  │   ├─ extraction_status: extracted | pending_manual | failed          │
│  │   ├─ pdf_path, created_at                                            │
│  │   └─ delivery_logs (relationship)                                    │
│  │                                                                       │
│  └─ delivery_logs                                                        │
│      ├─ invoice_id (FK)                                                 │
│      ├─ whatsapp_status: queued | sent | delivered | read | failed      │
│      ├─ whatsapp_message_id, attempt_count, last_error                  │
│      └─ timestamps: created_at, last_retry_at                           │
│                                                                           │
│  REST APIs (for dashboard):                                              │
│  ├─ GET /invoices (list all)                                            │
│  ├─ GET /invoices?status=manual_review (filter by status)               │
│  ├─ GET /invoices/{id} (get details)                                    │
│  ├─ PATCH /invoices/{id}/phone (manager enters phone)                   │
│  └─ PATCH /invoices/{id}/skip (skip sending)                            │
└──────────────────────────────┬──────────────────────────────────────────┘
                    ┌──────────┴──────────┐
                    ▼                     ▼
    ┌──────────────────────────┐  ┌─────────────────────────┐
    │   Claude API (Vision)    │  │  WhatsApp Business API  │
    │   (Phone extraction)     │  │                         │
    │                          │  │  Send document message  │
    │ POST /messages/create    │  │  to customer via        │
    │                          │  │  WhatsApp               │
    │ Input: PDF bytes         │  │                         │
    │ Output: "+972XXXXXXXXX"  │  │ Input: phone, PDF URL   │
    │         confidence: 0.95 │  │ Output: message_id      │
    └──────────────────────────┘  │        delivery status  │
                                  └─────────────────────────┘

                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│              FRONTEND DASHBOARD (Next.js React)                          │
│                    http://localhost:3000                                 │
│                                                                           │
│  3 Main Tabs:                                                            │
│                                                                           │
│  📋 Awaiting Phone Entry                                                │
│  ├─ Shows invoices where phone extraction failed (95-99%)               │
│  ├─ Manager enters phone manually: "+972541234567"                      │
│  ├─ Button: "Enter Phone" → moves to "Queued" tab                       │
│  └─ Button: "Skip" → marks as "Failed" (don't send)                     │
│                                                                           │
│  ⏳ Queued for Sending                                                  │
│  ├─ Shows invoices with valid phone numbers                             │
│  ├─ Status: Queued → Sent → Delivered → Read                            │
│  ├─ Real-time updates (polls API every 5 sec)                           │
│  ├─ Shows customer phone (masked: +97254****67)                         │
│  └─ Manual retry button if failed                                       │
│                                                                           │
│  ✓ Sent                                                                 │
│  ├─ Completed invoices                                                  │
│  ├─ Shows final delivery status (delivered, read)                       │
│  ├─ Timestamp of send                                                   │
│  └─ For record-keeping                                                  │
│                                                                           │
│  Notifications:                                                          │
│  ├─ Success: "✓ Invoice sent to +972-54-1234567"                        │
│  ├─ Failure: "✗ Failed to send: Invalid phone"                          │
│  ├─ Retry: "⟳ Retrying invoice #5 (attempt 2/5)"                        │
│  └─ Toast alerts (bottom right)                                         │
└──────────────────────────────┬──────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    CUSTOMER'S PHONE (WhatsApp)                           │
│                                                                           │
│  Customer receives invoice as PDF attachment:                            │
│                                                                           │
│  ┌─────────────────────────────────────┐                               │
│  │ Garage Name                          │                               │
│  │ Your invoice is ready. See attached. │                               │
│  │                                      │                               │
│  │ [invoice.pdf] 📎                    │                               │
│  │ 215 KB                               │                               │
│  │                                      │                               │
│  └─────────────────────────────────────┘                               │
│                                                                           │
│  Customer can:                                                           │
│  ├─ Download and save PDF                                               │
│  ├─ Forward to accountant                                               │
│  ├─ Print if needed (their choice, not garage forcing it)               │
│  └─ Keep in WhatsApp thread with garage                                │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Data Flow: From Email to Customer

```
Step 1: Manager sends invoice
  Gmail.sendMessage()
  ├─ To: customer@example.com
  ├─ Subject: "Invoice #001"
  ├─ Attachment: invoice.pdf (500KB)
  └─ Email lands in [Gmail]/Sent Mail

Step 2: Make.com detects new email
  Make.watch("Gmail Sent Mail")
  ├─ Trigger condition met: New email detected
  ├─ Extract email metadata
  └─ POST webhook to backend

Step 3: Backend receives webhook
  POST /webhook/gmail
  ├─ Validate payload (email_info present? ✓)
  ├─ Check duplicate (gmail_message_id already processed? ✗)
  ├─ Download invoice PDF from Gmail API
  ├─ Save to ./invoices/invoice_001.pdf
  └─ Queue background task: "extract_phone"

Step 4: Extract phone number (Claude Vision)
  Background Job: extract_phone
  ├─ Read invoice PDF
  ├─ Send to Claude: analyze_pdf_for_phone()
  │   Input: PDF bytes (base64)
  │   API: Claude Vision model
  │   Prompt: "Extract CUSTOMER phone number (not business)"
  │   Output: "+972541234567" or "NOT_FOUND"
  ├─ Validate phone format (E.164)
  ├─ Calculate confidence (95% = high confidence)
  └─ Update database:
      invoice.customer_phone = "+972541234567"
      invoice.extraction_status = "extracted"
      invoice.queue_status = "ready_to_send"

Step 5: Queue for WhatsApp sending
  Background Job: send_to_whatsapp
  ├─ Check for "ready_to_send" invoices
  ├─ For each invoice:
  │   ├─ Validate phone (E.164 format)
  │   ├─ Get invoice PDF path
  │   ├─ Upload to WhatsApp (or use URL)
  │   ├─ POST to WhatsApp API:
  │   │   {
  │   │     "to": "972541234567",
  │   │     "type": "document",
  │   │     "document": {
  │   │       "link": "https://s3.../invoice.pdf",
  │   │       "filename": "invoice.pdf"
  │   │     }
  │   │   }
  │   ├─ Success? Get message_id → store in delivery_log
  │   │   status = "sent"
  │   └─ Failure? Add to retry queue
  │       ├─ Retry 1: 5 minutes later
  │       ├─ Retry 2: 15 minutes later
  │       └─ ... (up to 5 retries)

Step 6: Delivery status updates
  WhatsApp API Callbacks:
  ├─ "sent" → Message reached WhatsApp servers
  ├─ "delivered" → Message reached customer's phone
  ├─ "read" → Customer opened the PDF
  └─ Update delivery_log.whatsapp_status

Step 7: Manager sees in dashboard
  GET /invoices?status=sent
  ├─ Shows invoice with status badge
  │   "✓ Sent to +972-54-***-67"
  ├─ Delivery status: "delivered" or "read"
  ├─ Timestamp: "15 seconds ago"
  └─ No action needed (automation complete!)

Step 8: Edge case — phone extraction failed
  If extraction returns "NOT_FOUND":
  ├─ Set queue_status = "manual_review"
  ├─ Dashboard shows invoice in "📋 Awaiting Phone Entry" tab
  ├─ Manager enters phone: "+972599999999"
  ├─ PATCH /invoices/{id}/phone
  │   └─ Updates database, moves to "Queued" tab
  └─ Next background job picks it up and sends
```

---

## Timeline: Invoice Lifecycle

```
Time    Event                                   Database State
────────────────────────────────────────────────────────────────────
T+0     Manager sends via Gmail                (No invoice yet)

T+5m    Make detects, webhook sent            (Email in Gmail sent folder)

T+5.5m  Backend receives webhook              queue_status: MANUAL_REVIEW
                                              extraction_status: PENDING_MANUAL
        ├─ Downloads PDF from Gmail            (Phone not extracted)
        ├─ Calls Claude Vision API

T+6m    Claude returns "+972541234567"        queue_status: READY_TO_SEND
        (95% confidence)                       extraction_status: EXTRACTED
                                              extraction_confidence: 0.95

T+6.5m  WhatsApp job runs                     queue_status: READY_TO_SEND
        ├─ Sends document to WhatsApp          whatsapp_status: QUEUED
        ├─ Gets message_id back
        ├─ Stores in delivery_log

T+7m    WhatsApp confirms: "sent"             whatsapp_status: SENT

T+7.5m  Customer sees notification             (WhatsApp notification)

T+8m    WhatsApp confirms: "delivered"        whatsapp_status: DELIVERED

T+15m   Customer opens PDF                    whatsapp_status: READ
        
        ✓ Complete! Invoice delivered         DONE!
          (Total time: 15 minutes)
          (Zero manual intervention!)
```

---

## Success Case vs Edge Cases

### ✅ Happy Path (90%+)
```
Send email
  ↓ (5 min)
Make triggers webhook
  ↓ (30 sec)
Backend extracts phone: +972541234567 ✓
  ↓ (30 sec)
WhatsApp sends successfully ✓
  ↓ (1-3 min)
Customer receives invoice
  ↓
DONE! ✓
```

### ⚠️ Edge Case 1: Phone Extraction Fails (5-10%)
```
Send email
  ↓
Make triggers
  ↓
Backend attempts extraction
  ↓ (Claude returns "NOT_FOUND")
Invoice marked: "manual_review" ⚠️
  ↓
Dashboard shows: "📋 Awaiting Phone Entry"
  ↓
Manager enters: "+972541234567"
  ↓
Moves to: "Queued" → "Sent" → "Delivered"
  ↓
DONE! (1-2 min delay)
```

### ⚠️ Edge Case 2: WhatsApp API Fails (1%)
```
Send email
  ↓
Phone extracted: +972541234567 ✓
  ↓ (WhatsApp API returns 503 error)
Invoice added to retry queue
  ↓
Retry 1 (5 min later): Still fails
Retry 2 (15 min later): Still fails
Retry 3 (1 hour later): Success! ✓
  ↓
DONE! (1 hour delay)
```

---

## Database Schema

```sql
-- Invoices Table
CREATE TABLE invoices (
    id INTEGER PRIMARY KEY,
    gmail_message_id TEXT UNIQUE NOT NULL,  -- "abc123def456"
    customer_name TEXT,                     -- "John Doe"
    customer_phone TEXT,                    -- "+972541234567" or NULL
    invoice_amount FLOAT,                   -- 500.00
    invoice_date DATETIME,                  -- 2024-01-15
    pdf_path TEXT,                          -- "/invoices/inv_001.pdf"
    extraction_status TEXT,                 -- "extracted" | "failed" | "pending_manual"
    extraction_confidence FLOAT,            -- 0.0-1.0 (confidence score)
    queue_status TEXT,                      -- "ready_to_send" | "manual_review" | "sent" | "failed"
    created_at DATETIME DEFAULT NOW(),
    updated_at DATETIME DEFAULT NOW()
);

-- Delivery Logs Table
CREATE TABLE delivery_logs (
    id INTEGER PRIMARY KEY,
    invoice_id INTEGER NOT NULL FOREIGN KEY,
    whatsapp_status TEXT,                   -- "queued" | "sent" | "delivered" | "read" | "failed"
    whatsapp_message_id TEXT,               -- "wamid_xyz789"
    attempt_count INTEGER DEFAULT 0,        -- 1, 2, 3... (retry counter)
    last_error TEXT,                        -- "Invalid phone" or API error
    created_at DATETIME DEFAULT NOW(),
    last_retry_at DATETIME
);
```

---

## API Response Examples

### Webhook Request (from Make.com)
```json
POST /webhook/gmail
{
  "email_info": {
    "gmail_message_id": "1863e1fae4d7f04f",
    "subject": "Invoice #001",
    "from": "garage@example.com",
    "to": "customer@example.com",
    "date": "2024-01-15T10:30:00Z",
    "attachments": [
      {
        "filename": "invoice_2024_01_15.pdf",
        "attachment_id": "ANGjdJ...",
        "mimetype": "application/pdf"
      }
    ]
  }
}
```

### List Invoices Response
```json
GET /invoices?status=ready_to_send

{
  "count": 3,
  "invoices": [
    {
      "id": 1,
      "customer_name": "John Doe",
      "customer_phone": "+972541234567",
      "queue_status": "ready_to_send",
      "extraction_status": "extracted",
      "extraction_confidence": 0.95,
      "created_at": "2024-01-15T10:35:00Z"
    }
  ]
}
```

### Get Invoice Details
```json
GET /invoices/1

{
  "id": 1,
  "customer_name": "John Doe",
  "customer_phone": "+972541234567",
  "pdf_path": "/invoices/invoice_001.pdf",
  "queue_status": "sent",
  "extraction_status": "extracted",
  "extraction_confidence": 0.95,
  "created_at": "2024-01-15T10:35:00Z",
  "delivery_logs": [
    {
      "id": 1,
      "whatsapp_status": "delivered",
      "whatsapp_message_id": "wamid_123abc",
      "attempt_count": 1,
      "last_error": null
    }
  ]
}
```

---

This architecture ensures:
- ✅ **Automatic**: No manual invoice sending
- ✅ **Reliable**: Retries on failure, no data loss
- ✅ **Fast**: <5 minutes email to WhatsApp
- ✅ **Transparent**: Manager always knows status
- ✅ **Smart**: Handles edge cases (missing phone)
