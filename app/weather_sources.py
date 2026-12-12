import asyncio
import logging
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

import aiohttp

API = "https://api.met.no/weatherapi/locationforecast/2.0/compact"
# MET Norway requires a descriptive User-Agent with real project/contact information.
USER_AGENT = "TheWeatherUz/1.0 (https://github.com/sardoregamberdiyev411-droid/Weather-)"
CACHE_TTL = 3 * 60 * 60
LOCAL_TZ = ZoneInfo("Asia/Tashkent")
_CACHE = {}
_LOCKS = {}
log = logging.getLogger("theweatheruz.weather_sources")


def _parse_time(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _weather_code(symbol):
    value = str(symbol or "").casefold()
    if "thunder" in value:
        return 95
    if "sleet" in value:
        return 73
    if "snow" in value:
        return 71
    if "rain" in value:
        return 61
    if "drizzle" in value:
        return 51
    if "fog" in value:
        return 45
    if "cloudy" in value and "partly" not in value:
        return 3
    if "partlycloudy" in value:
        return 2
    if "fair" in value:
        return 1
    if "clearsky" in value:
        return 0
    return None


def normalize_met_data(payload):
    """Convert MET Norway's forecast into TheWeatherUz's internal data shape."""
    properties = payload.get("properties") or {}
    series = properties.get("timeseries") or []
    if not series:
        raise ValueError("Zaxira ob-havo xizmatida vaqt qatori bo‘sh")

    points = []
    for item in series:
        stamp = _parse_time(item.get("time"))
        if stamp is None:
            continue
        local_stamp = stamp.astimezone(LOCAL_TZ)
        data = item.get("data") or {}
        instant = (data.get("instant") or {}).get("details") or {}
        next_period = (
            data.get("next_1_hours")
            or data.get("next_6_hours")
            or data.get("next_12_hours")
            or {}
        )
        details = next_period.get("details") or {}
        symbol = (
            (next_period.get("summary") or {}).get("symbol_code")
            or (data.get("next_6_hours") or {}).get("summary", {}).get("symbol_code")
            or (data.get("next_12_hours") or {}).get("summary", {}).get("symbol_code")
        )
        temperature = instant.get("air_temperature")
        wind_ms = instant.get("wind_speed")
        points.append({
            "time": local_stamp,
            "temperature": temperature,
            "humidity": instant.get("relative_humidity"),
            "wind": round(float(wind_ms) * 3.6, 1) if wind_ms is not None else None,
            "wind_direction": instant.get("wind_from_direction"),
            "wind_gust": (
                round(float(instant.get("wind_speed_of_gust")) * 3.6, 1)
                if instant.get("wind_speed_of_gust") is not None else None
            ),
            "precipitation": details.get("precipitation_amount"),
            "precipitation_probability": details.get("probability_of_precipitation"),
            "weather_code": _weather_code(symbol),
            "pressure": instant.get("air_pressure_at_sea_level"),
        })

    if not points:
        raise ValueError("Zaxira ob-havo xizmatidan yaroqli vaqtlar olinmadi")

    now = datetime.now(timezone.utc)
    past_or_now = [point for point in points if point["time"].astimezone(timezone.utc) <= now]
    current_point = past_or_now[-1] if past_or_now else points[0]

    window_end = current_point["time"] + timedelta(hours=24)
    next_day_points = [
        point for point in points
        if current_point["time"] <= point["time"] <= window_end
    ]
    hourly = {
        "time": [point["time"].strftime("%Y-%m-%dT%H:%M") for point in next_day_points],
        "temperature_2m": [point["temperature"] for point in next_day_points],
        "precipitation_probability": [point["precipitation_probability"] for point in next_day_points],
        "precipitation": [point["precipitation"] for point in next_day_points],
        "weather_code": [point["weather_code"] for point in next_day_points],
        "wind_speed_10m": [point["wind"] for point in next_day_points],
        "wind_direction_10m": [point["wind_direction"] for point in next_day_points],
        "wind_gusts_10m": [point["wind_gust"] for point in next_day_points],
        "pressure_msl": [point["pressure"] for point in next_day_points],
        "apparent_temperature": [None for point in next_day_points],
    }

    grouped = defaultdict(list)
    for point in points:
        grouped[point["time"].date().isoformat()].append(point)

    daily = {
        "time": [],
        "weather_code": [],
        "temperature_2m_min": [],
        "temperature_2m_max": [],
        "precipitation_probability_max": [],
        "precipitation_sum": [],
        "wind_speed_10m_max": [],
        "wind_direction_10m_dominant": [],
        "sunrise": [],
        "sunset": [],
    }
    for day, day_points in sorted(grouped.items()):
        temperatures = [
            point["temperature"] for point in day_points
            if point["temperature"] is not None
        ]
        probabilities = [
            point["precipitation_probability"] for point in day_points
            if point["precipitation_probability"] is not None
        ]
        amounts = [
            point["precipitation"] for point in day_points
            if point["precipitation"] is not None
        ]
        wind_speeds = [
            point["wind"] for point in day_points if point["wind"] is not None
        ]
        midday = min(
            day_points,
            key=lambda point: abs(point["time"].hour - 12),
        )
        daily["time"].append(day)
        daily["weather_code"].append(midday["weather_code"])
        daily["temperature_2m_min"].append(min(temperatures) if temperatures else None)
        daily["temperature_2m_max"].append(max(temperatures) if temperatures else None)
        daily["precipitation_probability_max"].append(
            max(probabilities) if probabilities else None
        )
        daily["precipitation_sum"].append(
            round(sum(amounts), 1) if amounts else None
        )
        daily["wind_speed_10m_max"].append(max(wind_speeds) if wind_speeds else None)
        daily["wind_direction_10m_dominant"].append(midday["wind_direction"])
        daily["sunrise"].append("—")
        daily["sunset"].append("—")

    current = {
        "time": current_point["time"].strftime("%Y-%m-%dT%H:%M"),
        "temperature_2m": current_point["temperature"],
        "relative_humidity_2m": current_point["humidity"],
        "wind_speed_10m": current_point["wind"],
        "wind_direction_10m": current_point["wind_direction"],
        "wind_gusts_10m": current_point["wind_gust"],
        "apparent_temperature": None,
        "precipitation": current_point["precipitation"],
        "weather_code": current_point["weather_code"],
        "pressure_msl": current_point["pressure"],
    }
    return {"current": current, "hourly": hourly, "daily": daily, "_provider": "MET Norway"}


async def get_met_weather(lat, lon):
    """Fetch a globally available backup forecast, respecting its 3-hour cache guidance."""
    key = (round(float(lat), 3), round(float(lon), 3))
    cached = _CACHE.get(key)
    now = time.monotonic()
    if cached and now - cached["saved_at"] < cached["ttl"]:
        return cached["data"]

    lock = _LOCKS.setdefault(key, asyncio.Lock())
    async with lock:
        cached = _CACHE.get(key)
        now = time.monotonic()
        if cached and now - cached["saved_at"] < cached["ttl"]:
            return cached["data"]

        timeout = aiohttp.ClientTimeout(total=25, connect=10)
        headers = {"User-Agent": USER_AGENT, "Accept": "application/geo+json"}
        params = {"lat": round(float(lat), 3), "lon": round(float(lon), 3)}
        cache_ttl = CACHE_TTL
        async with _SEMAPHORE:
            async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
                async with session.get(API, params=params) as response:
                    response.raise_for_status()
                    expires = response.headers.get("Expires")
                    if expires:
                        try:
                            expires_at = parsedate_to_datetime(expires)
                            remaining = (expires_at - datetime.now(timezone.utc)).total_seconds()
                            cache_ttl = max(CACHE_TTL, remaining)
                        except (TypeError, ValueError, OverflowError):
                            log.warning("Could not parse MET Norway Expires header")
                    payload = await response.json()

        data = normalize_met_data(payload)
        _CACHE[key] = {"saved_at": time.monotonic(), "ttl": cache_ttl, "data": data}
        return data
