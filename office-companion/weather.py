"""
Weather module for Office Dog.
Uses the free Open-Meteo API (no API key required).
Provides current conditions, forecasts, and severe weather alerts for Raleigh.
"""

import requests
import config


def get_current_weather():
    """Get current weather conditions for the office location."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": config.OFFICE_LAT,
        "longitude": config.OFFICE_LON,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m",
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "America/New_York",
    }

    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()["current"]

        weather_desc = _weather_code_to_text(data["weather_code"])
        temp = round(data["temperature_2m"])
        feels_like = round(data["apparent_temperature"])
        humidity = data["relative_humidity_2m"]
        wind = round(data["wind_speed_10m"])
        precip = data["precipitation"]

        summary = f"Right now in Raleigh: {weather_desc}, {temp}°F (feels like {feels_like}°F). "
        summary += f"Humidity: {humidity}%. Wind: {wind} mph."

        if precip > 0:
            summary += f" Current precipitation: {precip} inches."

        return summary

    except Exception as e:
        return f"Couldn't fetch weather right now. (Error: {e})"


def get_daily_forecast():
    """Get today's forecast summary."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": config.OFFICE_LAT,
        "longitude": config.OFFICE_LON,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max",
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "America/New_York",
        "forecast_days": 1,
    }

    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        day = resp.json()["daily"]

        weather_desc = _weather_code_to_text(day["weather_code"][0])
        high = round(day["temperature_2m_max"][0])
        low = round(day["temperature_2m_min"][0])
        rain_chance = day["precipitation_probability_max"][0]
        wind_max = round(day["wind_speed_10m_max"][0])

        summary = f"Today's forecast for Raleigh: {weather_desc}. High {high}°F, low {low}°F. "
        summary += f"Rain chance: {rain_chance}%. Max wind: {wind_max} mph."

        # Wellness walk advisory
        walk_ok = True
        warnings = []
        if rain_chance > 60:
            warnings.append("high rain probability")
            walk_ok = False
        if wind_max > 25:
            warnings.append("strong winds")
            walk_ok = False
        if day["weather_code"][0] in [95, 96, 99]:  # thunderstorm codes
            warnings.append("thunderstorms")
            walk_ok = False

        if not walk_ok:
            summary += f"\n⚠️ Wellness walk advisory: {', '.join(warnings)}. Indoor route recommended."
        else:
            summary += "\n✅ Conditions look fine for a wellness walk."

        return summary

    except Exception as e:
        return f"Couldn't fetch the forecast right now. (Error: {e})"


def check_severe_weather():
    """Check for severe weather conditions that warrant an alert."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": config.OFFICE_LAT,
        "longitude": config.OFFICE_LON,
        "hourly": "weather_code,temperature_2m,wind_speed_10m,precipitation",
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "America/New_York",
        "forecast_hours": 6,
    }

    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        hourly = resp.json()["hourly"]

        alerts = []
        for i in range(len(hourly["time"])):
            code = hourly["weather_code"][i]
            wind = hourly["wind_speed_10m"][i]
            temp = hourly["temperature_2m"][i]

            if code in [95, 96, 99]:
                alerts.append(f"Thunderstorm expected around {hourly['time'][i][-5:]}")
            if wind > 40:
                alerts.append(f"High winds ({round(wind)} mph) expected around {hourly['time'][i][-5:]}")
            if temp <= 32:
                alerts.append(f"Freezing temps ({round(temp)}°F) around {hourly['time'][i][-5:]}")

        if alerts:
            return "⛈️ Weather heads up:\n" + "\n".join(f"• {a}" for a in alerts)
        return None  # No severe weather

    except Exception:
        return None


def _weather_code_to_text(code):
    """Convert WMO weather code to readable text."""
    codes = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Foggy",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Slight snow",
        73: "Moderate snow",
        75: "Heavy snow",
        77: "Snow grains",
        80: "Slight rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        85: "Slight snow showers",
        86: "Heavy snow showers",
        95: "Thunderstorm",
        96: "Thunderstorm with slight hail",
        99: "Thunderstorm with heavy hail",
    }
    return codes.get(code, f"Weather code {code}")
