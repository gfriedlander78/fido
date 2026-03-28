"""
Company Calendar module for Office Dog.
Reads OOO and holiday data from GoCo calendar feeds (via ICS format).
No authentication needed -- these are public calendar feeds synced to Google Calendar.

Data sources:
  - Time off requests: GoCo ICS feed (who's out of office)
  - Company holidays: GoCo ICS feed (office closures)
"""

import requests
from datetime import datetime, timedelta


# GoCo ICS calendar feeds
GOCO_TIME_OFF_URL = "https://api.goco.io/calendars/time_off_requests/6hlFVqH4Rx9y7Q.ics"
GOCO_HOLIDAYS_URL = "https://api.goco.io/calendars/holidays/6hlFVqH4Rx9y7Q.ics"


def _fetch_and_parse_ics(url):
    """
    Fetch an ICS feed and parse events into a simple list of dicts.
    Each event has: summary, start_date, end_date, all_day, status
    """
    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        raw = resp.text
    except Exception as e:
        return None, f"Couldn't fetch the calendar. (Error: {e})"

    events = []
    current_event = None

    for line in raw.splitlines():
        # Handle line continuations (lines starting with space or tab)
        if line.startswith((" ", "\t")) and current_event is not None:
            if "_last_key" in current_event and current_event["_last_key"]:
                current_event[current_event["_last_key"]] += line.strip()
            continue

        line = line.strip()

        if line == "BEGIN:VEVENT":
            current_event = {
                "summary": "", "start": None, "end": None,
                "all_day": False, "status": "confirmed", "_last_key": None
            }
        elif line == "END:VEVENT" and current_event is not None:
            if current_event.get("start"):
                del current_event["_last_key"]
                events.append(current_event)
            current_event = None
        elif current_event is not None:
            if line.startswith("SUMMARY:"):
                current_event["summary"] = line[8:]
                current_event["_last_key"] = "summary"
            elif line.startswith("STATUS:"):
                current_event["status"] = line[7:].strip().lower()
                current_event["_last_key"] = None
            elif line.startswith("DTSTART;VALUE=DATE:"):
                date_str = line.split(":")[-1]
                try:
                    current_event["start"] = datetime.strptime(date_str, "%Y%m%d").date()
                    current_event["all_day"] = True
                except ValueError:
                    pass
                current_event["_last_key"] = None
            elif line.startswith("DTEND;VALUE=DATE:"):
                date_str = line.split(":")[-1]
                try:
                    # ICS all-day end dates are exclusive (day after the last day)
                    current_event["end"] = datetime.strptime(date_str, "%Y%m%d").date() - timedelta(days=1)
                except ValueError:
                    pass
                current_event["_last_key"] = None
            elif line.startswith("DTSTART"):
                date_str = line.split(":")[-1]
                try:
                    if "T" in date_str:
                        clean = date_str.replace("Z", "")
                        current_event["start"] = datetime.strptime(clean, "%Y%m%dT%H%M%S").date()
                    else:
                        current_event["start"] = datetime.strptime(date_str, "%Y%m%d").date()
                except ValueError:
                    pass
                current_event["_last_key"] = None
            elif line.startswith("DTEND"):
                date_str = line.split(":")[-1]
                try:
                    if "T" in date_str:
                        clean = date_str.replace("Z", "")
                        current_event["end"] = datetime.strptime(clean, "%Y%m%dT%H%M%S").date()
                    else:
                        current_event["end"] = datetime.strptime(date_str, "%Y%m%d").date()
                except ValueError:
                    pass
                current_event["_last_key"] = None

    return events, None


def _clean_ooo_name(summary):
    """
    Extract a clean name from GoCo OOO summaries.
    GoCo format: "Carissa Roets out of office" or "Katie Carson out of office for partial day"
    Also handles: "[PENDING APPROVAL] Marly Black out of office"
    """
    # Remove pending approval prefix
    name = summary.replace("[PENDING APPROVAL] ", "")
    # Remove "out of office" and variants
    for suffix in [" out of office for partial day", " out of office", " - OOO", " - PTO"]:
        if suffix in name.lower():
            idx = name.lower().index(suffix.lower())
            name = name[:idx]
            break
    return name.strip()


def get_whos_out_today():
    """Get a list of people who are out of office today."""
    events, error = _fetch_and_parse_ics(GOCO_TIME_OFF_URL)
    if error:
        return error

    today = datetime.now().date()
    out_today = []

    for event in events:
        start = event["start"]
        end = event.get("end") or start

        if start <= today <= end:
            summary = event["summary"]
            name = _clean_ooo_name(summary)
            is_pending = "[PENDING APPROVAL]" in summary
            is_partial = "partial day" in summary.lower()

            entry = name
            if is_partial:
                entry += " (partial day)"
            if is_pending:
                entry += " (pending)"

            out_today.append(entry)

    if not out_today:
        return "Nobody appears to be out today. Full team in the building."

    result = f"Out of office today ({today.strftime('%A, %B %-d')}):\n"
    for entry in out_today:
        result += f"- {entry}\n"
    return result


def get_whos_out_this_week():
    """Get OOO info for the current week."""
    events, error = _fetch_and_parse_ics(GOCO_TIME_OFF_URL)
    if error:
        return error

    today = datetime.now().date()
    monday = today - timedelta(days=today.weekday())
    friday = monday + timedelta(days=4)

    out_this_week = []

    for event in events:
        start = event["start"]
        end = event.get("end") or start

        # Event overlaps with this work week
        if start <= friday and end >= monday:
            name = _clean_ooo_name(event["summary"])
            is_pending = "[PENDING APPROVAL]" in event["summary"]

            # Format the date range
            if start == end:
                date_str = start.strftime("%A")
            else:
                date_str = f"{start.strftime('%a %-m/%-d')}-{end.strftime('%a %-m/%-d')}"

            entry = f"{name} ({date_str})"
            if is_pending:
                entry += " [pending]"
            out_this_week.append(entry)

    if not out_this_week:
        return f"Nobody is out this week ({monday.strftime('%b %-d')}-{friday.strftime('%b %-d')}). Full crew all week."

    result = f"Out this week ({monday.strftime('%b %-d')}-{friday.strftime('%b %-d')}):\n"
    for entry in out_this_week:
        result += f"- {entry}\n"
    return result


def get_upcoming_holidays():
    """Get the next few company holidays."""
    events, error = _fetch_and_parse_ics(GOCO_HOLIDAYS_URL)
    if error:
        return error

    today = datetime.now().date()
    holidays = []

    for event in events:
        start = event["start"]
        if start >= today:
            holidays.append({"summary": event["summary"], "date": start})

    holidays.sort(key=lambda x: x["date"])
    holidays = holidays[:5]

    if not holidays:
        return "No upcoming holidays found."

    result = "Upcoming holidays:\n"
    for h in holidays:
        days_away = (h["date"] - today).days
        if days_away == 0:
            when = "TODAY"
        elif days_away == 1:
            when = "tomorrow"
        else:
            when = f"in {days_away} days"
        result += f"- {h['summary']} - {h['date'].strftime('%A, %B %-d')} ({when})\n"

    return result


def get_next_holiday():
    """Get just the next holiday."""
    events, error = _fetch_and_parse_ics(GOCO_HOLIDAYS_URL)
    if error:
        return error

    today = datetime.now().date()
    next_holiday = None

    for event in events:
        start = event["start"]
        if start >= today:
            if next_holiday is None or start < next_holiday["date"]:
                next_holiday = {"summary": event["summary"], "date": start}

    if not next_holiday:
        return "No upcoming holidays found."

    days_away = (next_holiday["date"] - today).days
    if days_away == 0:
        return f"Today is {next_holiday['summary']}! Office is closed."
    elif days_away == 1:
        return f"Next holiday: {next_holiday['summary']} - TOMORROW ({next_holiday['date'].strftime('%A, %B %-d')})"
    else:
        return f"Next holiday: {next_holiday['summary']} - {next_holiday['date'].strftime('%A, %B %-d')} ({days_away} days away)"


def get_today_summary():
    """
    Morning summary: who's out + any holidays today.
    This powers the /dog today command.
    """
    today = datetime.now().date()
    parts = []

    # Check holidays
    holiday_events, _ = _fetch_and_parse_ics(GOCO_HOLIDAYS_URL)
    if holiday_events:
        for event in holiday_events:
            start = event["start"]
            end = event.get("end") or start
            if start <= today <= end:
                parts.append(f"Office closed: {event['summary']}")

    # Check OOO
    ooo_events, _ = _fetch_and_parse_ics(GOCO_TIME_OFF_URL)
    if ooo_events:
        out_names = []
        for event in ooo_events:
            start = event["start"]
            end = event.get("end") or start
            if start <= today <= end:
                name = _clean_ooo_name(event["summary"])
                is_partial = "partial day" in event["summary"].lower()
                if is_partial:
                    name += " (partial)"
                out_names.append(name)

        if out_names:
            parts.append("Out today: " + ", ".join(out_names))
        else:
            parts.append("Full team today")
    else:
        parts.append("Full team today")

    return "\n".join(parts)
