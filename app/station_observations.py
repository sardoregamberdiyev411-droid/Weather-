"""Keyless nearest-station observations from Meteostat's public bulk datasets.

Meteostat publishes a rolling Parquet file of real-time station observations and a
Parquet directory of active station coordinates. No RapidAPI key is required for
these bulk datasets. Data may be absent or stale for a given region; callers must
fall back to their forecast provider in that case.
"""
import asyncio
import logging
import math
import time

OBSERVATIONS_URL = "https://data.meteostat.net/observations.parquet"
STATIONS_URL = "https://data.meteostat.net/stations.parquet"
CACHE_TTL = 5 * 60
MAX_AGE_HOURS = 12
MAX_DISTANCE_KM = 250
log = logging.getLogger("theweatheruz.station_observations")
_CACHE = {}
_LOCKS = {}
_SEMAPHORE = asyncio.Semaphore(1)


def _weather_code(coco):
    """Map Meteostat condition codes to the WMO codes used by the bot."""
    if coco is None:
        return None
    try:
        code = int(coco)
    except (TypeError, ValueError):
        return None
    if code in (1, 2):
        return 0 if code == 1 else 1
    if code == 3:
        return 2
    if code == 4:
        return 3
    if code in (5, 6):
        return 45
    if code in (7, 8, 17):
        return 61
    if code in (9, 18, 10, 11):
        return 65
    if code in (12, 13, 19, 20):
        return 73
    if code in (14, 21):
        return 71
    if code in (15, 22):
        return 73
    if code == 16:
        return 75
    if code == 23:
        return 96
    return None


def _query_nearest_station(lat, lon):
    """Run the public Parquet join in a worker thread (DuckDB handles HTTP range reads)."""
    import duckdb

    connection = duckdb.connect(
        database=":memory:",
        config={"threads": "2", "enable_progress_bar": "false"},
    )
    try:
        query = f"""
            WITH recent AS (
                SELECT
                    station, time, source, temp, rhum, prcp, wdir, wspd,
                    wpgt, pres, coco,
                    ROW_NUMBER() OVER (
                        PARTITION BY station ORDER BY time DESC
                    ) AS row_number
                FROM read_parquet('{OBSERVATIONS_URL}')
                WHERE time >= CURRENT_TIMESTAMP - INTERVAL '{MAX_AGE_HOURS} hours'
            ),
            candidates AS (
                SELECT
                    s.id AS station_id,
                    s.name AS station_name,
                    r.time AS observed_at,
                    r.source,
                    r.temp,
                    r.rhum,
                    r.prcp,
                    r.wdir,
                    r.wspd,
                    r.wpgt,
                    r.pres,
                    r.coco,
                    6371.0 * 2.0 * ASIN(SQRT(LEAST(1.0, GREATEST(0.0,
                        POWER(SIN(RADIANS(s.latitude - {float(lat)}) / 2.0), 2)
                        + COS(RADIANS({float(lat)})) * COS(RADIANS(s.latitude))
                        * POWER(SIN(RADIANS(s.longitude - {float(lon)}) / 2.0), 2)
                    )))) AS distance_km
                FROM recent r
                JOIN read_parquet('{STATIONS_URL}') s ON s.id = r.station
                WHERE r.row_number = 1
                  AND s.country = 'UZ'
                  AND s.latitude IS NOT NULL
                  AND s.longitude IS NOT NULL
                  AND (r.temp IS NOT NULL OR r.rhum IS NOT NULL OR r.wspd IS NOT NULL)
            )
            SELECT station_id, station_name, observed_at, source, temp, rhum,
                   prcp, wdir, wspd, wpgt, pres, coco, distance_km
            FROM candidates
            WHERE distance_km <= {MAX_DISTANCE_KM}
            ORDER BY distance_km ASC, observed_at DESC
            LIMIT 1
        """
        row = connection.execute(query).fetchone()
        if not row:
            return None
        (
            station_id, station_name, observed_at, source, temp, rhum,
            prcp, wdir, wspd, wpgt, pres, coco, distance_km,
        ) = row
        return {
            "station_id": station_id,
            "station_name": station_name,
            "observed_at": observed_at.isoformat() if observed_at else None,
            "source": source,
            "temperature": temp,
            "humidity": rhum,
            "precipitation": prcp,
            "wind_direction": wdir,
            "wind_speed": wspd,
            "wind_gust": wpgt,
            "pressure": pres,
            "weather_code": _weather_code(coco),
            "distance_km": round(float(distance_km), 1),
        }
    finally:
        connection.close()


async def get_nearest_station_observation(lat, lon):
    """Return the nearest fresh Uzbekistan station observation, or None."""
    latitude = float(lat)
    longitude = float(lon)
    if not (math.isfinite(latitude) and math.isfinite(longitude)):
        return None
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        return None

    key = (round(latitude, 2), round(longitude, 2))
    now = time.monotonic()
    cached = _CACHE.get(key)
    if cached and now - cached["saved_at"] < CACHE_TTL:
        return cached["data"]

    lock = _LOCKS.setdefault(key, asyncio.Lock())
    async with lock:
        cached = _CACHE.get(key)
        now = time.monotonic()
        if cached and now - cached["saved_at"] < CACHE_TTL:
            return cached["data"]

        async with _SEMAPHORE:
            result = await asyncio.to_thread(_query_nearest_station, latitude, longitude)
        _CACHE[key] = {"saved_at": time.monotonic(), "data": result}
        return result
