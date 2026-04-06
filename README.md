# Slack Bot - Socket Mode Setup Guide

## Prerequisites

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Slack App Setup

1. **Go to Slack API Dashboard**: https://api.slack.com/apps
2. **Create New App** → "From scratch"
3. **Enable Socket Mode**:
   - Socket Mode → Enable Socket Mode
   - Copy the App-Level Token (xapp-xxx) → add to `.env` as `SLACK_APP_TOKEN`

4. **Add Bot Scopes** (OAuth & Permissions):
   - Scopes needed:
     - `chat:write`
     - `reactions:read`
     - `reactions:write`
     - `app_mentions:read`
     - `im:read`
     - `im:write`

5. **Subscribe to Events**:
   - Event Subscriptions → Enable Events
   - Subscribe to bot events:
     - `app_mention`
     - `message.im`

6. **Install to Workspace**:
   - Install to Workspace button

### 3. Google Cloud Setup

1. **Create Project**: https://console.cloud.google.com/
2. **Enable APIs**:
   - Google Sheets API
3. **Create Service Account**:
   - IAM & Admin → Service Accounts → Create
   - Grant access to both Editor and Sheets Viewer roles
4. **Download JSON Key**:
   - Service Account → Keys → Add Key → JSON
   - Save as `credentials.json` in this folder
5. **Share Google Sheet**:
   - Open your Google Sheet
   - Share → Add service account email (`xxx@xxx.iam.gserviceaccount.com`)
   - Give Editor access

### 4. Environment Configuration

```bash
cp .env.example .env
```

Edit `.env`:
```
SLACK_BOT_TOKEN=xoxb-your-bot-token
SLACK_APP_TOKEN=xapp-your-app-token
SPREADSHEET_ID=your-sheet-id-from-url
SHEET_NAME=Sheet1
OPENCODE_MODEL_ID=google/gemini-3-flash-preview
```

### 5. Prepare Google Sheet

Create columns in row 1:
| A | B | C | D |
|---|---|---|---|
| Họ và tên | Ngày sinh | CCCD | SDT |

### 6. Run the Bot

```bash
python main.py
```

## Usage

In Slack, @mention the bot:

```
@YourBot nguyễn thị b 03/03/2006 cccd 0293489283472384 sdt: 0987654321
```

Or simpler:

```
@YourBot nguyễn thị b 03/03/2006
0293489283472384
0987654321
```

## Troubleshooting

### "App not installed" error
- Reinstall the app to workspace

### "Spreadsheet not found"
- Verify SPREADSHEET_ID is correct
- Ensure credentials.json is valid

### "Permission denied" writing to sheet
- Share the sheet with service account email
- Check service account has Editor access

### OpenCode not found
- Ensure `opencode` CLI is in PATH
- Or use full path: `opencode` or `./opencode`
