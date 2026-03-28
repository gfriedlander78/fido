"""
Configuration for Office Dog Bot.
Loads environment variables and defines constants.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Slack
SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
SLACK_APP_TOKEN = os.getenv("SLACK_APP_TOKEN")
SLACK_SIGNING_SECRET = os.getenv("SLACK_SIGNING_SECRET")

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Guru Knowledge Base
GURU_USER_EMAIL = os.getenv("GURU_USER_EMAIL")
GURU_API_TOKEN = os.getenv("GURU_API_TOKEN")

# Dog personality
DOG_NAME = os.getenv("DOG_NAME", "Office Dog")

# Raleigh, NC coordinates (for weather/traffic)
OFFICE_LAT = 35.7796
OFFICE_LON = -78.6382

# Quiet hours: no celebrations or loud announcements
QUIET_HOURS_START = 18  # 6 PM
QUIET_HOURS_END = 8     # 8 AM

# Rate limiting: max celebrations per hour
MAX_CELEBRATIONS_PER_HOUR = 3

# Channels the bot posts to (customize these to match your Slack)
CHANNEL_ANNOUNCEMENTS = "#announcements"
CHANNEL_KUDOS = "#kudos"
CHANNEL_GENERAL = "#general"

# Launch event: authorized Slack user IDs who can trigger beats 1-9
# Find these in Slack: click someone's profile > "..." > "Copy member ID"
# Greg + Richard + Margo + Jeff
LAUNCH_EVENT_USERS = [
    x.strip() for x in
    os.getenv("LAUNCH_EVENT_USERS", "").split(",") if x.strip()
]
