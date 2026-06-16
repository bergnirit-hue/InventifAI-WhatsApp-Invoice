import logging
from typing import Optional, List, Tuple
from datetime import datetime
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google.auth.oauthlib.flow import InstalledAppFlow
from google_auth_httplib2 import AuthorizedHttp
from googleapiclient.discovery import build
import base64
import os

from config import settings

logger = logging.getLogger(__name__)

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']


class GmailService:
    def __init__(self):
        self.service = None
        self._init_service()

    def _init_service(self):
        """Initialize Gmail API service with existing refresh token"""
        try:
            creds = Credentials(
                token=None,
                refresh_token=settings.gmail_refresh_token,
                token_uri='https://oauth2.googleapis.com/token',
                client_id=settings.google_client_id,
                client_secret=settings.google_client_secret
            )
            self.service = build('gmail', 'v1', credentials=creds)
            logger.info("Gmail API service initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Gmail API: {e}")
            raise

    def get_sent_folder_id(self) -> Optional[str]:
        """Get the ID of the sent folder (usually [Gmail]/Sent Mail)"""
        try:
            results = self.service.users().labels().list(userId='me').execute()
            labels = results.get('labels', [])
            for label in labels:
                if label['name'] in ['[Gmail]/Sent Mail', 'Sent']:
                    return label['id']
            logger.warning("Sent folder not found")
            return None
        except Exception as e:
            logger.error(f"Failed to get sent folder: {e}")
            return None

    def get_recent_emails_with_attachments(self, max_results: int = 10) -> List[dict]:
        """
        Get recent emails from sent folder with attachments (invoices)

        Returns list of email metadata with attachment info
        """
        try:
            sent_folder_id = self.get_sent_folder_id()
            if not sent_folder_id:
                return []

            # Query for emails with attachments
            query = f'label:{sent_folder_id} has:attachment'
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()

            messages = results.get('messages', [])
            email_data = []

            for message in messages:
                msg = self.service.users().messages().get(
                    userId='me',
                    id=message['id'],
                    format='full'
                ).execute()

                # Extract attachments
                attachments = self._extract_attachments(msg)
                if attachments:
                    headers = msg['payload']['headers']
                    email_info = {
                        'gmail_message_id': msg['id'],
                        'subject': self._get_header(headers, 'Subject'),
                        'from': self._get_header(headers, 'From'),
                        'to': self._get_header(headers, 'To'),
                        'date': self._get_header(headers, 'Date'),
                        'attachments': attachments
                    }
                    email_data.append(email_info)

            return email_data
        except Exception as e:
            logger.error(f"Failed to get recent emails: {e}")
            return []

    def _get_header(self, headers: List[dict], name: str) -> Optional[str]:
        """Extract header value by name"""
        for header in headers:
            if header['name'] == name:
                return header['value']
        return None

    def _extract_attachments(self, message: dict) -> List[dict]:
        """Extract attachment info from a message"""
        attachments = []
        parts = message['payload'].get('parts', [])

        for part in parts:
            if part['filename']:
                attachment_info = {
                    'filename': part['filename'],
                    'mimetype': part['mimeType'],
                    'attachment_id': part['body'].get('attachmentId')
                }
                attachments.append(attachment_info)

        return attachments

    def download_attachment(self, message_id: str, attachment_id: str, filename: str) -> Optional[bytes]:
        """Download an attachment from Gmail"""
        try:
            attachment = self.service.users().messages().attachments().get(
                userId='me',
                messageId=message_id,
                id=attachment_id
            ).execute()

            data = attachment['data']
            file_data = base64.urlsafe_b64decode(data)
            return file_data
        except Exception as e:
            logger.error(f"Failed to download attachment {filename}: {e}")
            return None

    def save_attachment_locally(self, message_id: str, attachment_id: str, filename: str, save_dir: str = './invoices') -> Optional[str]:
        """Download and save attachment locally"""
        try:
            os.makedirs(save_dir, exist_ok=True)
            file_data = self.download_attachment(message_id, attachment_id, filename)
            if file_data:
                file_path = os.path.join(save_dir, filename)
                with open(file_path, 'wb') as f:
                    f.write(file_data)
                logger.info(f"Saved attachment: {file_path}")
                return file_path
            return None
        except Exception as e:
            logger.error(f"Failed to save attachment locally: {e}")
            return None
