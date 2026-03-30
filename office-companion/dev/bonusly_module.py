"""
Team Data & Bonusly Integration for Fido.

Birthdays and work anniversaries come from team_data.csv (sourced from
the AAE Birthdays and Workaversaries spreadsheet). This is simpler and
more reliable than pulling from an API.

Bonusly API is still used for auto-congratulating recognition posts
in the #bonusly Slack channel.
"""

import csv
import os
import requests
from datetime import datetime, date

import config
import personality


# Path to the team data CSV (same directory as this script)
TEAM_DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "team_data.csv")
BONUSLY_BASE_URL = "https://bonus.ly/api/v1"


def _load_team_data():
    """
    Load team data from CSV file.
    Returns a list of dicts with: full_name, first_name, birthday, hire_date, dietary_needs
    """
    if not os.path.exists(TEAM_DATA_FILE):
        print(f"[Team] team_data.csv not found at {TEAM_DATA_FILE}")
        return []

    try:
        with open(TEAM_DATA_FILE, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            return list(reader)
    except Exception as e:
        print(f"[Team] Error reading team_data.csv: {e}")
        return []


def get_todays_birthdays():
    """
    Check which team members have a birthday today.
    Returns a list of first names.
    """
    team = _load_team_data()
    today = date.today()
    today_str = today.strftime("%m/%d")

    names = []
    for person in team:
        if person.get("birthday") == today_str:
            names.append(person.get("first_name", person.get("full_name", "Someone")))

    return names


def get_todays_anniversaries():
    """
    Check which team members have a work anniversary today.
    Returns a list of tuples: (first_name, years)
    """
    team = _load_team_data()
    today = date.today()

    anniversaries = []
    for person in team:
        hire_str = person.get("hire_date", "")
        if not hire_str:
            continue

        try:
            hire_date = datetime.strptime(hire_str, "%Y-%m-%d").date()
            if (hire_date.month == today.month
                    and hire_date.day == today.day
                    and hire_date.year != today.year):
                years = today.year - hire_date.year
                name = person.get("first_name", person.get("full_name", "Someone"))
                anniversaries.append((name, years))
        except ValueError:
            continue

    return anniversaries


def get_dietary_needs(name):
    """
    Look up dietary needs for a team member by first or full name.
    Returns the dietary string or None.
    """
    team = _load_team_data()
    name_lower = name.lower()

    for person in team:
        if (person.get("first_name", "").lower() == name_lower
                or person.get("full_name", "").lower() == name_lower):
            needs = person.get("dietary_needs", "").strip()
            return needs if needs else None

    return None


def format_birthdays_for_briefing():
    """
    Format today's birthdays for the morning briefing.
    Returns a string, or None if no birthdays today.
    """
    names = get_todays_birthdays()
    if not names:
        return None

    if len(names) == 1:
        return f":birthday: *Birthday!* Happy birthday, {names[0]}!"
    elif len(names) == 2:
        return f":birthday: *Birthdays!* Happy birthday to {names[0]} and {names[1]}!"
    else:
        all_but_last = ", ".join(names[:-1])
        return f":birthday: *Birthdays!* Happy birthday to {all_but_last}, and {names[-1]}!"


def format_anniversaries_for_briefing():
    """
    Format today's work anniversaries for the morning briefing.
    Returns a string, or None if no anniversaries today.
    """
    annivs = get_todays_anniversaries()
    if not annivs:
        return None

    lines = []
    for name, years in annivs:
        year_word = "year" if years == 1 else "years"
        lines.append(f"{name} ({years} {year_word})")

    if len(lines) == 1:
        return f":tada: *Work Anniversary!* Congrats to {lines[0]} at AAE!"
    else:
        joined = ", ".join(lines[:-1]) + f", and {lines[-1]}"
        return f":tada: *Work Anniversaries!* Congrats to {joined} at AAE!"


# ─── Bonusly API (for auto-congrats only) ────────────────────────────────────

def _bonusly_api_get(endpoint, params=None):
    """Make a GET request to the Bonusly API."""
    if not config.BONUSLY_API_TOKEN:
        return None

    all_params = {"access_token": config.BONUSLY_API_TOKEN}
    if params:
        all_params.update(params)

    try:
        response = requests.get(
            f"{BONUSLY_BASE_URL}/{endpoint}",
            params=all_params,
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        return data.get("result", data)
    except requests.exceptions.RequestException as e:
        print(f"[Bonusly] API error on {endpoint}: {e}")
        return None


def generate_bonus_congrats(bonus_text):
    """
    Generate a Fido-style congratulations message based on a Bonusly
    recognition post. Used when Fido detects a Bonusly message in the channel.

    Args:
        bonus_text: The text from the Bonusly bot's Slack message

    Returns:
        A short congrats message in Fido's voice
    """
    prompt = (
        f"Someone just got recognized on Bonusly. Here's what was posted:\n\n"
        f"\"{bonus_text}\"\n\n"
        "Write a very short (1 sentence) congratulations as a robot dog. "
        "Be warm and specific to what they did. Don't repeat the whole message, "
        "just add your own spin. Keep it fun."
    )
    return personality.get_response(prompt, user_name="system")
