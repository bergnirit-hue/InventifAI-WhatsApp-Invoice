# WhatsApp Invoice Delivery - Setup Guide

## Project Structure

```
InventifAI/
├── backend/                  # Python FastAPI backend
│   ├── main.py              # FastAPI app + webhook endpoints
│   ├── config.py            # Configuration management
│   ├── models.py            # SQLAlchemy database models
│   ├── database.py          # Database setup
│   ├── gmail_service.py     # Gmail API integration
│   ├── invoice_parser.py    # Claude Vision API for phone extraction
│   ├── whatsapp_service.py  # WhatsApp Business API integration
│   ├── requirements.txt     # Python dependencies
│   └── .env.example         # Environment variables template
│
├── frontend/                # Next.js React frontend
│   ├── app/
│   │   ├── page.tsx         # Main dashboard
│   │   └── layout.tsx       # Root layout
│   ├── components/          # React components
│   ├── lib/
│   │   └── api.ts           # API client utilities
│   ├── styles/
│   │   └── globals.css      # Tailwind CSS
│   ├── next.config.js
│   ├── tailwind.config.ts
│   ├── postcss.config.js
│   ├── tsconfig.json
│   └── package.json
│
└── SETUP.md                 # This file
```

## Backend Setup (Python/FastAPI)

### 1. Create Virtual Environment
```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables
```bash
cp .env.example .env
# Edit .env with your actual API keys:
# - GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET (Gmail API)
# - WHATSAPP_API_KEY, WHATSAPP_PHONE_NUMBER_ID, etc.
# - ANTHROPIC_API_KEY (Claude API)
```

### 4. Run Backend
```bash
python main.py
# Server runs on http://localhost:8000
# API docs at http://localhost:8000/docs
```

## Frontend Setup (Next.js)

### 1. Install Dependencies
```bash
cd frontend
npm install
```

### 2. Configure Environment
```bash
# Create .env.local if needed
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
```

### 3. Run Frontend
```bash
npm run dev
# App runs on http://localhost:3000
```

## API Credentials Setup

### Gmail API
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable **Gmail API**
4. Create OAuth 2.0 credentials (Desktop app)
5. Get `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`
6. Use OAuth flow to get `GMAIL_REFRESH_TOKEN`

### WhatsApp Business API
1. Go to [Meta Business Suite](https://business.facebook.com/)
2. Register for WhatsApp Business Account
3. Get `WHATSAPP_API_KEY`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_BUSINESS_ACCOUNT_ID`

### Claude API (Anthropic)
1. Get your API key from [claude.ai/account](https://claude.ai/account)
2. Add as `ANTHROPIC_API_KEY` in backend `.env`

## Webhook Integration

### Option 1: Zapier/Make (Recommended for MVP)
1. Set up [Zapier](https://zapier.com) automation:
   - Trigger: Gmail - New Email in Label (Sent)
   - Action: Webhooks - POST to `http://your-backend.com/webhook/gmail`
2. Send email payload with structure:
```json
{
  "email_info": {
    "gmail_message_id": "...",
    "subject": "...",
    "to": "customer@example.com",
    "attachments": [
      {"filename": "...", "attachment_id": "...", "mimetype": "application/pdf"}
    ]
  }
}
```

### Option 2: Gmail API Webhooks (Advanced)
- Requires Google Cloud Pub/Sub setup
- More complex but more reliable
- Docs: [Gmail API Push Notifications](https://developers.google.com/gmail/api/guides/push)

### Option 3: Custom Email Forwarding
1. Set up email forwarding rule to custom webhook endpoint
2. Parse email via MIME and send to `/webhook/gmail`

## Testing Locally

### 1. Test Backend Health
```bash
curl http://localhost:8000/health
```

### 2. Test Frontend
Open http://localhost:3000 in browser

### 3. Manual Invoice Upload (for testing)
```bash
curl -X POST http://localhost:8000/webhook/gmail \
  -H "Content-Type: application/json" \
  -d '{
    "email_info": {
      "gmail_message_id": "test123",
      "subject": "Invoice #001",
      "to": "john@example.com",
      "attachments": [
        {
          "filename": "invoice.pdf",
          "attachment_id": "attach123",
          "mimetype": "application/pdf"
        }
      ]
    }
  }'
```

## Deployment

### Backend Deployment Options
- **Heroku**: `git push heroku main`
- **Railway**: Connect GitHub repo
- **Render**: Connect GitHub repo
- **AWS Lambda**: Wrap FastAPI with Mangum

### Frontend Deployment
```bash
npm run build
# Deploy to Vercel (recommended)
# Or any static host (Netlify, etc.)
```

## Troubleshooting

### Backend won't start
- Check Python version: `python3 --version` (3.9+)
- Verify all dependencies: `pip list`
- Check `.env` file has all required variables

### API Calls fail
- Enable API docs: Visit `http://localhost:8000/docs`
- Check API keys in `.env`
- Verify webhook payload format

### Frontend doesn't connect to backend
- Check `NEXT_PUBLIC_API_URL` in frontend `.env.local`
- Verify backend is running on correct port
- Check CORS if cross-origin issues

## Next Steps

1. **Week 1**: Complete Gmail integration + phone extraction
2. **Week 2**: Add WhatsApp sending + dashboard
3. **Week 3**: Polish, test with design partners
4. **Week 4**: Deploy to production

See `/Users/nirit/.claude/plans/i-want-to-plan-wondrous-acorn.md` for detailed implementation plan.
