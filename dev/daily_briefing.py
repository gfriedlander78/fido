"""
Daily Morning Briefing for Fido.
Compiles a morning summary and posts it to a Slack channel on a schedule.

Includes: date, weather, birthdays, work anniversaries, who's out, upcoming holidays.
"""

from datetime import datetime
import weather
import calendar_module
import bonusly_module
import config


def build_morning_briefing():
    """
    Build the full morning briefing message.
    Returns a formatted string ready to post in Slack.
    """
    now = datetime.now()
    date_str = now.strftime("%A, %B %-d, %Y")

    sections = []

    # ── Header ──────────────────────────────────────────────────────────
    greeting = _pick_greeting(now)
    sections.append(f":sunrise: *{greeting}* Happy {date_str}.\n")

    # ── Weather ─────────────────────────────────────────────────────────
    try:
        weather_info = weather.get_current_weather()
        sections.append(f":partly_sunny: *Weather*\n{weather_info}\n")
    except Exception as e:
        sections.append(f":partly_sunny: *Weather*\nCouldn't fetch weather this morning. ({e})\n")

    # ── Birthdays ──────────────────────────────────────────────────────
    try:
        birthday_msg = bonusly_module.format_birthdays_for_briefing()
        if birthday_msg:
            sections.append(f"{birthday_msg}\n")
    except Exception:
        pass  # Bonusly might not be configured yet

    # ── Work Anniversaries ────────────────────────────────────────────
    try:
        anniv_msg = bonusly_module.format_anniversaries_for_briefing()
        if anniv_msg:
            sections.append(f"{anniv_msg}\n")
    except Exception:
        pass

    # ── Who's Out ───────────────────────────────────────────────────────
    try:
        ooo_info = calendar_module.get_whos_out_today()
        sections.append(f":palm_tree: *Out of Office*\n{ooo_info}\n")
    except Exception as e:
        sections.append(f":palm_tree: *Out of Office*\nCouldn't check the calendar. ({e})\n")

    # ── Holidays ────────────────────────────────────────────────────────
    try:
        next_holiday = calendar_module.get_next_holiday()
        if next_holiday:
            sections.append(f":calendar: *Next Holiday*\n{next_holiday}\n")
    except Exception:
        pass  # not critical, skip if it fails

    # ── Severe Weather Alert (if any) ───────────────────────────────────
    try:
        severe = weather.check_severe_weather()
        if severe:
            sections.append(f":rotating_light: *Weather Alert*\n{severe}\n")
    except Exception:
        pass

    # ── Sign-off ────────────────────────────────────────────────────────
    signoff = _pick_signoff(now)
    sections.append(f"_{signoff}_")

    return "\n".join(sections)


def _pick_greeting(now):
    """Pick a greeting based on the day of the week."""
    day = now.weekday()  # 0=Monday

    if day == 0:
        return "Monday, let's go."
    elif day == 4:
        return "Happy Friday, team."
    elif day == 2:
        return "Hump day. We're halfway there."
    else:
        return "Good morning, team."


def _pick_signoff(now):
    """Pick a sign-off line."""
    day = now.weekday()

    if day == 0:
        return "New week, new wins. Kudos and good decisions."
    elif day == 4:
        return "Finish strong and enjoy the weekend. Kudos and good decisions."
    elif day == 2:
        return "Downhill from here. Kudos and good decisions."
    else:
        return "Kudos and good decisions."


def post_briefing(client):
    """
    Post the morning briefing to the configured channel.
    Called by the scheduler in bot.py.

    Args:
        client: Slack WebClient instance
    """
    try:
        message = build_morning_briefing()

        # Find the channel ID for the configured channel name
        channel_id = _get_channel_id(client, config.CHANNEL_BRIEFING)
        if not channel_id:
            print(f"[Briefing] Could not find channel: {config.CHANNEL_BRIEFING}")
            return

        client.chat_postMessage(
            channel=channel_id,
            text=message,
            unfurl_links=False,
        )
        print(f"[Briefing] Posted morning briefing to {config.CHANNEL_BRIEFING}")

    except Exception as e:
        print(f"[Briefing] Failed to post: {e}")


def _get_channel_id(client, channel_name):
    """
    Look up a Slack channel ID by name.
    Handles both #channel-name and channel-name formats.
    """
    clean_name = channel_name.lstrip("#")

    try:
        # Paginate through channels to find the right one
        cursor = None
        while True:
            kwargs = {"types": "public_channel,private_channel", "limit": 200}
            if cursor:
                kwargs["cursor"] = cursor

            result = client.conversations_list(**kwargs)

            for channel in result.get("channels", []):
                if channel["name"] == clean_name:
                    return channel["id"]

            cursor = result.get("response_metadata", {}).get("next_cursor")
            if not cursor:
                break

    except Exception as e:
        print(f"[Briefing] Error looking up channel '{channel_name}': {e}")

    return None
