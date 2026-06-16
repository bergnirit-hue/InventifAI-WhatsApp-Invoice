"""Unit tests for invoice_parser.py (Claude Vision API)"""

import pytest
from unittest.mock import patch, MagicMock
from invoice_parser import InvoiceParser


class TestInvoiceParser:
    """Test invoice phone extraction and validation"""

    @pytest.fixture
    def parser(self):
        return InvoiceParser()

    def test_validate_and_format_phone_israel_without_plus(self, parser):
        """Test Israeli phone formatting (leading 0)"""
        phone = "0541234567"
        result = parser._validate_and_format_phone(phone)
        assert result == "+972541234567"

    def test_validate_and_format_phone_with_plus(self, parser):
        """Test E.164 format validation"""
        phone = "+972541234567"
        result = parser._validate_and_format_phone(phone)
        assert result == "+972541234567"

    def test_validate_and_format_phone_invalid(self, parser):
        """Test invalid phone returns None"""
        phone = "abc123"
        result = parser._validate_and_format_phone(phone)
        assert result is None

    def test_validate_and_format_phone_not_found(self, parser):
        """Test 'NOT_FOUND' string returns None"""
        phone = "NOT_FOUND"
        result = parser._validate_and_format_phone(phone)
        assert result is None

    def test_validate_and_format_phone_with_separators(self, parser):
        """Test phone number with common separators"""
        phone = "+972 (54) 123-4567"
        result = parser._validate_and_format_phone(phone)
        assert result == "+972541234567"

    def test_validate_and_format_phone_too_short(self, parser):
        """Test phone number that's too short"""
        phone = "+123"
        result = parser._validate_and_format_phone(phone)
        assert result is None

    def test_validate_and_format_phone_too_long(self, parser):
        """Test phone number that's too long"""
        phone = "+9725412345671234567"
        result = parser._validate_and_format_phone(phone)
        assert result is None

    @patch('invoice_parser.client')
    def test_extract_phone_from_invoice_success(self, mock_client, parser):
        """Test successful phone extraction from invoice"""
        # Mock Claude API response
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="+972541234567")]
        mock_client.messages.create.return_value = mock_response

        phone, confidence = parser.extract_phone_from_invoice("test_invoice.pdf")

        assert phone == "+972541234567"
        assert confidence == 0.95

    @patch('invoice_parser.client')
    def test_extract_phone_from_invoice_not_found(self, mock_client, parser):
        """Test when phone is not found in invoice"""
        # Mock Claude API response with NOT_FOUND
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="NOT_FOUND")]
        mock_client.messages.create.return_value = mock_response

        phone, confidence = parser.extract_phone_from_invoice("test_invoice.pdf")

        assert phone is None
        assert confidence == 0.0

    @patch('invoice_parser.client')
    def test_extract_phone_from_invoice_api_error(self, mock_client, parser):
        """Test handling of API errors"""
        mock_client.messages.create.side_effect = Exception("API Error")

        phone, confidence = parser.extract_phone_from_invoice("test_invoice.pdf")

        assert phone is None
        assert confidence == 0.0

    @patch('invoice_parser.client')
    def test_extract_metadata_success(self, mock_client, parser):
        """Test successful metadata extraction"""
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text='{"customer_name": "John Doe", "invoice_amount": 500, "invoice_date": "2024-01-15", "customer_phone": "+972541234567"}')]
        mock_client.messages.create.return_value = mock_response

        metadata = parser.extract_invoice_metadata("test_invoice.pdf")

        assert metadata["customer_name"] == "John Doe"
        assert metadata["invoice_amount"] == 500
        assert metadata["customer_phone"] == "+972541234567"

    @patch('invoice_parser.client')
    def test_extract_metadata_missing_fields(self, mock_client, parser):
        """Test metadata extraction with missing fields"""
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text='{"customer_name": "Jane Doe", "customer_phone": null}')]
        mock_client.messages.create.return_value = mock_response

        metadata = parser.extract_invoice_metadata("test_invoice.pdf")

        assert metadata["customer_name"] == "Jane Doe"
        assert metadata.get("customer_phone") is None
