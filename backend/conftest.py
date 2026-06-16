"""Pytest configuration and shared fixtures"""

import pytest
from unittest.mock import patch
import os


@pytest.fixture(autouse=True)
def mock_env_vars():
    """Mock environment variables for all tests"""
    env_vars = {
        'GOOGLE_CLIENT_ID': 'test_client_id',
        'GOOGLE_CLIENT_SECRET': 'test_client_secret',
        'GMAIL_REFRESH_TOKEN': 'test_refresh_token',
        'WHATSAPP_API_KEY': 'test_api_key',
        'WHATSAPP_PHONE_NUMBER_ID': 'test_phone_id',
        'WHATSAPP_BUSINESS_ACCOUNT_ID': 'test_account_id',
        'ANTHROPIC_API_KEY': 'test_anthropic_key',
        'DATABASE_URL': 'sqlite:///:memory:',
        'DEBUG': 'False',
        'LOG_LEVEL': 'INFO',
        'WEBHOOK_SECRET': 'test_secret',
        'MAX_RETRIES': '5',
        'RETRY_BACKOFF_SECONDS': '300',
    }

    with patch.dict(os.environ, env_vars):
        yield


@pytest.fixture
def sample_pdf_bytes():
    """Generate minimal PDF bytes for testing"""
    # Minimal PDF header
    pdf_content = b"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> >> >>
endobj
4 0 obj
<< >>
stream
BT
/F1 12 Tf
50 700 Td
(Sample Invoice) Tj
ET
endstream
endobj
xref
0 5
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
0000000257 00000 n
trailer
<< /Size 5 /Root 1 0 R >>
startxref
335
%%EOF"""
    return pdf_content


@pytest.fixture
def sample_invoice_data():
    """Sample invoice data for testing"""
    return {
        "gmail_message_id": "test_msg_123",
        "customer_name": "John Doe",
        "customer_phone": "+972541234567",
        "invoice_amount": 500.00,
        "invoice_date": "2024-01-15",
        "pdf_path": "/invoices/invoice_001.pdf",
    }


@pytest.fixture
def sample_webhook_payload():
    """Sample webhook payload from Make/Zapier"""
    return {
        "email_info": {
            "gmail_message_id": "webhook_test_123",
            "subject": "Invoice #001",
            "from": "garage@example.com",
            "to": "customer@example.com",
            "date": "2024-01-15T10:30:00Z",
            "attachments": [
                {
                    "filename": "invoice.pdf",
                    "attachment_id": "attach_xyz",
                    "mimetype": "application/pdf"
                }
            ]
        }
    }
