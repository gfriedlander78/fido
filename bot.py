"""
Office Dog Slack Bot (Fido)
Main bot file -- handles all Slack commands, events, and message routing.

Run with: python bot.py
"""

import os
import re
from datetime import datetime
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

import config
import personality
import weather
import traffic
import calendar_module

# ─── Initialize Slack App ───────────────────────────────────────────────────

app = App(token=config.SLACK_BOT_TOKEN, signing_secret=config.SLACK_SIGNING_SECRET)


# ─── Rate Limiting ──────────────────────────────────────────────────────────

celebration_log = []  # timestamps of recent celebrations


def _can_celebrate():
    """Check if we're within rate limits for celebrations."""
    now = datetime.now()
    hour = now.hour

    # Quiet hours check
    if hour >= config.QUIET_HOURS_START or hour < config.QUIET_HOURS_END:
        return False

    # Rate limit check: clear old entries, check count
    cutoff = now.timestamp() - 3600  # last hour
    recent = [t for t in celebration_log if t > cutoff]
    celebration_log.clear()
    celebration_log.extend(recent)

    if len(celebration_log) >= config.MAX_CELEBRATIONS_PER_HOUR:
        return False

    celebration_log.append(now.timestamp())
    return True


# ─── Slash Commands ─────────────────────────────────────────────────────────

@app.command("/dog")
def handle_dog_command(ack, respond, command, client):
    """
    Main /dog command router.
    Usage:
        /dog weather        - current weather
        /dog forecast       - today's forecast
        /dog traffic        - Raleigh traffic summary
        /dog leavetime      - best time to leave
        /dog sing           - play the AAE company song
        /dog ooo            - who's out of office today
        /dog ooo week       - who's out this week
        /dog holidays       - upcoming company holidays
        /dog today          - morning summary (OOO + events)
        /dog kudos @person reason  - give someone kudos
        /dog hype           - get a pep talk
        /dog help           - show available commands
        /dog ask [question] - ask the dog anything
    """
    ack()  # acknowledge the command immediately (Slack requires this within 3 seconds)

    text = command.get("text", "").strip()
    user_id = command["user_id"]
    channel_id = command["channel_id"]

    # Get the user's display name
    try:
        user_info = client.users_info(user=user_id)
        user_name = user_info["user"]["profile"].get("first_name") or user_info["user"]["profile"].get("display_name") or "friend"
    except Exception:
        user_name = "friend"

    # Route to the right handler (using respond instead of say so it works in any channel)
    if not text or text == "help":
        _handle_help(respond)
    elif text == "weather":
        _handle_weather(respond)
    elif text == "forecast":
        _handle_forecast(respond)
    elif text == "traffic":
        _handle_traffic(respond, client, user_id)
    elif text == "leavetime":
        _handle_leavetime(respond)
    elif text == "ooo" or text == "out":
        _handle_ooo(respond)
    elif text == "ooo week" or text == "out week":
        _handle_ooo_week(respond)
    elif text == "holidays":
        _handle_holidays(respond)
    elif text == "today":
        _handle_today(respond)
    elif text == "sing" or text == "song":
        _handle_sing(respond, client, user_id)
    elif text == "hype":
        _handle_hype(respond)
    elif text.startswith("kudos"):
        _handle_kudos(text, respond, user_name)
    elif text.startswith("ask"):
        question = text[3:].strip()
        _handle_ask(question, respond, user_name)
    else:
        # Treat anything unrecognized as a question
        _handle_ask(text, respond, user_name)


def _handle_help(say):
    say(
        "🤖 I can help with:\n"
        "• `/dog weather` - Current Raleigh weather\n"
        "• `/dog forecast` - Today's forecast + wellness walk advisory\n"
        "• `/dog traffic` - Raleigh commute check\n"
        "• `/dog leavetime` - Best time to head out\n"
        "• `/dog ooo` - Who's out of office today\n"
        "• `/dog ooo week` - Who's out this week\n"
        "• `/dog holidays` - Upcoming company holidays\n"
        "• `/dog today` - Morning summary (OOO + events)\n"
        "• `/dog sing` - Play the AAE company song\n"
        "• `/dog kudos @name reason` - Shoutout someone\n"
        "• `/dog hype` - Quick pep talk\n"
        "• `/dog ask [anything]` - Ask me a question\n"
        "\nOr just type `/dog [your question]` and I'll do my best."
    )


def _handle_weather(say):
    result = weather.get_current_weather()
    say(result)


def _handle_forecast(say):
    result = weather.get_daily_forecast()
    say(result)


def _handle_traffic(say, client, user_id):
    # Post a brief summary publicly
    say("🚦 Pulling up Raleigh traffic. Sending you details in a DM.")

    # Send the detailed info via DM (privacy: no addresses in public channels)
    try:
        dm = client.conversations_open(users=[user_id])
        dm_channel = dm["channel"]["id"]
        detailed = traffic.get_commute_for_dm()
        client.chat_postMessage(channel=dm_channel, text=detailed)
    except Exception as e:
        say(f"Couldn't open a DM. Make sure I'm allowed to message you. (Error: {e})")


def _handle_leavetime(say):
    result = traffic.get_leave_recommendation()
    say(result)


def _handle_ooo(say):
    result = calendar_module.get_whos_out_today()
    say(result)


def _handle_ooo_week(say):
    result = calendar_module.get_whos_out_this_week()
    say(result)


def _handle_holidays(say):
    result = calendar_module.get_upcoming_holidays()
    say(result)


def _handle_today(say):
    result = calendar_module.get_today_summary()
    say(result)


def _handle_sing(respond, client, user_id):
    # Share the existing Slack-hosted file link so it plays inline
    respond(
        "🎶 You asked for it. This is our anthem. Turn it up.\n\n"
        "https://aae.slack.com/files/U045PBM37/F0ANRB20073/aae-intelligence.mp3"
    )


def _handle_kudos(text, say, sender_name):
    # Parse: "kudos @person for doing something great"
    # Try to extract a mention and the reason
    parts = text.replace("kudos", "", 1).strip()

    # Look for a Slack user mention pattern <@U12345>
    mention_match = re.search(r"<@(U\w+)>", parts)
    if mention_match:
        mentioned_user = mention_match.group(0)  # keeps the <@U...> format for Slack rendering
        reason = parts[mention_match.end():].strip()
        reason = reason.lstrip("for").strip()  # remove leading "for" if present

        if not reason:
            reason = "being great"

        if _can_celebrate():
            kudos_msg = personality.generate_kudos_message(mentioned_user, reason)
            say(f"🎉 {kudos_msg}")
        else:
            say(f"🎉 Kudos to {mentioned_user} for {reason}! (Keeping it low-key right now.)")
    else:
        say("Usage: `/dog kudos @someone for [reason]`\nExample: `/dog kudos @Sarah for closing the Henderson deal`")


def _handle_hype(say):
    if _can_celebrate():
        pep = personality.generate_pep_talk()
        say(f"🔥 {pep}")
    else:
        say("I'm in quiet mode right now, but here's a silent fist bump. You're doing great. 👊")


def _handle_ask(question, say, user_name):
    if not question:
        say("Ask me something! Example: `/dog ask what are the office hours?`")
        return

    response = personality.get_response(question, user_name=user_name)
    say(response)


# ─── Message Listeners (auto-triggers from channels) ───────────────────────

@app.event("message")
def handle_message_events(event, say, client):
    """
    Listen for messages in channels the bot is in.
    Auto-triggers for kudos keywords, etc.
    """
    text = event.get("text", "").lower()
    channel = event.get("channel", "")
    user_id = event.get("user", "")

    # Ignore bot messages to prevent loops
    if event.get("bot_id") or event.get("subtype") == "bot_message":
        return

    # Auto-detect kudos/shoutout keywords in monitored channels
    kudos_keywords = ["kudos", "shoutout", "props to", "big win", "great job", "killed it"]
    if any(kw in text for kw in kudos_keywords):
        if _can_celebrate():
            try:
                user_info = client.users_info(user=user_id)
                user_name = user_info["user"]["profile"].get("first_name", "someone")
            except Exception:
                user_name = "someone"

            # React with an emoji instead of a full message (less spammy)
            try:
                client.reactions_add(
                    channel=channel,
                    timestamp=event["ts"],
                    name="fire"
                )
            except Exception:
                pass  # reaction might already exist or bot might not have permission


@app.event("app_mention")
def handle_app_mention(event, say, client):
    """When someone @mentions the bot directly, respond conversationally."""
    text = event.get("text", "")
    user_id = event.get("user", "")

    # Strip the bot mention from the text
    clean_text = re.sub(r"<@\w+>", "", text).strip()

    try:
        user_info = client.users_info(user=user_id)
        user_name = user_info["user"]["profile"].get("first_name", "friend")
    except Exception:
        user_name = "friend"

    if not clean_text:
        say(f"Hey {user_name}! Need something? Try `/dog help` to see what I can do.")
        return

    response = personality.get_response(clean_text, user_name=user_name)
    say(response)


# ─── Startup ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"🤖 {config.DOG_NAME} (Fido) is starting up...")
    print(f"   Quiet hours: {config.QUIET_HOURS_START}:00 - {config.QUIET_HOURS_END}:00")
    print(f"   Max celebrations/hour: {config.MAX_CELEBRATIONS_PER_HOUR}")
    print()

    handler = SocketModeHandler(app, config.SLACK_APP_TOKEN)
    print("✅ Connected to Slack. Fido is online.")
    print("   Listening for /dog commands and messages...")
    print("   Press Ctrl+C to stop.")
    print()
    handler.start()
