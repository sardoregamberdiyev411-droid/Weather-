import aiohttp
import logging
import math
import unicodedata

from .weather_sources import get_met_weather
from .station_observations import get_nearest_station_observation
from .area_coordinates import AREA_COORDINATES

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


# Geocoder may return English spellings while the catalog uses Uzbek Latin.
_REGION_ALIASES = {
    "Qoraqalpog‘iston Respublikasi": ("qoraqalpogiston", "karakalpakstan"),
    "Andijon viloyati": ("andijon", "andijan"),
    "Buxoro viloyati": ("buxoro", "bukhara"),
    "Jizzax viloyati": ("jizzax", "jizzakh"),
    "Qashqadaryo viloyati": ("qashqadaryo", "kashkadarya"),
    "Navoiy viloyati": ("navoiy", "navoi"),
    "Namangan viloyati": ("namangan",),
    "Samarqand viloyati": ("samarqand", "samarkand"),
    "Surxondaryo viloyati": ("surxondaryo", "surkhandarya"),
    "Sirdaryo viloyati": ("sirdaryo", "syrdarya"),
    "Toshkent viloyati": ("toshkentregion", "tashkentregion"),
    "Farg‘ona viloyati": ("fargona", "fergana"),
    "Xorazm viloyati": ("xorazm", "khorezm"),
    "Toshkent shahri": ("toshkentshahri", "tashkentcity"),
}

_AREA_ALIASES = {
    "Ishtixon tumani": ("Ishtikhan", "Ishtikhan District"),
    "Andijon shahri": ("Andijan",),
    "Buxoro shahri": ("Bukhara",),
    "Jizzax shahri": ("Jizzakh",),
    "Qarshi shahri": ("Karshi",),
    "Navoiy shahri": ("Navoi",),
    "Samarqand shahri": ("Samarkand",),
    "Termiz shahri": ("Termez",),
    "Farg‘ona shahri": ("Fergana",),
    "Urganch shahri": ("Urgench",),
    "Nukus shahri": ("Nukus",),
    "Toshkent shahri": ("Tashkent",),
}


def _area_name_matches(candidate, catalog_name):
    candidate_key = _normalize_name(
        str(candidate or "").replace(" tumani", "").replace(" shahri", "")
    )
    catalog_key = _normalize_name(
        str(catalog_name or "").replace(" tumani", "").replace(" shahri", "")
    )
    aliases = _AREA_ALIASES.get(catalog_name, ())
    accepted = {catalog_key, *(_normalize_name(alias) for alias in aliases)}
    return candidate_key in accepted


def _strip_admin_suffix(value):
    key = _normalize_name(value)
    for suffix in ("viloyati", "region", "oblasti", "province", "respublikasi", "shahri", "city"):
        normalized_suffix = _normalize_name(suffix)
        if key.endswith(normalized_suffix):
            return key[:-len(normalized_suffix)]
    return key


def _region_name_matches(candidate, catalog_region):
    candidate_key = _strip_admin_suffix(candidate)
    aliases = _REGION_ALIASES.get(catalog_region, ())
    accepted = {
        _strip_admin_suffix(catalog_region),
        *(_strip_admin_suffix(alias) for alias in aliases),
    }
    return bool(candidate_key) and candidate_key in accepted


def _area_type_matches(candidate, catalog_area):
    """Keep same-named city and district entries separate."""
    candidate_text = str(candidate or "").casefold()
    catalog_text = str(catalog_area or "").casefold()
    candidate_is_city = candidate_text.endswith((" shahri", " city", " shahar"))
    catalog_is_city = catalog_text.endswith((" shahri", " city", " shahar"))
    candidate_is_district = candidate_text.endswith((" tumani", " district"))
    catalog_is_district = catalog_text.endswith((" tumani", " district"))
    if candidate_is_city and catalog_is_district:
        return False
    if candidate_is_district and catalog_is_city:
        return False
    return True


def _catalog_coordinate_matches(area_name):
    """Return checked boundary-centroid candidates for a district or city name."""
    result = []
    for (region_name, catalog_area), (latitude, longitude) in AREA_COORDINATES.items():
        if not _area_name_matches(catalog_area, area_name):
            continue
        result.append({
            "name": catalog_area,
            "admin1": region_name,
            "admin2": region_name,
            "country_code": "UZ",
            "latitude": latitude,
            "longitude": longitude,
            "coordinate_source": "OSM administrative boundary centroid",
        })
    return result


def match_region_areas(matches, area_name, region_name):
    """Return exact catalog-area matches inside the expected administrative region."""
    result = []
    for item in matches:
        if not (
            _region_name_matches(item.get("admin1", ""), region_name)
            or _region_name_matches(item.get("admin2", ""), region_name)
        ):
            continue
        if (
            _area_type_matches(item.get("name", ""), area_name)
            and _area_name_matches(item.get("name", ""), area_name)
        ):
            result.append(item)
    return result


async def search_cities(name):
    query = name.strip()
    normalized_query = _normalize_name(query)
    if not normalized_query:
        return []

    # Prefer checked boundary centroids for the 175 districts and 31 cities.
    # The two Namangan city-internal districts are intentionally not included.
    catalog_matches = _catalog_coordinate_matches(query)
    if catalog_matches:
        return catalog_matches

    # Try catalog aliases for both districts and cities. The query passed by
    # the caller has its administrative suffix removed, so match by normalized
    # base name rather than assuming every selected area is a district.
    aliases = []
    for catalog_name, catalog_aliases in _AREA_ALIASES.items():
        base_name = catalog_name.replace(" tumani", "").replace(" shahri", "")
        if _normalize_name(base_name) == normalized_query:
            aliases.extend(catalog_aliases)
    search_terms = list(dict.fromkeys([query, *aliases]))
    timeout = aiohttp.ClientTimeout(total=15)
    uz_results = []

    async with aiohttp.ClientSession(timeout=timeout) as session:
        for term in search_terms:
            params = {
                "name": term,
                "count": 20,
                "language": "en",
                "format": "json",
                "countryCode": "UZ",
            }
            async with session.get(GEO, params=params) as response:
                response.raise_for_status()
                results = (await response.json()).get("results", [])
            uz_results.extend(
                item for item in results
                if (item.get("country_code") or "").upper() == "UZ"
            )

    accepted_names = {
        normalized_query,
        *(_normalize_name(alias) for alias in aliases),
    }
    candidates = [
        item for item in uz_results
        if _normalize_name(item.get("name", "")) in accepted_names
        or any(
            _normalize_name(item.get("name", "")).startswith(key)
            for key in accepted_names
        )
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
    """Match an internal city district in either forward or reverse geocoder form."""
    city_key = _normalize_name(city_name.replace(" shahri", "").strip())
    district_key = _normalize_name(district_name.replace(" tumani", "").strip())
    exact = []

    for item in matches:
        admin1 = item.get("admin1", "")
        admin2_raw = item.get("admin2", "")
        if not (
            _region_name_matches(admin1, region_name)
            or _region_name_matches(admin2_raw, region_name)
        ):
            continue

        item_name = _normalize_name(
            str(item.get("name", "")).replace(" tumani", "").replace(" shahri", "")
        )
        admin2 = _normalize_name(
            str(admin2_raw).replace(" tumani", "").replace(" shahri", "")
        )
        item_is_district = _area_name_matches(item.get("name", ""), district_name)
        item_is_city = item_name == city_key
        admin2_is_city = admin2 == city_key
        admin2_is_district = admin2 == district_key

        # Forward geocoding: district is the result name, parent city is admin2.
        # Reverse-style geocoding: parent city is result name, district is admin2.
        if (item_is_district and admin2_is_city) or (item_is_city and admin2_is_district):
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
            "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m",
            "pressure_msl", "apparent_temperature", "weather_code",
        ),
        "daily": (
            "time", "weather_code", "temperature_2m_min",
            "temperature_2m_max", "precipitation_probability_max",
            "precipitation_sum", "wind_speed_10m_max",
            "wind_direction_10m_dominant", "sunrise", "sunset",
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



async def _attach_station_observation(data, lat, lon):
    """Prefer the nearest fresh station observation for current conditions."""
    try:
        observation = await asyncio.wait_for(
            get_nearest_station_observation(lat, lon),
            timeout=25,
        )
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        log.warning("Nearest station observation unavailable; keeping model current: %s", exc)
        return data

    if not observation:
        return data

    enriched = dict(data)
    current = dict(data.get("current") or {})
    field_map = {
        "temperature_2m": "temperature",
        "relative_humidity_2m": "humidity",
        "precipitation": "precipitation",
        "wind_speed_10m": "wind_speed",
        "wind_direction_10m": "wind_direction",
        "wind_gusts_10m": "wind_gust",
        "pressure_msl": "pressure",
        "weather_code": "weather_code",
    }
    for target, source in field_map.items():
        value = observation.get(source)
        if value is not None:
            current[target] = value

    if observation.get("temperature") is not None:
        current["apparent_temperature"] = None

    observed_at = observation.get("observed_at")
    if observed_at:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        try:
            stamp = datetime.fromisoformat(str(observed_at).replace("Z", "+00:00"))
            current["time"] = stamp.astimezone(ZoneInfo("Asia/Tashkent")).strftime("%Y-%m-%dT%H:%M")
        except (TypeError, ValueError):
            pass

    enriched["current"] = current
    enriched["_observation"] = {
        "provider": "Meteostat",
        "station_id": observation.get("station_id"),
        "station_name": observation.get("station_name"),
        "distance_km": observation.get("distance_km"),
        "observed_at": observation.get("observed_at"),
        "source": observation.get("source"),
    }
    return enriched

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
                "temperature_2m,apparent_temperature,precipitation_probability,precipitation,"
                "weather_code,wind_speed_10m,wind_direction_10m,wind_gusts_10m,pressure_msl"
            ),
            "daily": (
                "weather_code,temperature_2m_max,temperature_2m_min,"
                "precipitation_probability_max,precipitation_sum,wind_speed_10m_max,"
                "wind_direction_10m_dominant,sunrise,sunset"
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
                                data = await _attach_station_observation(data, lat, lon)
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
                data = await _attach_station_observation(data, lat, lon)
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
    observation = data.get("_observation")
    code = current.get("weather_code")
    feels_like = current.get("apparent_temperature")
    feels_text = f" (his qilinishi {feels_like}°C)" if feels_like is not None else ""

    def show(value):
        return "—" if value is None else value

    def value(key):
        values = daily.get(key) or ["—"]
        return show(values[0])

    if observation:
        source_note = (
            f"<i>Joriy ob-havo: eng yaqin stansiya kuzatuvi — "
            f"{observation.get('station_name') or observation.get('station_id')}, "
            f"{observation.get('distance_km')} km. "
            f"Kuzatuv vaqti: {observation.get('observed_at')} UTC.</i>\n"
            f"<i><a href=\"https://meteostat.net/\">Meteostat</a> • "
            f"<a href=\"https://creativecommons.org/licenses/by/4.0/\">CC BY 4.0</a></i>\n"
        )
    else:
        source_note = (
            f"<i>Model hisob-kitobi, stansiyaning bevosita o‘lchovi emas. "
            f"Ma’lumot vaqti: {show(current.get('time'))} (mahalliy vaqt).</i>\n"
        )

    return (
        f"🌤 <b>{city}</b>\n\n"
        f"<b>{CODES.get(code, 'Ob-havo holati aniqlanmadi')}</b>\n"
        f"🌡 Harorat: <b>{show(current.get('temperature_2m'))}°C</b> "
        f"{feels_text}\n"
        f"💧 Namlik: {show(current.get('relative_humidity_2m'))}%\n"
        f"💨 Shamol: {show(current.get('wind_speed_10m'))} km/soat "
        f"(yo‘nalish {show(current.get('wind_direction_10m'))}°)\n"
        f"🌬 Shamol kuchayishi: {show(current.get('wind_gusts_10m'))} km/soat\n"
        f"🧭 Bosim: {show(current.get('pressure_msl'))} hPa\n"
        f"🌧 Yog‘ingarchilik: {show(current.get('precipitation'))} mm\n"
        f"📈 Bugun: {value('temperature_2m_min')}°C / "
        f"{value('temperature_2m_max')}°C\n"
        f"☔ Yog‘ingarchilik ehtimoli: "
        f"{value('precipitation_probability_max')}%\n\n"
        f"{source_note}"
        f"<i>Prognoz: {_attribution(data)}</i>"
    )

def format_forecast(city, data, days=7):
    """Render readable hourly + daily Telegram forecasts without inventing values."""
    from datetime import date, datetime

    current = data.get("current") or {}
    hourly = data.get("hourly") or {}
    daily = data.get("daily") or {}
    daily_times = daily.get("time") or []
    count = min(max(int(days), 1), len(daily_times))
    provider = data.get("_provider", "Open-Meteo")

    def value_at(section, key, index):
        values = section.get(key) or []
        return values[index] if index < len(values) else None

    def number(value, digits=0):
        if value is None:
            return "—"
        try:
            numeric = float(value)
            return f"{numeric:.{digits}f}" if digits else f"{numeric:.0f}"
        except (TypeError, ValueError, OverflowError):
            return "—"

    def weather_icon(code):
        if code in (0, 1):
            return "☀️"
        if code == 2:
            return "🌤"
        if code == 3:
            return "☁️"
        if code in (45, 48):
            return "🌫"
        if code in (51, 53, 55, 61, 63, 65, 80, 81, 82):
            return "🌧"
        if code in (71, 73, 75):
            return "❄️"
        if code in (95, 96, 99):
            return "⛈"
        return "🌡"

    weekdays = (
        "Dushanba", "Seshanba", "Chorshanba", "Payshanba",
        "Juma", "Shanba", "Yakshanba",
    )

    def date_label(raw):
        try:
            parsed = date.fromisoformat(str(raw))
            return f"{parsed.day:02d}.{parsed.month:02d} • {weekdays[parsed.weekday()]}"
        except (TypeError, ValueError):
            return str(raw)

    lines = [
        f"📍 <b>{city}</b>",
        f"📅 <b>{count} kunlik prognoz</b>",
    ]

    # The 14-day view focuses on the longer outlook; the 24-hour detail
    # remains in /forecast so the two commands do not repeat a large block.
    if days <= 7:
        times = hourly.get("time") or []
        current_time = str(current.get("time") or "")
        start = 0
        if current_time:
            for index, stamp in enumerate(times):
                if str(stamp) >= current_time:
                    start = index
                    break
            else:
                start = len(times)

        end = min(start + 24, len(times))
        if end > start:
            lines.append("\n━━━━━━━━━━━━━━━━━━")
            lines.append("⏱ <b>Keyingi 24 soat</b>")
            lines.append("<i>Har bir qatorda alohida soat ko‘rsatilgan</i>")
            for index in range(start, end):
                stamp = str(times[index])
                hour = stamp[11:16] if len(stamp) >= 16 else stamp
                temp = number(value_at(hourly, "temperature_2m", index))
                rain = number(value_at(hourly, "precipitation_probability", index))
                feels = number(value_at(hourly, "apparent_temperature", index))
                wind = number(value_at(hourly, "wind_speed_10m", index))
                gust = number(value_at(hourly, "wind_gusts_10m", index))
                direction = number(value_at(hourly, "wind_direction_10m", index))
                pressure = number(value_at(hourly, "pressure_msl", index))
                rain_mm = number(value_at(hourly, "precipitation", index), 1)
                code = value_at(hourly, "weather_code", index)
                icon = weather_icon(code)
                lines.append(
                    f"<code>{hour}</code>  {icon} <b>{temp}°C</b>"
                    f"  •  his {feels}°  •  💧 {rain}% ({rain_mm} mm)\n"
                    f"💨 {wind} km/soat, kuchayish {gust}, yo‘nalish {direction}° "
                    f"• bosim {pressure} hPa"
                )

    if count:
        lines.append("\n━━━━━━━━━━━━━━━━━━")
        lines.append("🗓 <b>Kunlik prognoz</b>")
        for index in range(count):
            raw_date = daily_times[index]
            code = value_at(daily, "weather_code", index)
            low = number(value_at(daily, "temperature_2m_min", index))
            high = number(value_at(daily, "temperature_2m_max", index))
            rain_chance = number(
                value_at(daily, "precipitation_probability_max", index)
            )
            rain_amount = number(value_at(daily, "precipitation_sum", index), 1)
            wind_max = number(value_at(daily, "wind_speed_10m_max", index))
            wind_direction = number(value_at(daily, "wind_direction_10m_dominant", index))
            sunrise = value_at(daily, "sunrise", index)
            sunset = value_at(daily, "sunset", index)

            def clock(raw):
                if not raw or raw == "—":
                    return None
                text = str(raw)
                return text[-5:] if len(text) >= 5 else text

            sun_parts = []
            if clock(sunrise):
                sun_parts.append(f"🌅 {clock(sunrise)}")
            if clock(sunset):
                sun_parts.append(f"🌇 {clock(sunset)}")
            sun_text = "  •  ".join(sun_parts)

            lines.append(
                f"\n<b>{date_label(raw_date)}</b>"
                f"\n{weather_icon(code)} {CODES.get(code, 'Holat aniqlanmadi')}"
                f"  •  🌡 <b>{low}° / {high}°C</b>"
                f"\n☔ Ehtimol: <b>{rain_chance}%</b>"
                f"  •  Miqdor: <b>{rain_amount} mm</b>"
                f"\n💨 Shamol: {wind_max} km/soat, yo‘nalish {wind_direction}°"
                + (f"\n{sun_text}" if sun_text else "")
            )

    if count < days:
        lines.append(
            f"\nℹ️ Hozircha {count} kun uchun prognoz mavjud. "
            "Zaxira manbada prognoz muddati qisqaroq bo‘lishi mumkin."
        )

    if days > 7:
        lines.append(
            "\n<i>8–14 kunlik prognoz uzoq muddatli model bahosidir; "
            "yaqin kunlarga qaraganda noaniqligi yuqoriroq.</i>"
        )

    observed_time = current.get("time")
    if observed_time:
        lines.append(f"\n🕒 <i>Model yangilanishidagi joriy vaqt: {observed_time}</i>")
    lines.append("\n<i>Qiymatlar prognoz modelidan olinadi; bu stansiyaning bevosita o‘lchovi emas.</i>")
    lines.append(f"<i>{_attribution(data)}</i>")
    return "\n".join(lines)

