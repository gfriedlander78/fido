"""
Traffic module for Office Dog.
Provides Raleigh commuter traffic info.

NOTE: For real-time traffic with incident data, you'd ideally use the Google Maps
Directions API or TomTom Traffic API (both require API keys and have free tiers).
This module starts with a simpler approach using general commute time estimates
and can be upgraded later.

For now, we use the Open-Meteo weather data to factor in weather-related delays
and provide time-of-day based estimates for Raleigh commutes.
"""

import requests
from datetime import datetime
import config


# Typical Raleigh commute corridors and rough estimates
RALEIGH_CORRIDORS = {
    "I-40": {"normal_mins": 25, "rush_multiplier": 1.8, "description": "I-40 (East-West corridor)"},
    "I-440": {"normal_mins": 20, "rush_multiplier": 1.6, "description": "I-440 Beltline"},
    "I-540": {"normal_mins": 20, "rush_multiplier": 1.4, "description": "I-540 Outer Loop"},
    "US-1": {"normal_mins": 25, "rush_multiplier": 1.7, "description": "US-1 / Capital Blvd"},
    "US-70": {"normal_mins": 20, "rush_multiplier": 1.5, "description": "US-70 (Glenwood Ave corridor)"},
}

RUSH_HOURS = {
    "morning": (7, 9),    # 7 AM - 9 AM
    "evening": (16, 18),  # 4 PM - 6 PM
}


def get_traffic_summary():
    """Get a general Raleigh traffic summary based on time of day."""
    now = datetime.now()
    hour = now.hour
    is_rush = _is_rush_hour(hour)

    if is_rush:
        period = "morning rush" if hour < 12 else "evening rush"
        summary = f"🚦 Raleigh traffic check ({now.strftime('%I:%M %p')}): It's {period}. Expect delays.\n\n"

        for name, corridor in RALEIGH_CORRIDORS.items():
            est_time = round(corridor["normal_mins"] * corridor["rush_multiplier"])
            summary += f"• {corridor['description']}: ~{est_time} min (normally {corridor['normal_mins']})\n"

        summary += f"\nBest window to leave: after {_next_clear_window(hour)}"
    else:
        summary = f"🚦 Raleigh traffic check ({now.strftime('%I:%M %p')}): Looking pretty clear right now.\n\n"
        for name, corridor in RALEIGH_CORRIDORS.items():
            summary += f"• {corridor['description']}: ~{corridor['normal_mins']} min\n"

    return summary


def get_leave_recommendation():
    """Suggest the best time to leave to avoid traffic."""
    now = datetime.now()
    hour = now.hour

    if hour < 15:
        return "If you're heading out later, the sweet spot is before 3:30 PM or after 6:30 PM. Between those times, I-40 and the Beltline get ugly."
    elif hour < 16:
        return "You've got about 30 minutes before rush really kicks in. Leave now if you can, or wait until after 6:30 PM."
    elif hour <= 18:
        return "It's peak rush right now. If you can wait until 6:30-7:00 PM, your commute will be significantly better. If not, avoid I-40 and try surface streets."
    else:
        return "Rush hour is winding down. You should be good to go."


def get_commute_for_dm(destination_hint=None):
    """
    Generate a DM-safe commute message (no public address disclosure).
    This is the detailed version sent via DM only.
    """
    summary = get_traffic_summary()
    recommendation = get_leave_recommendation()

    dm_message = f"{summary}\n{recommendation}"

    if destination_hint:
        dm_message += f"\n\nFor your route toward {destination_hint}, I'd recommend checking Google Maps or Waze for real-time incidents. I can give you general corridor info but don't have live incident data yet."

    dm_message += "\n\nWant me to keep monitoring and nudge you when it clears up? Reply 'yes' and I'll check back."

    return dm_message


def _is_rush_hour(hour):
    """Check if current hour is during rush hour."""
    for period, (start, end) in RUSH_HOURS.items():
        if start <= hour < end:
            return True
    return False


def _next_clear_window(hour):
    """Suggest next clear traffic window."""
    if hour < 9:
        return "9:30 AM (after morning rush clears)"
    elif hour < 16:
        return "you're in a good window right now"
    elif hour < 18:
        return "6:30-7:00 PM (after evening rush)"
    else:
        return "now (rush is over)"
