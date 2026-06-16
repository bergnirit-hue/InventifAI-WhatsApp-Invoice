"""Unit tests for main.py (FastAPI endpoints)"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from main import app
from database import Base, get_db
from models import Invoice, DeliveryLog, QueueStatus, ExtractionStatus


# Use in-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


class TestHealthEndpoint:
    """Test basic health check"""

    def test_health_check(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


class TestGmailWebhook:
    """Test Gmail webhook endpoint"""

    def test_webhook_valid_payload(self):
        """Test webhook with valid invoice payload"""
        payload = {
            "email_info": {
                "gmail_message_id": "test_123",
                "subject": "Invoice #001",
                "to": "customer@example.com",
                "attachments": [
                    {
                        "filename": "invoice.pdf",
                        "attachment_id": "attach_1",
                        "mimetype": "application/pdf"
                    }
                ]
            }
        }

        response = client.post("/webhook/gmail", json=payload)

        assert response.status_code == 200
        assert response.json()["status"] == "accepted"

    def test_webhook_missing_email_info(self):
        """Test webhook without email_info"""
        payload = {"some_field": "value"}

        response = client.post("/webhook/gmail", json=payload)

        assert response.status_code == 400

    def test_webhook_empty_payload(self):
        """Test webhook with empty payload"""
        response = client.post("/webhook/gmail", json={})

        assert response.status_code == 400


class TestInvoiceEndpoints:
    """Test invoice CRUD endpoints"""

    @pytest.fixture
    def sample_invoice(self):
        """Create a test invoice"""
        db = TestingSessionLocal()
        invoice = Invoice(
            gmail_message_id="test_123",
            customer_name="John Doe",
            customer_phone="+972541234567",
            pdf_path="/path/to/invoice.pdf",
            extraction_status=ExtractionStatus.EXTRACTED,
            queue_status=QueueStatus.READY_TO_SEND,
            extraction_confidence=0.95
        )
        db.add(invoice)
        db.commit()
        db.refresh(invoice)
        yield invoice
        db.close()

    def test_list_invoices(self, sample_invoice):
        """Test listing all invoices"""
        response = client.get("/invoices")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["invoices"][0]["id"] == sample_invoice.id

    def test_list_invoices_by_status(self, sample_invoice):
        """Test filtering invoices by queue status"""
        response = client.get("/invoices?status=ready_to_send")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1

    def test_list_invoices_empty_status(self):
        """Test filtering for non-existent status"""
        response = client.get("/invoices?status=non_existent")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 0

    def test_get_invoice(self, sample_invoice):
        """Test getting single invoice"""
        response = client.get(f"/invoices/{sample_invoice.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == sample_invoice.id
        assert data["customer_name"] == "John Doe"
        assert data["customer_phone"] == "+972541234567"

    def test_get_invoice_not_found(self):
        """Test getting non-existent invoice"""
        response = client.get("/invoices/999")

        assert response.status_code == 404

    def test_update_invoice_phone_valid(self, sample_invoice):
        """Test updating invoice phone number"""
        new_phone = "+972599999999"
        response = client.patch(
            f"/invoices/{sample_invoice.id}/phone",
            json={"phone": new_phone}
        )

        assert response.status_code == 200
        assert response.json()["phone"] == new_phone

        # Verify in database
        db = TestingSessionLocal()
        updated = db.query(Invoice).filter(Invoice.id == sample_invoice.id).first()
        assert updated.customer_phone == new_phone
        assert updated.queue_status == QueueStatus.READY_TO_SEND
        db.close()

    def test_update_invoice_phone_invalid_format(self, sample_invoice):
        """Test updating with invalid phone format"""
        response = client.patch(
            f"/invoices/{sample_invoice.id}/phone",
            json={"phone": "invalid"}
        )

        assert response.status_code == 400

    def test_skip_invoice(self, sample_invoice):
        """Test skipping invoice"""
        response = client.patch(f"/invoices/{sample_invoice.id}/skip")

        assert response.status_code == 200

        # Verify in database
        db = TestingSessionLocal()
        updated = db.query(Invoice).filter(Invoice.id == sample_invoice.id).first()
        assert updated.queue_status == QueueStatus.FAILED
        db.close()


class TestDatabaseConstraints:
    """Test database integrity"""

    def test_duplicate_gmail_message_id(self):
        """Test that duplicate gmail_message_id is rejected"""
        db = TestingSessionLocal()

        invoice1 = Invoice(
            gmail_message_id="duplicate_123",
            customer_name="Customer 1",
            extraction_status=ExtractionStatus.EXTRACTED,
            queue_status=QueueStatus.READY_TO_SEND
        )
        db.add(invoice1)
        db.commit()

        # Try to add duplicate
        invoice2 = Invoice(
            gmail_message_id="duplicate_123",
            customer_name="Customer 2",
            extraction_status=ExtractionStatus.EXTRACTED,
            queue_status=QueueStatus.READY_TO_SEND
        )
        db.add(invoice2)

        with pytest.raises(Exception):  # IntegrityError
            db.commit()

        db.close()

    def test_invoice_delivery_log_cascade(self):
        """Test that deleting invoice deletes related delivery logs"""
        db = TestingSessionLocal()

        invoice = Invoice(
            gmail_message_id="test_cascade",
            extraction_status=ExtractionStatus.EXTRACTED,
            queue_status=QueueStatus.READY_TO_SEND
        )
        db.add(invoice)
        db.commit()

        delivery_log = DeliveryLog(
            invoice_id=invoice.id,
            whatsapp_status="queued"
        )
        db.add(delivery_log)
        db.commit()

        # Delete invoice and verify cascade
        db.delete(invoice)
        db.commit()

        remaining_logs = db.query(DeliveryLog).filter(
            DeliveryLog.invoice_id == invoice.id
        ).all()
        assert len(remaining_logs) == 0

        db.close()
