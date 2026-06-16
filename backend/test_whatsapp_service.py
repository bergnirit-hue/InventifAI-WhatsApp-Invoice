"""Unit tests for whatsapp_service.py"""

import pytest
from unittest.mock import patch, MagicMock
from whatsapp_service import WhatsAppService


class TestWhatsAppService:
    """Test WhatsApp API integration"""

    @pytest.fixture
    def service(self):
        with patch.dict('os.environ', {
            'WHATSAPP_API_KEY': 'test_key',
            'WHATSAPP_PHONE_NUMBER_ID': 'test_phone_id',
            'WHATSAPP_BUSINESS_ACCOUNT_ID': 'test_account_id'
        }):
            from config import settings
            # Reload to pick up mocked env vars
            return WhatsAppService()

    def test_validate_phone_valid_e164(self, service):
        """Test valid E.164 format phone"""
        assert service._validate_phone("+972541234567") is True

    def test_validate_phone_missing_plus(self, service):
        """Test phone without + is invalid"""
        assert service._validate_phone("972541234567") is False

    def test_validate_phone_too_short(self, service):
        """Test phone that's too short"""
        assert service._validate_phone("+123") is False

    def test_validate_phone_empty(self, service):
        """Test empty phone"""
        assert service._validate_phone("") is False

    @patch('whatsapp_service.requests.post')
    def test_send_invoice_success(self, mock_post, service):
        """Test successful invoice send"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'messages': [{'id': 'wamid_123'}]
        }
        mock_post.return_value = mock_response

        with patch.object(service, '_upload_file', return_value='https://example.com/invoice.pdf'):
            success, message_id, error = service.send_invoice("+972541234567", "invoice.pdf", 1)

        assert success is True
        assert message_id == 'wamid_123'
        assert error is None

    @patch('whatsapp_service.requests.post')
    def test_send_invoice_api_error(self, mock_post, service):
        """Test API error during send"""
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.text = '{"error": "Invalid phone"}'
        mock_post.return_value = mock_response

        with patch.object(service, '_upload_file', return_value='https://example.com/invoice.pdf'):
            success, message_id, error = service.send_invoice("+972541234567", "invoice.pdf", 1)

        assert success is False
        assert message_id is None
        assert error is not None

    def test_send_invoice_invalid_phone(self, service):
        """Test sending to invalid phone format"""
        success, message_id, error = service.send_invoice("invalid_phone", "invoice.pdf", 1)

        assert success is False
        assert message_id is None
        assert error is not None

    @patch('whatsapp_service.requests.post')
    def test_send_invoice_upload_failure(self, mock_post, service):
        """Test when file upload fails"""
        with patch.object(service, '_upload_file', return_value=None):
            success, message_id, error = service.send_invoice("+972541234567", "invoice.pdf", 1)

        assert success is False
        assert error == "Failed to upload invoice file to WhatsApp"

    @patch('whatsapp_service.requests.get')
    def test_get_message_status_delivered(self, mock_get, service):
        """Test getting message delivery status"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'status': 'delivered'}
        mock_get.return_value = mock_response

        status = service.get_message_status('wamid_123')

        assert status == 'delivered'

    @patch('whatsapp_service.requests.get')
    def test_get_message_status_error(self, mock_get, service):
        """Test error getting message status"""
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response

        status = service.get_message_status('invalid_id')

        assert status is None
