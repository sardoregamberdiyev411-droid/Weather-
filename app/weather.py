import aiohttp
import logging
import math
import unicodedata

from .weather_sources import get_met_weather

log = logging.getLogger("theweatheruz.weather")

GEO = "https://geocoding-api.open-meteo.com/v1/search"
API = "https://api.open-meteo.com/v1/forecast"

CODES = {
    0: "Ochiq osmon",
    1: "Asosan ochiq",
    2: "Qisman bulutli",
    3: "Bulutli",
    45: "Tuman",
    48: "Qirovli tuman",
    51: "Yengil shivalama",
    53: "Shivalama",
    55: "Kuchli shivalama",
    61: "Yengil yomg‘ir",
    63: "Yomg‘ir",
    65: "Kuchli yomg‘ir",
    71: "Yengil qor",
    73: "Qor",
    75: "Kuchli qor",
    80: "Yengil jala",
    81: "Jala",
    82: "Kuchli jala",
    95: "Momaqaldiroq",
    96: "Do‘lli momaqaldiroq",
    99: "Kuchli do‘lli momaqaldiroq",
}


def _normalize_name(value):
    value = unicodedata.normalize("NFKD", value or "")
    return "".join(ch for ch in value.casefold() if ch.isalnum())


async def search_cities(name):
    query = name.strip()
    normalized_query = _normalize_name(query)
    if not normalized_query:
        return []

    timeout = aiohttp.ClientTimeout(total=15)
    params = {
        "name": query,
        "count": 20,
        "language": "uz",
        "format": "json",
        "countryCode": "UZ",
    }

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(GEO, params=params) as response:
            response.raise_for_status()
            results = (await response.json()).get("results", [])

    # Faqat O'zbekiston natijalarini qoldiramiz.
    uz_results = [
        item for item in results
        if (item.get("country_code") or "").upper() == "UZ"
    ]

    # Aniq shahar nomi topilsa, boshqa nomdosh joylarni ko'rsatmaymiz.
    exact = [
        item for item in uz_results
        if _normalize_name(item.get("name", "")) == normalized_query
    ]
    if exact:
        candidates = exact
    else:
        # Aniq moslik bo'lmasa, faqat so'rov bilan boshlanadigan
        # shahar/tuman nomlarini qoldiramiz.
        candidates = [
            item for item in uz_results
            if _normalize_name(item.get("name", "")).startswith(normalized_query)
        ]

    unique = []
    seen = set()
    for item in candidates:
        name_key = _normalize_name(item.get("name", ""))
        admin_key = _normalize_name(item.get("admin1", ""))
        key = (name_key, admin_key)
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)

    return unique[:8]


def match_city_districts(matches, district_name, region_name, city_name):
    """Require an exact district match under its expected parent city and region."""
    district = district_name.replace(" tumani", "").strip()
    region = (
        region_name.replace(" viloyati", "")
        .replace(" Respublikasi", "")
        .strip()
    )
    city = city_name.replace(" shahri", "").strip()
    district_key = _normalize_name(district)
    region_key = _normalize_name(region)
    city_key = _normalize_name(city)
    exact = []

    for item in matches:
        item_name = _normalize_name(
            str(item.get("name", "")).replace(" tumani", "").replace(" shahri", "")
        )
        admin1 = _normalize_name(item.get("admin1", ""))
        admin2 = _normalize_name(
            str(item.get("admin2", "")).replace(" tumani", "").replace(" shahri", "")
        )
        if not any(region_key in value for value in (admin1, admin2)):
            continue

        parent_city_matches = city_key == admin2 or city_key in admin2
        district_matches = (
            item_name == district_key
            or district_key == admin2
            or district_key in admin2
        )
        if parent_city_matches and item_name == district_key:
            exact.append(item)
        elif item_name == city_key and district_matches:
            exact.append(item)

    return exact


import asyncio
import time

# Bir xil joy uchun takroriy so‘rovlarni kamaytiruvchi xotira keshi.
_WEATHER_CACHE = {}
_WEATHER_LOCKS = {}
_WEATHER_CACHE_TTL = 600
_WEATHER_SEMAPHORE = asyncio.Semaphore(2)


def _validate_weather_data(data):
    """Reject incomplete provider responses before they reach formatters/users."""
    if not isinstance(data, dict):
        raise ValueError("Ob-havo javobi obyekt ko‘rinishida emas")

    current = data.get("current")
    if not isinstance(current, dict):
        raise ValueError("Joriy ob-havo bo‘limi mavjud emas")

    current_time = current.get("time")
    if not isinstance(current_time, str) or not current_time.strip():
        raise ValueError("Joriy ob-havo vaqt belgisi mavjud emas")
    try:
        from datetime import datetime
        datetime.fromisoformat(current_time.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Joriy ob-havo vaqt belgisi noto‘g‘ri") from exc

    temperature = current.get("temperature_2m")
    if (
        isinstance(temperature, bool)
        or not isinstance(temperature, (int, float))
        or not math.isfinite(float(temperature))
    ):
        raise ValueError("Joriy harorat qiymati yaroqsiz")

    required_arrays = {
        "hourly": (
            "time", "temperature_2m", "precipitation_probability",
            "wind_speed_10m", "weather_code",
        ),
        "daily": (
            "time", "weather_code", "temperature_2m_min",
            "temperature_2m_max", "precipitation_probability_max",
            "precipitation_sum", "sunrise", "sunset",
        ),
    }
    for section_name, keys in required_arrays.items():
        section = data.get(section_name)
        if not isinstance(section, dict):
            raise ValueError(f"{section_name} prognoz bo‘limi mavjud emas")
        arrays = [section.get(key) for key in keys]
        if any(not isinstance(values, list) for values in arrays):
            raise ValueError(f"{section_name} prognoz qatorlari to‘liq emas")
        lengths = {len(values) for values in arrays}
        if len(lengths) != 1 or not lengths or next(iter(lengths)) == 0:
            raise ValueError(f"{section_name} prognoz qatorlari uzunligi mos emas")

    return data


async def get_weather(lat, lon):
    cache_key = (round(float(lat), 3), round(float(lon), 3))
    now = time.monotonic()
    cached = _WEATHER_CACHE.get(cache_key)
    if cached and now - cached["saved_at"] < _WEATHER_CACHE_TTL:
        return cached["data"]

    lock = _WEATHER_LOCKS.setdefault(cache_key, asyncio.Lock())
    async with lock:
        now = time.monotonic()
        cached = _WEATHER_CACHE.get(cache_key)
        if cached and now - cached["saved_at"] < _WEATHER_CACHE_TTL:
            return cached["data"]

        params = {
            "latitude": lat,
            "longitude": lon,
            "models": "best_match",
            "current": (
                "temperature_2m,relative_humidity_2m,apparent_temperature,"
                "precipitation,weather_code,wind_speed_10m,"
                "wind_direction_10m,wind_gusts_10m,pressure_msl"
            ),
            "hourly": (
                "temperature_2m,precipitation_probability,precipitation,"
                "weather_code,wind_speed_10m"
            ),
            "daily": (
                "weather_code,temperature_2m_max,temperature_2m_min,"
                "precipitation_probability_max,precipitation_sum,sunrise,sunset"
            ),
            "forecast_days": 14,
            "timezone": "auto",
        }

        try:
            timeout = aiohttp.ClientTimeout(total=25, connect=10)
            async with _WEATHER_SEMAPHORE:
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    for attempt in range(4):
                        try:
                            async with session.get(API, params=params) as response:
                                if response.status == 429 or response.status >= 500:
                                    if attempt == 3:
                                        response.raise_for_status()
                                    retry_after = response.headers.get("Retry-After")
                                    try:
                                        delay = float(retry_after) if retry_after else 2 ** attempt
                                    except ValueError:
                                        delay = 2 ** attempt
                                    await asyncio.sleep(min(max(delay, 1), 30))
                                    continue
                                response.raise_for_status()
                                data = await response.json()
                                _validate_weather_data(data)
                                data["_provider"] = "Open-Meteo"
                                _WEATHER_CACHE[cache_key] = {
                                    "saved_at": time.monotonic(),
                                    "data": data,
                                }
                                return data
                        except (aiohttp.ClientError, asyncio.TimeoutError):
                            if attempt == 3:
                                raise
                            await asyncio.sleep(min(2 ** attempt, 8))
    
            raise RuntimeError("Ob-havo xizmatidan javob olinmadi")
        except asyncio.CancelledError:
            raise
        except Exception as primary_error:
            log.warning("Primary forecast provider unavailable; trying backup provider: %s", primary_error)
            try:
                data = await get_met_weather(lat, lon)
                _validate_weather_data(data)
            except Exception:
                log.exception("Backup forecast provider also failed")
                raise primary_error
            _WEATHER_CACHE[cache_key] = {
                "saved_at": time.monotonic(),
                "data": data,
            }
            return data


def _attribution(data):
    provider = data.get("_provider", "Open-Meteo")
    if provider == "MET Norway":
        return (
            '<a href="https://api.met.no/">MET Norway ma’lumotlari asosida</a> • '
            '<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> • moslashtirilgan'
        )
    return (
        '<a href="https://open-meteo.com/">Open-Meteo ob-havo ma’lumoti</a> • '
        '<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> • moslashtirilgan'
    )


def format_weather(city, data):
    current = data.get("current", {})
    daily = data.get("daily", {})
    code = current.get("weather_code")
    feels_like = current.get("apparent_temperature")
    feels_text = f" (his qilinishi {feels_like}°C)" if feels_like is not None else ""

    def show(value):
        return "—" if value is None else value

    def value(key):
        values = daily.get(key) or ["—"]
        return show(values[0])

    return (
        f"🌤 <b>{city}</b>\n\n"
        f"<b>{CODES.get(code, 'Ob-havo holati aniqlanmadi')}</b>\n"
        f"🌡 Harorat: <b>{show(current.get('temperature_2m'))}°C</b> "
        f"{feels_text}\n"
        f"💧 Namlik: {show(current.get('relative_humidity_2m'))}%\n"
        f"💨 Shamol: {show(current.get('wind_speed_10m'))} km/soat\n"
        f"🌧 Yog‘ingarchilik: {show(current.get('precipitation'))} mm\n"
        f"📈 Bugun: {value('temperature_2m_min')}°C / "
        f"{value('temperature_2m_max')}°C\n"
        f"☔ Yog‘ingarchilik ehtimoli: "
        f"{value('precipitation_probability_max')}%\n\n"
        f"<i>Model hisob-kitobi, stansiyaning bevosita o‘lchovi emas. "
        f"Ma’lumot vaqti: {show(current.get('time'))} (mahalliy vaqt).</i>\n"
        f"<i>{_attribution(data)}</i>"
    )



def format_forecast(city, data, days=7):
    current = data.get("current", {})
    hourly = data.get("hourly", {})
    daily = data.get("daily", {})
    daily_times = daily.get("time") or []
    available_days = min(days, len(daily_times)) if daily_times else 0
    shown_days = available_days if available_days and available_days < days else days
    lines = [f"📅 <b>{city} — {shown_days} kunlik prognoz</b>"]

    def show(value):
        return "—" if value is None else value

    times = hourly.get("time") or []
    now = str(current.get("time") or "")
    start = next((i for i, stamp in enumerate(times) if stamp >= now), 0)
    end = min(start + 24, len(times))
    if end > start:
        lines.append("\n<b>⏱ Keyingi 24 soat</b>")
        for i in range(start, end):
            stamp = str(times[i])
            hour = stamp[-5:] if len(stamp) >= 5 else stamp
            temp = (hourly.get("temperature_2m") or [])[i]
            rain = (hourly.get("precipitation_probability") or [])[i]
            wind = (hourly.get("wind_speed_10m") or [])[i]
            code = (hourly.get("weather_code") or [])[i]
            description = CODES.get(code, "—")
            lines.append(
                f"{hour} • {show(temp)}°C • {description} • "
                f"yog‘in {show(rain)}% • shamol {show(wind)} km/soat"
            )

    if daily_times:
        lines.append("\n<b>🗓 Kunlik prognoz</b>")
        count = min(days, len(daily_times))
        for i in range(count):
            date = daily_times[i]
            code = (daily.get("weather_code") or [])[i]
            low = (daily.get("temperature_2m_min") or [])[i]
            high = (daily.get("temperature_2m_max") or [])[i]
            rain = (daily.get("precipitation_probability_max") or [])[i]
            amount = (daily.get("precipitation_sum") or [])[i]
            sunrise = (daily.get("sunrise") or ["—"] * count)[i]
            sunset = (daily.get("sunset") or ["—"] * count)[i]
            sunrise = str(sunrise)[-5:] if sunrise else "—"
            sunset = str(sunset)[-5:] if sunset else "—"
            lines.append(
                f"{date}: {CODES.get(code, '—')}, {show(low)}…{show(high)}°C, "
                f"yog‘in {show(rain)}% ({show(amount)} mm), quyosh {sunrise}/{sunset}"
            )

    if len(daily_times) < days:
        lines.append(f"\n<i>Hozircha {len(daily_times)} kun uchun prognoz mavjud.</i>")

    if days > 7:
        lines.append(
            "\n<i>Eslatma: 8–14 kunlik prognozning noaniqligi "
            "odatda yuqoriroq bo‘ladi.</i>"
        )
    lines.append("\n<i>Prognoz model hisob-kitobidir; stansiyaning bevosita o‘lchovi "
                 "yoki rasmiy ogohlantirish emas.</i>")
    lines.append(f"<i>{_attribution(data)}</i>")
    return "\n".join(lines)
