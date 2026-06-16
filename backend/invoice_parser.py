import logging
import base64
import json
from typing import Optional, Tuple
from pathlib import Path
from anthropic import Anthropic

from config import settings

logger = logging.getLogger(__name__)

client = Anthropic()


class InvoiceParser:
    """Parse invoices and extract customer phone numbers using Claude Vision API"""

    def __init__(self):
        self.model = "claude-3-5-sonnet-20241022"

    def extract_phone_from_invoice(self, pdf_path: str) -> Tuple[Optional[str], float]:
        """
        Extract customer phone number from invoice PDF using Claude Vision

        Returns:
            Tuple of (phone_number, confidence_score)
            - phone_number: E.164 format (+1234567890) or None
            - confidence_score: 0-1 indicating extraction confidence
        """
        try:
            # Read PDF and convert to base64
            with open(pdf_path, 'rb') as f:
                pdf_data = base64.standard_b64encode(f.read()).decode('utf-8')

            # Use Claude Vision API to analyze PDF
            response = client.messages.create(
                model=self.model,
                max_tokens=1024,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "document",
                                "source": {
                                    "type": "base64",
                                    "media_type": "application/pdf",
                                    "data": pdf_data,
                                },
                            },
                            {
                                "type": "text",
                                "text": """Extract the CUSTOMER'S phone number from this invoice.

IMPORTANT:
- Look for the CUSTOMER'S phone number (NOT the business/garage phone number)
- Return the phone number in E.164 format (e.g., +972541234567 for Israeli numbers)
- If multiple phone numbers exist, choose the one most likely to be the customer's
- If you cannot find a clear customer phone number, respond with "NOT_FOUND"

Return ONLY the phone number or "NOT_FOUND", nothing else."""
                            }
                        ],
                    }
                ],
            )

            extracted_text = response.content[0].text.strip()
            phone_number = self._validate_and_format_phone(extracted_text)

            # Determine confidence based on extraction success
            if phone_number:
                confidence = 0.95 if extracted_text != "NOT_FOUND" else 0.0
            else:
                confidence = 0.0

            logger.info(f"Extracted phone from {pdf_path}: {phone_number} (confidence: {confidence})")
            return phone_number, confidence

        except Exception as e:
            logger.error(f"Failed to extract phone from {pdf_path}: {e}")
            return None, 0.0

    def _validate_and_format_phone(self, phone_string: str) -> Optional[str]:
        """
        Validate and format phone number to E.164 format

        Handles Israeli numbers primarily (+972)
        """
        if not phone_string or phone_string == "NOT_FOUND":
            return None

        # Remove common separators
        cleaned = ''.join(c for c in phone_string if c.isdigit() or c == '+')

        # Check if it's a valid phone number
        if not cleaned:
            return None

        # If it starts with +, assume it's already in E.164 format
        if cleaned.startswith('+'):
            if len(cleaned) >= 10:  # At least +1234567890
                return cleaned
            return None

        # Handle Israeli numbers (common case)
        if cleaned.startswith('0'):
            # Convert 0XXX to +972XXX
            cleaned = '+972' + cleaned[1:]
        elif not cleaned.startswith('+'):
            # If no country code, assume +972 (Israel) for MVP
            cleaned = '+972' + cleaned

        # Validate length (E.164 format: 7-15 digits after +)
        digits_only = ''.join(c for c in cleaned if c.isdigit())
        if 10 <= len(digits_only) <= 15:
            return cleaned

        return None

    def extract_invoice_metadata(self, pdf_path: str) -> dict:
        """
        Extract invoice metadata (customer name, amount, date) using Claude
        """
        try:
            with open(pdf_path, 'rb') as f:
                pdf_data = base64.standard_b64encode(f.read()).decode('utf-8')

            response = client.messages.create(
                model=self.model,
                max_tokens=1024,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "document",
                                "source": {
                                    "type": "base64",
                                    "media_type": "application/pdf",
                                    "data": pdf_data,
                                },
                            },
                            {
                                "type": "text",
                                "text": """Extract the following invoice information in JSON format:
- customer_name: Full name of the customer
- invoice_amount: Total amount (number only)
- invoice_date: Date in YYYY-MM-DD format
- customer_phone: Phone number in E.164 format if available

Return ONLY valid JSON, nothing else. If a field is not found, use null."""
                            }
                        ],
                    }
                ],
            )

            extracted_text = response.content[0].text.strip()
            try:
                metadata = json.loads(extracted_text)
                logger.info(f"Extracted metadata from {pdf_path}: {metadata}")
                return metadata
            except json.JSONDecodeError:
                logger.error(f"Failed to parse JSON from extraction: {extracted_text}")
                return {}

        except Exception as e:
            logger.error(f"Failed to extract metadata from {pdf_path}: {e}")
            return {}
