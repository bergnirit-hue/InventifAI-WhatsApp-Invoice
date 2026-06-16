from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
from enum import Enum

Base = declarative_base()


class ExtractionStatus(str, Enum):
    EXTRACTED = "extracted"
    FAILED = "failed"
    PENDING_MANUAL = "pending_manual"


class QueueStatus(str, Enum):
    MANUAL_REVIEW = "manual_review"
    READY_TO_SEND = "ready_to_send"
    SENT = "sent"
    FAILED = "failed"


class WhatsAppStatus(str, Enum):
    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    gmail_message_id = Column(String, unique=True, index=True)
    customer_name = Column(String, nullable=True)
    customer_phone = Column(String, nullable=True)  # E.164 format: +1234567890
    invoice_amount = Column(Float, nullable=True)
    invoice_date = Column(DateTime, nullable=True)
    pdf_path = Column(String, nullable=True)  # Local file path or S3 URL
    extraction_status = Column(String, default=ExtractionStatus.EXTRACTED)
    extraction_confidence = Column(Float, nullable=True)  # 0-1 score for phone extraction
    queue_status = Column(String, default=QueueStatus.READY_TO_SEND)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    delivery_logs = relationship("DeliveryLog", back_populates="invoice", cascade="all, delete-orphan")


class DeliveryLog(Base):
    __tablename__ = "delivery_logs"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), index=True)
    whatsapp_status = Column(String, default=WhatsAppStatus.QUEUED)
    whatsapp_message_id = Column(String, nullable=True)
    attempt_count = Column(Integer, default=0)
    last_error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    last_retry_at = Column(DateTime, nullable=True)

    # Relationships
    invoice = relationship("Invoice", back_populates="delivery_logs")


class PhoneExtractionRequest(Base):
    """Request schema for phone number extraction"""
    customer_name: str = None
    invoice_amount: float = None
    invoice_date: str = None
    pdf_content: bytes  # PDF file as bytes


class InvoiceResponse(Base):
    """Response schema for invoice operations"""
    id: int
    gmail_message_id: str
    customer_name: str = None
    customer_phone: str = None
    queue_status: str
    extraction_status: str
    created_at: str
