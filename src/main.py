# Main orchestration script for Gmail to Sheets automation

import os
import sys
import json
import logging

# Add parent directory to path for config import
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from gmail_service import authenticate as gmail_auth, get_unread_emails, get_email_details, mark_as_read
from sheets_service import authenticate as sheets_auth, append_row
from email_parser import parse_email


def setup_logging():
    """Configure logging with file and console output."""
    os.makedirs(os.path.dirname(config.LOG_FILE), exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format=config.LOG_FORMAT,
        datefmt=config.LOG_DATE_FORMAT,
        handlers=[
            logging.FileHandler(config.LOG_FILE),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)


def load_processed_ids():
    """Load set of already processed email IDs from state file."""
    if not os.path.exists(config.PROCESSED_EMAILS_FILE):
        return set()
    
    try:
        with open(config.PROCESSED_EMAILS_FILE, 'r') as f:
            data = json.load(f)
            return set(data.get('processed_ids', []))
    except (json.JSONDecodeError, IOError):
        return set()


def save_processed_ids(processed_ids):
    """Save processed email IDs to state file."""
    os.makedirs(os.path.dirname(config.PROCESSED_EMAILS_FILE), exist_ok=True)
    
    with open(config.PROCESSED_EMAILS_FILE, 'w') as f:
        json.dump({'processed_ids': list(processed_ids)}, f, indent=2)


def process_emails():
    """Main processing loop."""
    logger = setup_logging()
    logger.info('Starting Gmail to Sheets automation')
    
    # Validate configuration
    if config.SPREADSHEET_ID == 'YOUR_SPREADSHEET_ID_HERE':
        logger.error('Please set SPREADSHEET_ID in config.py')
        sys.exit(1)
    
    # Authenticate with both APIs
    logger.info('Authenticating with Gmail API')
    gmail_service = gmail_auth()
    
    logger.info('Authenticating with Sheets API')
    sheets_service = sheets_auth()
    
    # Load state
    processed_ids = load_processed_ids()
    logger.info(f'Loaded {len(processed_ids)} previously processed email IDs')
    
    # Fetch unread emails
    messages = get_unread_emails(gmail_service)
    
    if not messages:
        logger.info('No unread emails to process')
        return
    
    # Process each email
    new_count = 0
    skip_count = 0
    error_count = 0
    
    for msg in messages:
        message_id = msg['id']
        
        # Skip already processed emails
        if message_id in processed_ids:
            skip_count += 1
            continue
        
        try:
            # Get full email details
            full_message = get_email_details(gmail_service, message_id)
            
            # Parse email content
            email_data = parse_email(full_message)
            
            # Prepare row data
            row = [
                email_data['from'],
                email_data['subject'],
                email_data['date'],
                email_data['content']
            ]
            
            # Append to sheet
            append_row(sheets_service, row)
            logger.info(f'Added email: {email_data["subject"][:50]}')
            
            # Mark as read in Gmail
            mark_as_read(gmail_service, message_id)
            
            # Update state
            processed_ids.add(message_id)
            new_count += 1
            
        except Exception as e:
            logger.error(f'Failed to process email {message_id}: {e}')
            error_count += 1
            continue
    
    # Save updated state
    save_processed_ids(processed_ids)
    
    # Summary
    logger.info(f'Processing complete: {new_count} new, {skip_count} skipped, {error_count} errors')


if __name__ == '__main__':
    process_emails()
