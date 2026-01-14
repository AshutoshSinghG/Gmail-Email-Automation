# Email parsing utilities for extracting structured data from Gmail messages

import base64
import re
import logging
from datetime import datetime
from bs4 import BeautifulSoup


logger = logging.getLogger(__name__)


def parse_email(message):
    """
    Parse a Gmail message into structured data.
    
    Args:
        message: Raw Gmail message from API
        
    Returns:
        dict with from, subject, date, content fields
    """
    headers = message.get('payload', {}).get('headers', [])
    
    # Extract headers into dict for easy lookup
    header_dict = {h['name'].lower(): h['value'] for h in headers}
    
    sender = header_dict.get('from', 'Unknown')
    subject = header_dict.get('subject', 'No Subject')
    date_str = header_dict.get('date', '')
    
    # Format date consistently
    date = format_date(date_str)
    
    # Extract body content
    content = extract_body(message.get('payload', {}))
    
    return {
        'from': sender,
        'subject': subject,
        'date': date,
        'content': content
    }


def extract_body(payload):
    """
    Extract email body from message payload.
    Handles both plain text and HTML content.
    """
    body = ''
    
    # Check for simple body
    if 'body' in payload and payload['body'].get('data'):
        body = decode_base64(payload['body']['data'])
        mime_type = payload.get('mimeType', '')
        if 'html' in mime_type:
            body = html_to_text(body)
        return clean_text(body)
    
    # Handle multipart messages
    parts = payload.get('parts', [])
    for part in parts:
        mime_type = part.get('mimeType', '')
        
        # Prefer plain text
        if mime_type == 'text/plain':
            if part.get('body', {}).get('data'):
                body = decode_base64(part['body']['data'])
                return clean_text(body)
        
        # Fall back to HTML
        elif mime_type == 'text/html':
            if part.get('body', {}).get('data'):
                html_body = decode_base64(part['body']['data'])
                body = html_to_text(html_body)
        
        # Recurse into nested parts
        elif 'parts' in part:
            nested_body = extract_body(part)
            if nested_body:
                return nested_body
    
    return clean_text(body) if body else '[No content]'


def decode_base64(data):
    """
    Decode base64url encoded string.
    """
    try:
        # Gmail uses URL-safe base64
        decoded = base64.urlsafe_b64decode(data)
        return decoded.decode('utf-8', errors='replace')
    except Exception as e:
        logger.warning(f'Failed to decode base64: {e}')
        return ''


def html_to_text(html_content):
    """
    Convert HTML content to plain text.
    Strips tags and cleans up whitespace.
    """
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Remove script and style elements
        for element in soup(['script', 'style', 'head', 'meta']):
            element.decompose()
        
        # Get text with newlines for block elements
        text = soup.get_text(separator='\n')
        return clean_text(text)
        
    except Exception as e:
        logger.warning(f'Failed to parse HTML: {e}')
        return html_content


def clean_text(text):
    """
    Clean up text by normalizing whitespace.
    """
    if not text:
        return ''
    
    # Replace multiple whitespace with single space
    text = re.sub(r'[ \t]+', ' ', text)
    
    # Replace multiple newlines with double newline
    text = re.sub(r'\n\s*\n', '\n\n', text)
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    # Limit length to prevent sheet cell overflow
    max_length = 50000  # Google Sheets cell limit
    if len(text) > max_length:
        text = text[:max_length] + '...[truncated]'
    
    return text


def format_date(date_str):
    """
    Parse email date string into consistent format.
    """
    if not date_str:
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    # Common email date formats
    formats = [
        '%a, %d %b %Y %H:%M:%S %z',
        '%a, %d %b %Y %H:%M:%S %Z',
        '%d %b %Y %H:%M:%S %z',
        '%a, %d %b %Y %H:%M:%S',
    ]
    
    # Clean up date string
    date_str = date_str.strip()
    # Remove parenthetical timezone names like (UTC)
    date_str = re.sub(r'\s*\([^)]+\)\s*$', '', date_str)
    
    for fmt in formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            return dt.strftime('%Y-%m-%d %H:%M:%S')
        except ValueError:
            continue
    
    # Return original if parsing fails
    logger.debug(f'Could not parse date: {date_str}')
    return date_str
