"""
Slack Bot - Socket Mode + OpenCode Parser + Google Sheets

Flow:
1. User @mentions bot with text containing: name, DOB, CCCD, phone
2. Python receives event via Socket Mode
3. Python calls OpenCode to parse and extract 4 fields
4. OpenCode returns structured JSON
5. Python writes to configured Google Sheets
"""

import os
import json
import re
import subprocess
from datetime import datetime
from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

# Load environment variables
load_dotenv()

# Configuration
SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
SLACK_APP_TOKEN = os.getenv("SLACK_APP_TOKEN")
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID")
SHEET_RANGE = os.getenv("SHEET_RANGE", "Sheet1!A:D")
OPENCODE_MODEL = os.getenv("OPENCODE_MODEL_ID", "google/gemini-3-flash-preview")
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

# Initialize Slack App
app = App(token=SLACK_BOT_TOKEN)


def get_sheets_service():
    """Get Google Sheets service instance."""
    creds = Credentials.from_service_account_file(
        "credentials.json",
        scopes=SCOPES
    )
    service = build("sheets", "v4", credentials=creds)
    return service.spreadsheets()


def append_to_sheet(row_data: list) -> dict:
    """Append row data to Google Sheets."""
    sheets_service = get_sheets_service()
    body = {"values": [row_data]}
    
    result = sheets_service.values().append(
        spreadsheetId=SPREADSHEET_ID,
        range=SHEET_RANGE,
        valueInputOption="USER_ENTERED",
        body=body
    ).execute()
    
    return result


def call_opencode_parser(user_msg: str) -> list | None:
    """
    Call OpenCode CLI to parse user input and extract structured data.
    
    Returns dict with: name, dob, cccd, phone
    """
    try:
        # Read AGENTS.md for parsing instructions
        with open("AGENTS.md", "r", encoding="utf-8") as f:
            instruction = f.read().strip()
    except Exception as e:
        print(f"[ERROR] Cannot read AGENTS.md: {e}")
        instruction = "# COMMAND\nExtract user data into JSON.\n# INPUT TEXT TO PROCESS:"

    # Build full prompt
    full_msg = f"{instruction}\n{user_msg}"

    # Build command - use cmd on Windows for npm global scripts
    import shutil
    opencode_path = shutil.which("opencode") or shutil.which("opencode.cmd")
    
    if not opencode_path:
        # Fallback: try common Windows npm paths
        npm_path = os.path.expanduser(r"~\AppData\Roaming\npm\opencode.cmd")
        if os.path.exists(npm_path):
            opencode_path = npm_path
    
    if not opencode_path:
        print("[ERROR] opencode not found in PATH")
        return None
    
    cmd = [opencode_path, "run", "-m", OPENCODE_MODEL]
    
    print(f"[{datetime.now()}] Calling OpenCode ({OPENCODE_MODEL})...")
    
    try:
        result = subprocess.run(
            cmd,
            input=full_msg,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
            shell=False
        )
        
        output = result.stdout.strip()
        print(f"[{datetime.now()}] OpenCode raw output:\n{output}\n---")

        # Extract JSON array from output
        patterns = [
            r'\[[\s\S]*?"name"[\s\S]*?\]',  # JSON array
            r'\[[\s\S]*?\]',                # Any JSON array
            r'\{[\s\S]*?"name"[\s\S]*?\}',  # Single object
        ]
        
        for pattern in patterns:
            match = re.search(pattern, output, re.DOTALL)
            if match:
                try:
                    data = json.loads(match.group())
                    # Handle single object - wrap in array
                    if isinstance(data, dict):
                        data = [data]
                    # Validate array of objects
                    if isinstance(data, list) and len(data) > 0:
                        if all(isinstance(item, dict) and all(k in item for k in ["name", "dob", "cccd", "phone"]) for item in data):
                            return data
                except json.JSONDecodeError:
                    continue

        print("[ERROR] No valid JSON found in OpenCode output")
        return None

    except subprocess.TimeoutExpired:
        print("[ERROR] OpenCode timeout")
        return None
    except Exception as e:
        print(f"[ERROR] OpenCode CLI error: {e}")
        return None


@app.event("app_mention")
def handle_app_mention(event, client, say):
    """Handle @mention events from Slack."""
    channel_id = event["channel"]
    thread_ts = event.get("thread_ts") or event["ts"]
    
    # Get raw message text - let OpenCode handle @mention removal
    user_input = event.get("text", "").strip()
    
    if not user_input:
        say("Bạn chưa nhập thông tin gì cả!", channel=channel_id, thread_ts=thread_ts)
        return

    print(f"[{datetime.now()}] Processing: {user_input}")

    # Add reaction to show processing
    try:
        client.reactions_add(
            channel=channel_id,
            timestamp=thread_ts,
            name="hourglass_flowing_sand"
        )
    except Exception:
        pass

    # Call OpenCode to parse
    extracted_data = call_opencode_parser(user_input)

    if not extracted_data:
        say(
            "❌ Không thể phân tích dữ liệu. Vui lòng thử lại với format rõ ràng hơn.",
            channel=channel_id,
            thread_ts=thread_ts
        )
        return

    # Prepare rows data
    rows = [
        [
            user.get("name", "N/A"),
            user.get("dob", "N/A"),
            user.get("cccd", "N/A"),
            user.get("phone", "N/A")
        ]
        for user in extracted_data
    ]

    # Write to Google Sheets
    try:
        for row in rows:
            append_to_sheet(row)
        
        count = len(rows)
        response = f"✅ *Đã thêm {count} người vào spreadsheet!*"
        
        if count <= 5:
            response += "\n\n"
            for i, row in enumerate(rows, 1):
                response += f"**{i}. {row[0]}**\n"
                response += f"   - Ngày sinh: {row[1]}\n"
                response += f"   - CCCD: {row[2]}\n"
                response += f"   - SDT: {row[3]}\n\n"

        say(response, channel=channel_id, thread_ts=thread_ts)
        
        # Success reaction
        try:
            client.reactions_remove(
                channel=channel_id,
                timestamp=thread_ts,
                name="hourglass_flowing_sand"
            )
            client.reactions_add(
                channel=channel_id,
                timestamp=thread_ts,
                name="white_check_mark"
            )
        except Exception:
            pass
            
        print(f"[{datetime.now()}] Success: {rows}")
        
    except Exception as e:
        error_msg = f"⚠️ Đã phân tích xong nhưng không ghi được vào Sheets: `{str(e)}`"
        say(error_msg, channel=channel_id, thread_ts=thread_ts)
        print(f"[{datetime.now()}] Sheet error: {e}")


if __name__ == "__main__":
    # Validate required files
    if not os.path.exists("credentials.json"):
        print("⚠️  WARNING: credentials.json not found!")
    
    if not os.path.exists("AGENTS.md"):
        print("⚠️  WARNING: AGENTS.md not found!")
    
    # Validate env vars
    required = ["SLACK_BOT_TOKEN", "SLACK_APP_TOKEN", "SPREADSHEET_ID"]
    missing = [v for v in required if not os.getenv(v)]
    
    if missing:
        print(f"❌ Missing required env vars: {missing}")
        print("Copy .env.example to .env and fill in your values")
        exit(1)
    
    print(f"🚀 Slack Bot running")
    print(f"   Model: {OPENCODE_MODEL}")
    print(f"   Sheet: {SPREADSHEET_ID}")
    print("   Press Ctrl+C to stop")
    
    handler = SocketModeHandler(app, SLACK_APP_TOKEN)
    handler.start()