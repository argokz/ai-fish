from dataclasses import dataclass
from datetime import date, datetime

from app.schemas import TimeSlot


@dataclass(frozen=True)
class HourSample:
    time: datetime
    temperature_c: float
    pressure_hpa: float
    wind_speed_ms: float
    wind_direction_deg: float
    precipitation_mm: float
    cloud_cover_pct: float


@dataclass(frozen=True)
class SlotWeather:
    date: date
    slot: TimeSlot
    avg_temp_c: float
    est_water_temp_c: float
    avg_pressure_hpa: float
    pressure_delta_mmhg_6h: float
    avg_wind_speed_ms: float
    avg_wind_dir_deg: float
    avg_precip_mm: float
    avg_cloud_cover_pct: float
    moon_phase_fraction: float
    sunrise: str | None
    sunset: str | None
    hour_samples: list[HourSample]

