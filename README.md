# Gmail to Google Sheets Automation

A Python automation system that reads unread emails from Gmail and logs them into a Google Sheet. Built with OAuth 2.0 authentication, state-based duplicate prevention, and retry logic for reliability.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Gmail Account                                │
│                    (Unread emails in Inbox)                         │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      main.py (Orchestrator)                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                 │
│  │   Gmail     │  │   Sheets    │  │   Email     │                 │
│  │   Service   │  │   Service   │  │   Parser    │                 │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘                 │
│         │                │                │                         │
│         ▼                ▼                ▼                         │
│    OAuth 2.0        OAuth 2.0        HTML → Text                   │
│    Gmail API        Sheets API       Base64 Decode                 │
└──────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        Google Sheet                                  │
│         ┌──────────┬──────────┬──────────┬──────────┐              │
│         │   From   │ Subject  │   Date   │ Content  │              │
│         └──────────┴──────────┴──────────┴──────────┘              │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
├── src/
│   ├── main.py              # Entry point and orchestration
│   ├── gmail_service.py     # Gmail API authentication and operations
│   ├── sheets_service.py    # Google Sheets API operations
│   └── email_parser.py      # Email parsing utilities
├── credentials/
│   └── credentials.json     # OAuth client credentials (not committed)
├── data/
│   └── processed_emails.json # State file for duplicate prevention
├── logs/
│   └── automation.log       # Application logs
├── config.py                # Configuration settings
├── requirements.txt         # Python dependencies
├── Dockerfile              # Container build file
├── docker-compose.yml      # Container orchestration
└── .gitignore              # Git exclusions
```

---

## Setup Instructions

### 1. Google Cloud Project Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the following APIs:
   - Gmail API
   - Google Sheets API
4. Go to **APIs & Services > Credentials**
5. Click **Create Credentials > OAuth client ID**
6. Select **Desktop app** as application type
7. Download the JSON file and save it as `credentials/credentials.json`

### 2. Create a Google Sheet

1. Create a new Google Sheet
2. Add headers in Row 1: `From`, `Subject`, `Date`, `Content`
3. Copy the Sheet ID from the URL:
   ```
   https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID_HERE/edit
   ```
4. Update `config.py`:
   ```python
   SPREADSHEET_ID = 'YOUR_SHEET_ID_HERE'
   ```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. First Run (OAuth Setup)

```bash
python src/main.py
```

A browser window will open for Google account authorization. Grant access to:
- Read Gmail messages
- Modify Gmail messages (to mark as read)
- Edit Google Sheets

After authorization, a `token.json` file is saved for future runs.

### 5. Subsequent Runs

```bash
python src/main.py
```

---

## OAuth Flow Explained

```
┌──────────────────────────────────────────────────────────────────┐
│                      First Run Flow                               │
├──────────────────────────────────────────────────────────────────┤
│  1. Script checks for token.json                                 │
│  2. Not found → Reads credentials.json                           │
│  3. Opens browser for user consent                               │
│  4. User grants Gmail + Sheets permissions                       │
│  5. Receives authorization code                                  │
│  6. Exchanges code for access + refresh tokens                   │
│  7. Saves tokens to token.json                                   │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│                    Subsequent Run Flow                            │
├──────────────────────────────────────────────────────────────────┤
│  1. Script checks for token.json                                 │
│  2. Found → Loads cached credentials                             │
│  3. If expired → Uses refresh token to get new access token      │
│  4. Proceeds with API calls                                      │
└──────────────────────────────────────────────────────────────────┘
```

**Why OAuth 2.0?**
- Industry standard for third-party authorization
- User controls which permissions to grant
- Tokens can be revoked anytime from Google account settings
- No passwords stored in application

---

## Duplicate Prevention Logic

Duplicates are prevented using a state file (`data/processed_emails.json`):

```
┌─────────────────────────────────────────────────────────────────────┐
│                      Duplicate Prevention                            │
├─────────────────────────────────────────────────────────────────────┤
│  1. Load processed_emails.json at startup                           │
│  2. For each unread email:                                          │
│     a. Check if email ID exists in processed set                    │
│     b. If exists → Skip (already processed)                         │
│     c. If new → Process and add to set                              │
│  3. Save updated set to processed_emails.json                       │
└─────────────────────────────────────────────────────────────────────┘
```

**Why email ID based tracking?**
- Gmail message IDs are unique and immutable
- Faster than comparing content (O(1) vs O(n))
- Simple file-based storage - no database required
- Survives script restarts

**State file format:**
```json
{
  "processed_ids": ["18d5a2b3c4d5e6f7", "18d5a2b3c4d5e6f8"]
}
```

---

## Configuration Options

Edit `config.py` to customize behavior:

| Setting | Description | Default |
|---------|-------------|---------|
| `SPREADSHEET_ID` | Target Google Sheet ID | Required |
| `SHEET_RANGE` | Sheet name and column range | `Sheet1!A:D` |
| `SUBJECT_FILTER` | Only process emails containing this text | `None` (all) |
| `MAX_RETRIES` | Retry count for failed API calls | `3` |
| `RETRY_DELAY_SECONDS` | Initial delay between retries | `2` |

### Subject Filtering Example

To only process emails with "Invoice" in the subject:
```python
SUBJECT_FILTER = 'Invoice'
```

---

## Docker Usage

### Build and Run

```bash
# First, complete OAuth locally
python src/main.py

# Then use Docker for subsequent runs
docker-compose build
docker-compose run gmail-automation
```

### Scheduled Runs

For automated scheduling, use cron or Task Scheduler to run:
```bash
docker-compose run gmail-automation
```

---

## Challenge Faced & Solution

**Problem:** Handling nested MIME parts in multipart emails.

Gmail stores email bodies in various formats depending on the sender's client. A single email might have:
- Plain text part
- HTML part
- Nested multipart/alternative inside multipart/mixed

**Solution:** Implemented recursive body extraction in `email_parser.py`:
1. Check for simple body data first
2. Iterate through parts, preferring text/plain
3. Fall back to text/html with HTML-to-text conversion
4. Recurse into nested parts if present

This approach handles all common email formats reliably.

---

## Limitations

1. **Browser Required for Initial Auth**  
   First run requires interactive browser consent. Cannot be fully automated from the start.

2. **Single Account Design**  
   Designed for one Gmail account. Multi-account would require separate token files.

3. **API Rate Limits**  
   Gmail API: 250 quota units/second/user  
   Sheets API: 100 requests/100 seconds/user  
   Mitigated with exponential backoff retry logic.

4. **Local State File**  
   State is stored locally. For distributed systems, would need shared storage (Redis, database).

5. **Token Expiry**  
   Refresh tokens may expire after 6 months of inactivity. Requires re-authentication.

6. **Cell Size Limit**  
   Google Sheets cells have 50,000 character limit. Long emails are truncated.

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `credentials.json not found` | Download from Google Cloud Console |
| `SPREADSHEET_ID not configured` | Set the Sheet ID in config.py |
| `403 Insufficient Permission` | Re-run to trigger new OAuth consent |
| `429 Rate Limit Exceeded` | Wait or reduce batch size |
| `Token has been revoked` | Delete token.json and re-authenticate |

---

## License

MIT License - Feel free to use and modify.
