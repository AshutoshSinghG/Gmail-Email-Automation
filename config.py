# Configuration for Gmail to Sheets Automation

import os

# Base paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CREDENTIALS_DIR = os.path.join(BASE_DIR, 'credentials')
DATA_DIR = os.path.join(BASE_DIR, 'data')
LOGS_DIR = os.path.join(BASE_DIR, 'logs')

# Google API credentials
CREDENTIALS_FILE = os.path.join(CREDENTIALS_DIR, 'credentials.json')
TOKEN_FILE = os.path.join(CREDENTIALS_DIR, 'token.json')

# State persistence
PROCESSED_EMAILS_FILE = os.path.join(DATA_DIR, 'processed_emails.json')

# Gmail API configuration
GMAIL_SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.modify'
]

# Sheets API configuration
SHEETS_SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

# Combined scopes for single OAuth flow
ALL_SCOPES = GMAIL_SCOPES + SHEETS_SCOPES

# Google Sheets configuration
# Replace with your actual Sheet ID from the URL:
# https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID/edit
SPREADSHEET_ID = '1vCwdGQ0B8DRBO4qTqVILF8R5rqSFuNKBV9mqrJIz5_k'
SHEET_RANGE = 'Sheet1!A:D'  # Columns: From, Subject, Date, Content

# Email filtering (optional)
# Set to None to process all emails, or specify a pattern
# Examples: 'Invoice', 'Order Confirmation', None
SUBJECT_FILTER = None

# Retry configuration
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 2

# Logging configuration
LOG_FILE = os.path.join(LOGS_DIR, 'automation.log')
LOG_FORMAT = '%(asctime)s - %(levelname)s - %(message)s'
LOG_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'
