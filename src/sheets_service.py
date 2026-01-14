# Google Sheets API service for appending email data

import os
import time
import logging
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config


logger = logging.getLogger(__name__)


def authenticate():
    """
    Authenticate with Sheets API using existing OAuth token.
    Assumes Gmail auth has already run and created token.json
    """
    if not os.path.exists(config.TOKEN_FILE):
        raise FileNotFoundError(
            'Token file not found. Run Gmail authentication first.'
        )
    
    creds = Credentials.from_authorized_user_file(config.TOKEN_FILE, config.ALL_SCOPES)
    service = build('sheets', 'v4', credentials=creds)
    return service


def append_row(service, values, retry_count=0):
    """
    Append a single row to the configured Google Sheet.
    
    Args:
        service: Sheets API service instance
        values: List of values [from, subject, date, content]
    """
    try:
        body = {
            'values': [values]
        }
        
        result = service.spreadsheets().values().append(
            spreadsheetId=config.SPREADSHEET_ID,
            range=config.SHEET_RANGE,
            valueInputOption='RAW',
            insertDataOption='INSERT_ROWS',
            body=body
        ).execute()
        
        updated_range = result.get('updates', {}).get('updatedRange', 'unknown')
        logger.debug(f'Appended row to {updated_range}')
        return result
        
    except HttpError as e:
        if e.resp.status in [429, 500, 503] and retry_count < config.MAX_RETRIES:
            wait_time = config.RETRY_DELAY_SECONDS * (2 ** retry_count)
            logger.warning(f'Sheets API error {e.resp.status}, retrying in {wait_time}s')
            time.sleep(wait_time)
            return append_row(service, values, retry_count + 1)
        logger.error(f'Failed to append row: {e}')
        raise


def append_rows_batch(service, rows, retry_count=0):
    """
    Append multiple rows in a single API call for efficiency.
    
    Args:
        service: Sheets API service instance
        rows: List of row values, each row is [from, subject, date, content]
    """
    if not rows:
        return None
        
    try:
        body = {
            'values': rows
        }
        
        result = service.spreadsheets().values().append(
            spreadsheetId=config.SPREADSHEET_ID,
            range=config.SHEET_RANGE,
            valueInputOption='RAW',
            insertDataOption='INSERT_ROWS',
            body=body
        ).execute()
        
        updated_rows = result.get('updates', {}).get('updatedRows', 0)
        logger.info(f'Appended {updated_rows} rows to sheet')
        return result
        
    except HttpError as e:
        if e.resp.status in [429, 500, 503] and retry_count < config.MAX_RETRIES:
            wait_time = config.RETRY_DELAY_SECONDS * (2 ** retry_count)
            logger.warning(f'Sheets API error {e.resp.status}, retrying in {wait_time}s')
            time.sleep(wait_time)
            return append_rows_batch(service, rows, retry_count + 1)
        logger.error(f'Failed to append rows: {e}')
        raise
