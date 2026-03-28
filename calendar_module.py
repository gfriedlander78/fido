"""
Company Calendar module for Office Dog.
Reads the shared AAE calendar (holidays, OOO, events) from a public Google Calendar ICS feed.
No authentication needed -- it's a public calendar link.
"""

import requests
from datetime import datetime, timedelta
import re

# Convert the Google Calendar embed URL to an ICS feed URL
# Original: https://calendar.google.com/calendar/embed?src=allamericanentertainment.com_na69n2n3vmoasdthe088j0jbj0%40group.calendar.google.com&ctz=America%2FNew_York
# ICS feed version:
CALENDAR_ICS_URL = "https://calendar.google.com/calendar/ical/allamericanentertainment.com_na69n2n3vmoasdthe088j0jbj0%40group.calendar.google.com/public/basic.ics"


def _fetch_and_parse_events():
    """
    Fetch the ICS feed and parse events into a simple list of dicts.
    Each event has: summary, start_date, end_date, description, all_day
    """
    try:
        resp = requests.get(CALENDAR_ICS_URL, timeout=15)
        resp.raise_for_status()
        raw = resp.text
    except Exception as e:
        return None, f"Couldn't fetch the company calendar. (Error: {e})"

    events = []
    current_event = None

    for line in raw.splitlines():
        # Handle line continuations (lines starting with space or tab)
        if line.startswith((" ", "\t")) and current_event is not None:
            # Append to the last key we set
            if "_last_key" in current_event and current_event["_last_key"]:
                current_event[current_event["_last_key"]] += line.strip()
            continue

        line = line.strip()

        if line == "BEGIN:VEVENT":
            current_event = {"summary": "", "start": None, "end": None, "description": "", "all_day": False, "_last_key": None}
        elif line == "END:VEVENT" and current_event is not None:
            if current_event.get("start"):
                del current_event["_last_key"]
                events.append(current_event)
            current_event = None
        elif current_event is not None:
            if line.startswith("SUMMARY:"):
                current_event["summary"] = line[8:]
                current_event["_last_key"] = "summary"
            elif line.startswith("DESCRIPTION:"):
                current_event["description"] = line[12:]
                current_event["_last_key"] = "description"
            elif line.startswith("DTSTART;VALUE=DATE:"):
                # All-day event: 20260101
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
                # Timed event: 20260101T090000Z or with TZID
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


def _is_ooo_event(summary):
    """Check if an event looks like an out-of-office entry."""
    summary_lower = summary.lower()
    ooo_keywords = ["ooo", "out of office", "pto", "vacation", "off", "wfh", "remote", "sick", "leave", "personal day"]
    return any(kw in summary_lower for kw in ooo_keywords)


def _is_holiday_event(summary):
    """Check if an event looks like a company holiday or closure."""
    summary_lower = summary.lower()
    holiday_keywords = ["holiday", "closed", "closure", "blackout", "christmas", "thanksgiving",
                        "new year", "memorial", "labor day", "independence", "juneteenth",
                        "mlk", "martin luther king", "good friday", "summer friday"]
    return any(kw in summary_lower for kw in holiday_keywords)


def get_whos_out_today():
    """Get a list of people who are out of office today."""
    events, error = _fetch_and_parse_events()
    if error:
        return error

    today = datetime.now().date()
    out_today = []

    for event in events:
        start = event["start"]
        end = event.get("end") or start

        if start <= today <= end:
            summary = event["summary"]
            # Try to extract a person's name from the event
            # Common formats: "John Smith - OOO", "OOO - Sarah", "PTO: Mike", "Jane vacation"
            if _is_ooo_event(summary):
                out_today.append(summary)
            elif not _is_holiday_event(summary):
                # Could still be a person's OOO with just their name
                out_today.append(summary)

    if not out_today:
        return "Nobody appears to be out today according to the shared calendar. Full team in the building."

    result = f"📋 Out of office today ({today.strftime('%A, %B %d')}):\n"
    for entry in out_today:
        result += f"• {entry}\n"
    return result


def get_whos_out_this_week():
    """Get OOO info for the current week."""
    events, error = _fetch_and_parse_events()
    if error:
        return error

    today = datetime.now().date()
    # Get Monday of this week
    monday = today - timedelta(days=today.weekday())
    friday = monday + timedelta(days=4)

    out_this_week = []

    for event in events:
        start = event["start"]
        end = event.get("end") or start

        # Event overlaps with this work week
        if start <= friday and end >= monday:
            summary = event["summary"]
            if _is_ooo_event(summary) or not _is_holiday_event(summary):
                # Format the date range
                if start == end:
                    date_str = start.strftime("%A")
                else:
                    date_str = f"{start.strftime('%A')}-{end.strftime('%A')}"
                out_this_week.append(f"{summary} ({date_str})")

    if not out_this_week:
        return f"Nobody is out this week ({monday.strftime('%b %d')}-{friday.strftime('%b %d')}). Full crew all week."

    result = f"📋 Out this week ({monday.strftime('%b %d')}-{friday.strftime('%b %d')}):\n"
    for entry in out_this_week:
        result += f"• {entry}\n"
    return result


def get_upcoming_holidays():
    """Get the next few company holidays."""
    events, error = _fetch_and_parse_events()
    if error:
        return error

    today = datetime.now().date()
    holidays = []

    for event in events:
        start = event["start"]
        summary = event["summary"]

        if start >= today and _is_holiday_event(summary):
            holidays.append({"summary": summary, "date": start})

    # Sort by date and take next 5
    holidays.sort(key=lambda x: x["date"])
    holidays = holidays[:5]

    if not holidays:
        return "No upcoming holidays found on the shared calendar."

    result = "🗓️ Upcoming holidays:\n"
    for h in holidays:
        days_away = (h["date"] - today).days
        if days_away == 0:
            when = "TODAY"
        elif days_away == 1:
            when = "tomorrow"
        else:
            when = f"in {days_away} days"
        result += f"• {h['summary']} - {h['date'].strftime('%A, %B %d')} ({when})\n"

    return result


def get_next_holiday():
    """Get just the next holiday."""
    events, error = _fetch_and_parse_events()
    if error:
        return error

    today = datetime.now().date()
    next_holiday = None

    for event in events:
        start = event["start"]
        summary = event["summary"]

        if start >= today and _is_holiday_event(summary):
            if next_holiday is None or start < next_holiday["date"]:
                next_holiday = {"summary": summary, "date": start}

    if not next_holiday:
        return "No upcoming holidays found on the shared calendar."

    days_away = (next_holiday["date"] - today).days
    if days_away == 0:
        return f"🎉 Today is {next_holiday['summary']}! Office is closed."
    elif days_away == 1:
        return f"🗓️ Next holiday: {next_holiday['summary']} - TOMORROW ({next_holiday['date'].strftime('%A, %B %d')})"
    else:
        return f"🗓️ Next holiday: {next_holiday['summary']} - {next_holiday['date'].strftime('%A, %B %d')} ({days_away} days away)"


def get_today_summary():
    """
    Morning summary: who's out + any holidays or events today.
    This powers the daily announcement.
    """
    events, error = _fetch_and_parse_events()
    if error:
        return error

    today = datetime.now().date()
    out_today = []
    holidays_today = []
    other_events = []

    for event in events:
        start = event["start"]
        end = event.get("end") or start

        if start <= today <= end:
            summary = event["summary"]
            if _is_holiday_event(summary):
                holidays_today.append(summary)
            elif _is_ooo_event(summary):
                out_today.append(summary)
            else:
                other_events.append(summary)

    parts = []

    if holidays_today:
        parts.append("🏖️ " + ", ".join(holidays_today))

    if out_today:
        parts.append("📋 Out today: " + ", ".join(out_today))
    else:
        parts.append("📋 Full team today")

    if other_events:
        parts.append("📌 Also on the calendar: " + ", ".join(other_events))

    return "\n".join(parts)
