# Webhook Strategy: Make → Option 3 (Custom Email Forwarding)

## Why Make Over Zapier?

| Aspect | Zapier | Make | Winner |
|--------|--------|------|--------|
| Cost | $20+/mo | $9-15/mo | **Make** ✓ |
| Ease | Easy | Moderate | Zapier |
| Migration complexity | Hard (vendor lock) | Easy | **Make** ✓ |
| Flexibility | Limited | High | **Make** ✓ |
| Best for MVP | ✓ | ✓ | **Make** (cheaper) |

**Decision: Use Make for MVP**
- Cheaper to bootstrap
- Better migration path to Option 3
- Still simple enough for MVP testing

---

## Phase 1: Make (Weeks 1-2)

### Architecture
```
Gmail (sent folder)
    ↓ (Make.com automation)
Monitors every 5 minutes for new emails
    ↓
Triggers webhook on match
    ↓
POST to http://localhost:8000/webhook/gmail
    ↓
Backend processes invoice
```

### Setup (30 min)
1. Sign up at [make.com](https://make.com)
2. Create automation:
   - **Trigger**: Gmail → New Email in Sent folder
   - **Action**: Webhooks → POST
3. Map data:
   ```json
   {
     "email_info": {
       "gmail_message_id": "{{message.id}}",
       "subject": "{{message.subject}}",
       "to": "{{message.to}}",
       "date": "{{message.date}}",
       "attachments": [
         {
           "filename": "{{attachment.filename}}",
           "attachment_id": "{{attachment.id}}",
           "mimetype": "{{attachment.mimeType}}"
         }
       ]
     }
   }
   ```

### Pros
- ✅ Works immediately
- ✅ No code needed
- ✅ Easy to test
- ✅ Cheap
- ✅ Built-in error handling

### Cons
- ✗ 3rd party dependency
- ✗ Polling-based (5-10 min delay)
- ✗ Vendor lock-in

### Timeline
- **Weeks 1-2**: Use Make for testing with design partners
- **Decision point (Week 3)**: Do you like it? Continue to Phase 2 or migrate now?

---

## Phase 2: Custom Email Forwarding (Week 3+)

### Why Migrate?
- 🔒 Self-hosted, no vendor lock-in
- ⚡ Real-time (webhook fires immediately, not every 5 min)
- 💰 No ongoing costs
- 🎯 Production-grade solution

### Architecture
```
You send invoice via Gmail
    ↓
Gmail filter: "if TO contains invoice → forward to"
    ↓
Special email address: invoice@yourdomain.com
    ↓
Custom email listener (Lambda/Railway/local)
    ↓
Parse email + attachments
    ↓
POST to http://yourdomain.com/webhook/gmail
    ↓
Backend processes invoice
```

### Option 3a: Email-to-Webhook Gateway (Easiest)

Use a service like **[Zapier Email Parser](https://zapier.com/apps/email-parser/integrations)** or **[Mailgun](https://www.mailgun.com/)** for free email-to-webhook:

**Mailgun Setup (5 min):**
1. Sign up at [mailgun.com](https://www.mailgun.com/)
2. Create incoming route:
   - **Match**: `invoice@yourdomain.com`
   - **Action**: Forward to webhook: `http://yourdomain.com/webhook/email`
3. Forward invoices to this address

**Cost**: Free for 100 emails/day (enough for MVP)

### Option 3b: Custom Python Email Listener (DIY)

If you want full control, run this alongside backend:

```python
# Simple email listener using IMAPlib
import imaplib
import email
import requests

class EmailListener:
    def __init__(self, gmail_user, gmail_password):
        self.mail = imaplib.IMAP4_SSL('imap.gmail.com')
        self.mail.login(gmail_user, gmail_password)
    
    def listen(self):
        self.mail.select('INBOX')
        # Poll for new emails
        # Extract invoice
        # Send to webhook
        pass
```

**Pros**:
- Full control
- No dependencies
- Free
- Can run on same server as backend

**Cons**:
- More code to maintain
- Requires Gmail credentials stored

### Option 3c: Gmail API Webhooks (Advanced)

Most reliable but complex:
1. Set up Google Cloud Pub/Sub
2. Gmail API → Google Pub/Sub → Backend webhook
3. Real-time, reliable, but requires Google Cloud setup

---

## Migration Timeline & Tasks

### Week 1-2: Make (MVP Testing)
```
✓ Set up Make automation
✓ Test with design partners
✓ Verify webhook payload format
✓ Test phone extraction
✓ Test WhatsApp sending
```

### Week 3: Decide & Prepare for Migration
```
[ ] Decision: "Make is good enough" OR "Need self-hosted"
[ ] If self-hosted: Set up Mailgun + routing
[ ] If custom: Write email listener code
[ ] Update backend: Support both Make + Mailgun webhooks
```

### Week 4: Execute Migration
```
[ ] Test new email source
[ ] Switch Gmail filters
[ ] Disable Make automation
[ ] Verify all invoices route correctly
[ ] Monitor for 1 week
```

---

## Make to Option 3 Comparison

| Factor | Make | Option 3a (Mailgun) | Option 3b (Custom) |
|--------|------|-------------|---------|
| Setup time | 30 min | 20 min | 2+ hours |
| Cost | $9-15/mo | Free (100/day) | Free |
| Real-time | 5-10 min delay | <1 sec | <1 sec |
| Reliability | 99.5% | 99.9% | 99% |
| Maintenance | None | Mailgun config | Code + monitoring |
| Best for | MVP | Production | Full control |

**Recommendation**: 
- **Now (MVP)**: Use Make
- **Week 3 (if working)**: Migrate to Mailgun (easiest production option)
- **Future (if needed)**: Move to Option 3b or 3c

---

## Implementation: Mailgun (Option 3a)

### 1. Set Up Mailgun Account
```bash
# Sign up at https://www.mailgun.com/
# Verify domain (takes ~24h)
# Get Mailgun routing URL
```

### 2. Create Incoming Route
In Mailgun dashboard:
- **Route priority**: 10
- **Filter**: `match_recipient("invoice@yourdomain.com")`
- **Action**: `forward("https://yourdomain.com/webhook/email")`

### 3. Update Backend (Add Email Parser)

```python
# backend/email_service.py
from email.mime.multipart import MIMEMultipart
import base64

class MailgunEmailParser:
    @staticmethod
    def parse_webhook(mailgun_payload: dict) -> dict:
        """
        Convert Mailgun webhook payload to invoice webhook format
        """
        return {
            "email_info": {
                "gmail_message_id": mailgun_payload['Message-Id'],
                "subject": mailgun_payload['subject'],
                "to": mailgun_payload['recipient'],
                "from": mailgun_payload['from'],
                "attachments": [
                    {
                        "filename": att['filename'],
                        "attachment_id": att['name'],
                        "mimetype": att['content-type'],
                    }
                    for att in mailgun_payload.get('attachments', [])
                ]
            }
        }
```

### 4. Add Mailgun Webhook Endpoint

```python
# backend/main.py
@app.post("/webhook/email")
async def mailgun_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Webhook endpoint for Mailgun incoming email forwarding
    This is the Option 3a implementation
    """
    payload = await request.json()
    
    # Verify Mailgun signature (security)
    if not verify_mailgun_signature(payload):
        raise HTTPException(status_code=401, detail="Invalid signature")
    
    # Convert Mailgun format to our internal format
    email_info = MailgunEmailParser.parse_webhook(payload)
    
    # Process same as Make webhook
    background_tasks.add_task(process_invoice_from_webhook, email_info, db)
    
    return {"status": "accepted"}
```

### 5. Update Gmail Filters
In Gmail:
- **Create filter**: TO: invoice@yourdomain.com
- **Action**: Forward to invoice@yourdomain.com (Mailgun will catch it)
- **Label**: "invoiced" (for tracking)

---

## Switching Between Webhooks (No Code Change)

Since both Make and Mailgun send to `/webhook/gmail`, the backend **doesn't need to change!**

```
Make webhook → POST /webhook/gmail
                ↓
            Backend processes
                ↓
Mailgun webhook → POST /webhook/email (alternative)
```

If you want one endpoint for both:
```python
@app.post("/webhook/invoice")
async def unified_webhook(payload: dict):
    # Detect source (Make vs Mailgun)
    if 'Message-Id' in payload:
        email_info = MailgunEmailParser.parse_webhook(payload)
    else:
        email_info = payload['email_info']  # Make format
    
    # Process same way
    process_invoice(email_info)
```

---

## Summary: Your Path Forward

### Week 1-2: Make
- Cheap, fast, works
- Good for MVP testing with design partners

### Week 3: Decision Point
- "Works great?" → Keep Make, but prepare Mailgun
- "Need self-hosted?" → Migrate to Mailgun

### Week 4+: Mailgun or Custom
- Mailgun: Simple, free, production-ready
- Custom: Full control, more code

**All approaches use the same backend code!** 🎉

The beauty of this design: **You can switch webhook sources without changing your backend.**

---

## Questions?

- **"Can I skip Make and go straight to Mailgun?"** → Yes, but Make is safer for MVP testing
- **"What if Make breaks?"** → Fallback to manual API calls via curl while fixing
- **"Can I use both simultaneously?"** → Yes! Run both, whichever works first wins
- **"What's the email format for Option 3?"** → See above (invoice@yourdomain.com)

Ready to start with Make? 🚀
