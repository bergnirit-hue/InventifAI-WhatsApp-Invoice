# Testing Guide — WhatsApp Invoice Delivery MVP

## Overview

This project includes comprehensive unit tests to catch bugs early:
- **Backend**: pytest (Python) with mocked external APIs
- **Frontend**: Jest + React Testing Library

## Running Tests

### Backend Tests

**Install test dependencies:**
```bash
cd backend
pip install -r test_requirements.txt
```

**Run all tests:**
```bash
pytest
```

**Run with coverage:**
```bash
pytest --cov=. --cov-report=html
# Open htmlcov/index.html to see coverage report
```

**Run specific test file:**
```bash
pytest test_invoice_parser.py
```

**Run specific test:**
```bash
pytest test_main.py::TestHealthEndpoint::test_health_check
```

**Watch mode (re-run on file changes):**
```bash
pytest-watch
```

### Frontend Tests

**Install dependencies:**
```bash
cd frontend
npm install
```

**Run all tests:**
```bash
npm test
```

**Run with coverage:**
```bash
npm run test:coverage
```

**Watch mode:**
```bash
npm run test:watch
```

## Test Structure

### Backend Tests

#### `test_invoice_parser.py` — Claude Vision API Phone Extraction
Tests the critical phone extraction logic:
- ✅ Israeli phone format handling (leading 0 → +972)
- ✅ E.164 format validation
- ✅ Phone number with separators (spaces, dashes, etc.)
- ✅ Invalid phone detection
- ✅ Claude API success/failure handling
- ✅ Metadata extraction from invoices

**Key test cases:**
```python
# Valid Israeli phone: 0541234567 → +972541234567
# Valid E.164: +972541234567 ✓
# Invalid: "abc123" → None ✓
# API error → phone=None, confidence=0.0 ✓
```

#### `test_whatsapp_service.py` — WhatsApp API Integration
Tests WhatsApp message sending:
- ✅ Phone validation (E.164 format required)
- ✅ Successful message send
- ✅ API error handling
- ✅ File upload failure handling
- ✅ Message delivery status tracking

**Key test cases:**
```python
# Valid: +972541234567 ✓
# Invalid: "invalid_phone" → False ✓
# API error (400) → success=False, error message ✓
# Upload fails → success=False ✓
```

#### `test_main.py` — FastAPI Endpoints
Tests webhook handling and CRUD operations:
- ✅ Webhook payload validation
- ✅ Invoice creation from webhook
- ✅ List/get/update/delete operations
- ✅ Database constraints (unique email IDs, cascading deletes)
- ✅ Phone number updates
- ✅ Duplicate prevention

**Key test cases:**
```python
# Valid webhook → status="accepted" ✓
# Missing email_info → 400 error ✓
# Update phone → queue status changes ✓
# Skip invoice → queue_status="failed" ✓
# Duplicate email ID → IntegrityError ✓
```

### Frontend Tests

#### `__tests__/api.test.ts` — API Client
Tests the axios API wrapper:
- ✅ List invoices (with/without filters)
- ✅ Get single invoice
- ✅ Update phone number
- ✅ Skip invoice
- ✅ Error handling

#### `__tests__/components/InvoiceCard.test.tsx` — Invoice Card Component
Tests the main UI component:
- ✅ Display invoice information
- ✅ Phone number masking (security)
- ✅ Phone input form (when needed)
- ✅ Skip button with confirmation
- ✅ Form submission

**Key test cases:**
```typescript
// Displays: customer name, phone (masked), status ✓
// Shows phone input only when phone is missing ✓
// Phone update calls callback with phone number ✓
// Skip requires confirmation before calling callback ✓
```

## Test Data & Mocking

### Mocked External Services
All external API calls are mocked to avoid dependencies:

```python
# Gmail API → mocked with MagicMock
# Claude API → returns sample phone numbers
# WhatsApp API → mocked with success/failure responses
```

### Test Fixtures
Reusable test data via `conftest.py`:

```python
@pytest.fixture
def sample_invoice_data():
    return {
        "gmail_message_id": "test_msg_123",
        "customer_name": "John Doe",
        "customer_phone": "+972541234567",
        ...
    }

@pytest.fixture
def sample_webhook_payload():
    return {
        "email_info": {
            "gmail_message_id": "...",
            "attachments": [...]
        }
    }
```

## Coverage Goals

### Critical Paths (100% coverage required)
1. **Phone validation** — must work correctly
2. **Phone extraction** — affects customer experience
3. **Database operations** — data integrity
4. **Webhook handling** — entry point for invoices

### Important Paths (>80% coverage)
1. WhatsApp API integration
2. Invoice status transitions
3. Error handling

### Nice-to-have (<80% coverage acceptable)
1. Logging
2. Utility functions

## Common Testing Patterns

### Testing Phone Number Handling
```python
def test_phone_validation():
    # Test various formats
    assert validator("+972541234567") == True  # E.164
    assert validator("0541234567") == True      # Israeli
    assert validator("invalid") == False
```

### Testing API Endpoints
```python
def test_endpoint():
    response = client.post("/webhook/gmail", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "accepted"
```

### Testing Component Interactions
```typescript
it('should call handler on button click', async () => {
    const handler = jest.fn();
    render(<Component onAction={handler} />);
    
    const button = screen.getByRole('button');
    await user.click(button);
    
    expect(handler).toHaveBeenCalled();
});
```

## Debugging Test Failures

### Backend
```bash
# Run with verbose output
pytest -vv

# Show print statements
pytest -s

# Drop into debugger on failure
pytest --pdb

# Run only failing tests from last run
pytest --lf
```

### Frontend
```bash
# Run single test with watch
npm test -- InvoiceCard.test.tsx --watch

# View detailed error output
npm test -- --verbose
```

## Local Testing Before Design Partners

**Step 1: Set up test environment**
```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt -r test_requirements.txt

# Frontend
cd ../frontend
npm install
```

**Step 2: Run all tests**
```bash
# Backend
pytest --cov=.

# Frontend
npm run test:coverage
```

**Step 3: Manual testing with test data**
- Use test Gmail account
- Use WhatsApp test app (no real messages sent)
- Send test webhooks via curl:
```bash
curl -X POST http://localhost:8000/webhook/gmail \
  -H "Content-Type: application/json" \
  -d @test_payload.json
```

**Step 4: Verify dashboard works**
```bash
npm run dev
# Visit http://localhost:3000
```

## CI/CD Integration (Future)

For GitHub Actions, add `.github/workflows/test.yml`:
```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Backend Tests
        run: cd backend && pytest
      - name: Frontend Tests
        run: cd frontend && npm test -- --coverage
```

## Continuous Testing as You Build

1. **Write test first** (optional but recommended)
2. **Implement feature**
3. **Run tests**: `pytest` or `npm test`
4. **Fix failures**
5. **Commit** with tests passing

This prevents bugs from shipping to design partners!
