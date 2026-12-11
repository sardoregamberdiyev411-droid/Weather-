import aiohttp
import unicodedata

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


async def get_weather(lat, lon):
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": (
            "temperature_2m,relative_humidity_2m,apparent_temperature,"
            "precipitation,weather_code,wind_speed_10m"
        ),
        "daily": (
            "temperature_2m_max,temperature_2m_min,"
            "precipitation_probability_max"
        ),
        "forecast_days": 1,
        "timezone": "auto",
    }

    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(API, params=params) as response:
            response.raise_for_status()
            return await response.json()


def format_weather(city, data):
    current = data.get("current", {})
    daily = data.get("daily", {})
    code = current.get("weather_code")

    def value(key):
        return (daily.get(key) or ["—"])[0]

    return (
        f"🌤 <b>{city}</b>\n\n"
        f"<b>{CODES.get(code, 'Ob-havo holati aniqlanmadi')}</b>\n"
        f"🌡 Harorat: <b>{current.get('temperature_2m', '—')}°C</b> "
        f"(his qilinishi {current.get('apparent_temperature', '—')}°C)\n"
        f"💧 Namlik: {current.get('relative_humidity_2m', '—')}%\n"
        f"💨 Shamol: {current.get('wind_speed_10m', '—')} km/soat\n"
        f"🌧 Yog‘ingarchilik: {current.get('precipitation', '—')} mm\n"
        f"📈 Bugun: {value('temperature_2m_min')}°C / "
        f"{value('temperature_2m_max')}°C\n"
        f"☔ Yog‘ingarchilik ehtimoli: "
        f"{value('precipitation_probability_max')}%\n\n"
        f"<i>Model ma’lumoti • {current.get('time', '—')} (mahalliy vaqt). "
        "Manba: Open-Meteo.</i>\n"
        "<i>Bu bevosita meteorologik stansiya kuzatuvi bo‘lmasligi mumkin.</i>"
    )
