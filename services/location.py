"""Проверка координат и единая модель местоположения."""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Location:
    """Географическое местоположение, полученное из БД или Geocoding API."""

    name: str
    latitude: float
    longitude: float
    region: str | None = None
    country: str | None = None
    timezone: str | None = None
    city_id: int | None = None
    source: str = "coordinates"

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "region": self.region,
            "country": self.country,
            "timezone": self.timezone,
            "city_id": self.city_id,
            "source": self.source,
        }


def validate_coordinates(latitude: float, longitude: float) -> tuple[float, float]:
    """Проверяет и возвращает координаты в виде float."""
    
    if isinstance(latitude, bool) or isinstance(longitude, bool):
        raise ValueError("Координаты должны быть числами, а не логическими значениями.")

    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError) as exc:
        raise ValueError("Широта и долгота должны быть числами.") from exc

    if not math.isfinite(lat) or not math.isfinite(lon):
        raise ValueError("Координаты должны быть конечными числами.")
    if not -90 <= lat <= 90:
        raise ValueError("Широта должна находиться в диапазоне от -90 до 90.")
    if not -180 <= lon <= 180:
        raise ValueError("Долгота должна находиться в диапазоне от -180 до 180.")

    return lat, lon


def location_from_coordinates(
    latitude: float,
    longitude: float,
    name: str = "Указанные координаты",
) -> Location:
    lat, lon = validate_coordinates(latitude, longitude)
    return Location(name=name, latitude=lat, longitude=lon)
