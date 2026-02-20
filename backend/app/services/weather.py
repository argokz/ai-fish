import asyncio
import math
from collections import defaultdict
from datetime import date, datetime, timedelta

import httpx

from app.config import Settings
from app.models import HourSample, SlotWeather
from app.schemas import TimeSlot


class WeatherServiceError(Exception):
    pass


def _moon_phase_fraction(day: date) -> float:
    year = day.year
    month = day.month
    if month < 3:
        year -= 1
        month += 12

    a = year // 100
    b = 2 - a + (a // 4)
    julian_day = int(365.25 * (year + 4716)) + int(30.6001 * (month + 1)) + day.day + b - 1524.5
    days_since_new = julian_day - 2451549.5
    new_moons = days_since_new / 29.53058867
    return new_moons - math.floor(new_moons)


def _slot_for_hour(hour: int) -> TimeSlot | None:
    if 5 <= hour <= 11:
        return TimeSlot.MORNING
    if 12 <= hour <= 17:
        return TimeSlot.DAY
    if 18 <= hour <= 23:
        return TimeSlot.EVENING
    return None


async def fetch_open_meteo_forecast(
    client: httpx.AsyncClient,
    settings: Settings,
    latitude: float,
    longitude: float,
    timezone: str,
    days: int,
) -> dict:
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": timezone,
        "forecast_days": days,
        "hourly": ",".join(
            [
                "temperature_2m",
                "pressure_msl",
                "wind_speed_10m",
                "wind_direction_10m",
                "precipitation",
                "cloud_cover",
            ]
        ),
        "daily": "sunrise,sunset",
    }

    last_error: Exception | None = None
    for attempt in range(settings.weather_retries + 1):
        try:
            response = await client.get(settings.weather_api_base, params=params)
            response.raise_for_status()
            payload = response.json()
            if "hourly" not in payload:
                raise WeatherServiceError("Open-Meteo response missing hourly section")
            return payload
        except Exception as exc:  # noqa: BLE001 - unified retry path
            last_error = exc
            if attempt >= settings.weather_retries:
                break
            await asyncio.sleep(0.35 * (attempt + 1))

    raise WeatherServiceError(f"Failed to fetch Open-Meteo forecast: {last_error}") from last_error


def build_slot_weather(payload: dict, days: int) -> list[SlotWeather]:
    hourly = payload["hourly"]
    times = hourly["time"]
    temps = hourly["temperature_2m"]
    pressures = hourly["pressure_msl"]
    wind_speeds = hourly["wind_speed_10m"]
    wind_dirs = hourly["wind_direction_10m"]
    precip = hourly["precipitation"]
    clouds = hourly["cloud_cover"]

    by_slot: dict[tuple[date, TimeSlot], list[HourSample]] = defaultdict(list)
    first_day = datetime.fromisoformat(times[0]).date() if times else datetime.utcnow().date()
    last_day = first_day + timedelta(days=days - 1)

    for idx, ts in enumerate(times):
        moment = datetime.fromisoformat(ts)
        if moment.date() < first_day or moment.date() > last_day:
            continue

        slot = _slot_for_hour(moment.hour)
        if slot is None:
            continue

        sample = HourSample(
            time=moment,
            temperature_c=float(temps[idx]),
            pressure_hpa=float(pressures[idx]),
            wind_speed_ms=float(wind_speeds[idx]) / 3.6,
            wind_direction_deg=float(wind_dirs[idx]),
            precipitation_mm=float(precip[idx]),
            cloud_cover_pct=float(clouds[idx]),
        )
        by_slot[(moment.date(), slot)].append(sample)

    daily = payload.get("daily", {})
    sunrise_map = {}
    sunset_map = {}
    if daily:
        daily_times = daily.get("time", [])
        sunrises = daily.get("sunrise", [])
        sunsets = daily.get("sunset", [])
        for idx, ds in enumerate(daily_times):
            d = datetime.fromisoformat(ds).date()
            sunrise_map[d] = sunrises[idx] if idx < len(sunrises) else None
            sunset_map[d] = sunsets[idx] if idx < len(sunsets) else None

    result: list[SlotWeather] = []
    for (day, slot), samples in sorted(by_slot.items(), key=lambda item: (item[0][0], item[0][1].value)):
        samples_sorted = sorted(samples, key=lambda item: item.time)
        n = len(samples_sorted)
        avg_temp = sum(s.temperature_c for s in samples_sorted) / n
        avg_pressure = sum(s.pressure_hpa for s in samples_sorted) / n
        avg_wind = sum(s.wind_speed_ms for s in samples_sorted) / n
        avg_wind_dir = sum(s.wind_direction_deg for s in samples_sorted) / n
        avg_precip = sum(s.precipitation_mm for s in samples_sorted) / n
        avg_cloud = sum(s.cloud_cover_pct for s in samples_sorted) / n

        pressure_delta_hpa = samples_sorted[-1].pressure_hpa - samples_sorted[0].pressure_hpa
        pressure_delta_mmhg = pressure_delta_hpa * 0.750062

        result.append(
            SlotWeather(
                date=day,
                slot=slot,
                avg_temp_c=round(avg_temp, 2),
                est_water_temp_c=round(avg_temp - 1.5, 2),
                avg_pressure_hpa=round(avg_pressure, 2),
                pressure_delta_mmhg_6h=round(pressure_delta_mmhg, 2),
                avg_wind_speed_ms=round(avg_wind, 2),
                avg_wind_dir_deg=round(avg_wind_dir, 2),
                avg_precip_mm=round(avg_precip, 2),
                avg_cloud_cover_pct=round(avg_cloud, 2),
                moon_phase_fraction=round(_moon_phase_fraction(day), 3),
                sunrise=sunrise_map.get(day),
                sunset=sunset_map.get(day),
                hour_samples=samples_sorted,
            )
        )

    return result
