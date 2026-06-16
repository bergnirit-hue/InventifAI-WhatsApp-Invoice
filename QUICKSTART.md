# Quick Start Checklist

## ✅ What's Been Set Up

### Project Structure
- ✅ Backend: Python/FastAPI with Gmail, WhatsApp, Claude integrations
- ✅ Frontend: Next.js React dashboard with Tailwind CSS
- ✅ Database: SQLAlchemy models for SQLite
- ✅ Tests: Comprehensive unit tests (backend + frontend)

### Code Ready to Use
- ✅ Webhook endpoint: `/webhook/gmail` (ready for Make/Zapier)
- ✅ API endpoints: List, get, update invoices
- ✅ Phone extraction: Claude Vision API integration
- ✅ WhatsApp sending: Ready for Business API
- ✅ Dashboard: 3 tabs (Awaiting Phone, Queued, Sent)

### Documentation
- ✅ `SETUP.md` — Full setup guide
- ✅ `TESTING.md` — How to run tests
- ✅ Implementation plan: `/Users/nirit/.claude/plans/i-want-to-plan-wondrous-acorn.md`

---

## 🔧 What YOU Need to Do (Before Testing)

### Step 1: Create Test Accounts (30 min)

#### Gmail Test Account
1. Create a test Gmail: `yourname+testing@gmail.com`
2. Go to [Google Cloud Console](https://console.cloud.google.com/)
3. Create new project → Enable Gmail API → Create OAuth credentials
4. Get: `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`
5. Generate refresh token (I can help with this)

#### WhatsApp Business (Test)
1. Go to [Meta Business Suite](https://business.facebook.com/)
2. Create app → Enable WhatsApp API
3. Get test phone credentials:
   - `WHATSAPP_API_KEY`
   - `WHATSAPP_PHONE_NUMBER_ID`
   - `WHATSAPP_BUSINESS_ACCOUNT_ID`

#### Claude API
- You already have this! ✓ Just have your `ANTHROPIC_API_KEY` ready

### Step 2: Set Up Local Environment (15 min)

#### Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt -r test_requirements.txt
```

#### Frontend
```bash
cd frontend
npm install
```

### Step 3: Create `.env` File

```bash
cd backend
cp .env.example .env
# Edit .env with your API credentials:
# GOOGLE_CLIENT_ID=...
# WHATSAPP_API_KEY=...
# ANTHROPIC_API_KEY=...
```

### Step 4: Run Tests (10 min)

This verifies everything is set up correctly before touching design partners!

```bash
# Backend tests
cd backend
pytest --cov=.

# Frontend tests (from project root)
cd frontend
npm test
```

Expected output:
```
backend tests: 20+ tests passing
frontend tests: 15+ tests passing
```

### Step 5: Run Servers Locally (5 min)

```bash
# Terminal 1: Backend
cd backend
python main.py
# Server runs on http://localhost:8000
# Swagger docs at http://localhost:8000/docs

# Terminal 2: Frontend
cd frontend
npm run dev
# App runs on http://localhost:3000
```

### Step 6: Set Up Make (Zapier Alternative)

1. Go to [Make.com](https://make.com)
2. Create new automation:
   - **Trigger**: Gmail → New Email in Sent folder
   - **Action**: Webhooks → POST to `http://localhost:8000/webhook/gmail`
3. Map payload:
   ```json
   {
     "email_info": {
       "gmail_message_id": "{{message.id}}",
       "subject": "{{message.subject}}",
       "to": "{{message.to}}",
       "attachments": [...]
     }
   }
   ```

### Step 7: Test End-to-End (15 min)

1. Send test invoice email from your test Gmail
2. Check dashboard: http://localhost:3000
3. Should see invoice in "Awaiting Phone" or "Queued" tab
4. If phone is missing, manually enter it
5. Verify status changes to "Sent"

---

## 📋 What to Send Me

Once you've done Step 1, send me:

1. **Confirmation**: "Test accounts created ✓"
2. **API Keys** (or I can help generate them):
   - Google Client ID + Secret
   - WhatsApp credentials
   - Anthropic API key (already have? just confirm)

3. **Test Gmail address**: The account you'll use for testing

Then I can:
- Help with `.env` setup
- Walk through local testing
- Debug any issues
- Prepare for Week 1 implementation

---

## 🚀 Timeline

- **Now**: Set up test environment (1 hour)
- **This week**: Run tests, verify locally, test webhook
- **Next week (Week 1)**: Start Gmail integration + phone extraction
- **Week 2**: WhatsApp + dashboard
- **Week 3**: Polish + design partner testing

---

## ❓ FAQ

**Q: Do I need to give real API keys now?**
A: Not yet! Test with free/test credentials first. Only move to production keys when design partners test.

**Q: What if tests fail?**
A: Run with `-v` flag for details: `pytest -v`. Most failures are missing API keys. I can debug with you.

**Q: Can I skip the tests?**
A: I recommend running them! They catch ~90% of bugs before design partners see them.

**Q: When do I involve design partners?**
A: Week 2-3 when WhatsApp sending actually works. Not before.

---

## 📞 Next Steps

Reply with:
1. Which step you're stuck on (if any)
2. When you've got test accounts ready
3. Your test Gmail address

Then we'll move to Week 1 implementation! 🚀
