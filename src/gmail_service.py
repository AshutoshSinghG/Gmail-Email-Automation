# Gmail API service for authentication and email operations

import os
import base64
import time
import logging
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config


logger = logging.getLogger(__name__)


def authenticate():
    """
    Authenticate with Gmail API using OAuth 2.0.
    Returns a Gmail service instance.
    
    First run opens browser for consent. Token is cached for subsequent runs.
    """
    creds = None
    
    # Check for existing token
    if os.path.exists(config.TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(config.TOKEN_FILE, config.ALL_SCOPES)
    
    # Refresh or get new credentials if needed
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            logger.info('Refreshing expired token')
            creds.refresh(Request())
        else:
            if not os.path.exists(config.CREDENTIALS_FILE):
                raise FileNotFoundError(
                    f'credentials.json not found at {config.CREDENTIALS_FILE}. '
                    'Download it from Google Cloud Console.'
                )
            logger.info('Starting OAuth flow - browser will open for consent')
            flow = InstalledAppFlow.from_client_secrets_file(
                config.CREDENTIALS_FILE, config.ALL_SCOPES
            )
            creds = flow.run_local_server(port=0)
        
        # Save token for next run
        os.makedirs(os.path.dirname(config.TOKEN_FILE), exist_ok=True)
        with open(config.TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())
        logger.info('Token saved successfully')
    
    service = build('gmail', 'v1', credentials=creds)
    return service


def get_unread_emails(service, max_results=100):
    """
    Fetch unread emails from inbox.
    Returns list of message objects with id and threadId.
    """
    try:
        query = 'is:unread in:inbox'
        
        # Add subject filter if configured
        if config.SUBJECT_FILTER:
            query += f' subject:{config.SUBJECT_FILTER}'
            logger.info(f'Filtering emails with subject containing: {config.SUBJECT_FILTER}')
        
        results = service.users().messages().list(
            userId='me',
            q=query,
            maxResults=max_results
        ).execute()
        
        messages = results.get('messages', [])
        logger.info(f'Found {len(messages)} unread emails')
        return messages
        
    except HttpError as e:
        logger.error(f'Failed to fetch emails: {e}')
        raise


def get_email_details(service, message_id, retry_count=0):
    """
    Get full email content by message ID.
    Returns raw message with headers and body.
    """
    try:
        message = service.users().messages().get(
            userId='me',
            id=message_id,
            format='full'
        ).execute()
        return message
        
    except HttpError as e:
        if e.resp.status in [429, 500, 503] and retry_count < config.MAX_RETRIES:
            wait_time = config.RETRY_DELAY_SECONDS * (2 ** retry_count)
            logger.warning(f'API error {e.resp.status}, retrying in {wait_time}s')
            time.sleep(wait_time)
            return get_email_details(service, message_id, retry_count + 1)
        logger.error(f'Failed to get email {message_id}: {e}')
        raise


def mark_as_read(service, message_id, retry_count=0):
    """
    Mark an email as read by removing UNREAD label.
    """
    try:
        service.users().messages().modify(
            userId='me',
            id=message_id,
            body={'removeLabelIds': ['UNREAD']}
        ).execute()
        logger.debug(f'Marked email {message_id} as read')
        
    except HttpError as e:
        if e.resp.status in [429, 500, 503] and retry_count < config.MAX_RETRIES:
            wait_time = config.RETRY_DELAY_SECONDS * (2 ** retry_count)
            logger.warning(f'API error {e.resp.status}, retrying in {wait_time}s')
            time.sleep(wait_time)
            return mark_as_read(service, message_id, retry_count + 1)
        logger.error(f'Failed to mark email {message_id} as read: {e}')
        raise
