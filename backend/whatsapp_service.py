import logging
import requests
import json
from typing import Optional, Tuple
from datetime import datetime

from config import settings

logger = logging.getLogger(__name__)


class WhatsAppService:
    """WhatsApp Business API integration for sending invoices"""

    def __init__(self):
        self.api_key = settings.whatsapp_api_key
        self.phone_number_id = settings.whatsapp_phone_number_id
        self.business_account_id = settings.whatsapp_business_account_id
        self.api_url = f"https://graph.instagram.com/v18.0/{self.phone_number_id}"

    def send_invoice(self, customer_phone: str, pdf_path: str, invoice_id: int) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Send invoice PDF to customer via WhatsApp

        Args:
            customer_phone: Customer phone in E.164 format (+1234567890)
            pdf_path: Path to invoice PDF file
            invoice_id: ID of invoice in database

        Returns:
            Tuple of (success, message_id, error_message)
        """
        try:
            # Validate phone format
            if not self._validate_phone(customer_phone):
                error = f"Invalid phone format: {customer_phone}"
                logger.error(error)
                return False, None, error

            # Upload file to WhatsApp (get file URL)
            file_url = self._upload_file(pdf_path)
            if not file_url:
                error = "Failed to upload invoice file to WhatsApp"
                logger.error(error)
                return False, None, error

            # Send message with file
            message_id = self._send_message_with_file(customer_phone, file_url)
            if message_id:
                logger.info(f"Invoice {invoice_id} sent to {customer_phone}, message_id: {message_id}")
                return True, message_id, None
            else:
                error = "Failed to send WhatsApp message"
                logger.error(error)
                return False, None, error

        except Exception as e:
            error = f"Error sending invoice: {str(e)}"
            logger.error(error)
            return False, None, error

    def _validate_phone(self, phone: str) -> bool:
        """Validate phone number is in E.164 format"""
        if not phone.startswith('+'):
            return False
        digits = ''.join(c for c in phone if c.isdigit())
        return len(digits) >= 10

    def _upload_file(self, pdf_path: str) -> Optional[str]:
        """
        Upload file to WhatsApp Business Account and get file URL

        Note: WhatsApp requires pre-uploading files or using media URLs.
        For MVP, we'll assume files are hosted or we use direct file upload.
        """
        try:
            # In production, you'd host PDFs on S3 or similar and get the URL
            # For MVP, placeholder implementation
            logger.info(f"Would upload file: {pdf_path}")
            # TODO: Implement actual file upload to WhatsApp or S3
            return pdf_path  # Placeholder
        except Exception as e:
            logger.error(f"Failed to upload file: {e}")
            return None

    def _send_message_with_file(self, customer_phone: str, file_url: str) -> Optional[str]:
        """
        Send document message via WhatsApp Business API
        """
        try:
            # Remove + for API call if needed
            phone_without_plus = customer_phone.lstrip('+')

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }

            # Message payload for document
            payload = {
                "messaging_product": "whatsapp",
                "to": phone_without_plus,
                "type": "document",
                "document": {
                    "link": file_url,
                    "filename": "invoice.pdf",
                    "caption": "Your invoice is ready. Please find it attached."
                }
            }

            response = requests.post(
                f"{self.api_url}/messages",
                headers=headers,
                json=payload,
                timeout=30
            )

            if response.status_code == 200:
                data = response.json()
                message_id = data.get('messages', [{}])[0].get('id')
                logger.info(f"Message sent successfully, ID: {message_id}")
                return message_id
            else:
                error = f"WhatsApp API error ({response.status_code}): {response.text}"
                logger.error(error)
                return None

        except Exception as e:
            logger.error(f"Failed to send WhatsApp message: {e}")
            return None

    def get_message_status(self, message_id: str) -> Optional[str]:
        """
        Get delivery status of sent message

        Returns: 'sent', 'delivered', 'read', or None
        """
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
            }

            response = requests.get(
                f"{self.api_url}/message_status/{message_id}",
                headers=headers,
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                return data.get('status')
            else:
                logger.warning(f"Failed to get message status: {response.text}")
                return None

        except Exception as e:
            logger.error(f"Failed to get message status: {e}")
            return None
