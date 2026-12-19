"""Поиск городов сначала в локальной SQLite, затем через OpenWeather Geocoding."""

from __future__ import annotations

from typing import Any

from services.location import Location
from services.openweather import (
    GEOCODING_DIRECT_URL,
    OpenWeatherClient,
    OpenWeatherRequestError,
)


def search_saved_cities(query: str, region: str | None = None, limit: int = 10) -> list[Location]:
    """Ищет город в SQLite. Вызывать внутри app.app_context()."""
    from models import City

    normalized_query = (query or "").strip()
    if len(normalized_query) < 2:
        raise ValueError("Введите не менее двух символов названия города.")
    if not 1 <= limit <= 100:
        raise ValueError("Лимит результатов должен быть от 1 до 100.")

    exact_query = City.query.filter(City.name.ilike(normalized_query))
    partial_query = City.query.filter(City.name.ilike(f"%{normalized_query}%"))

    if region:
        exact_query = exact_query.filter(City.region.ilike(f"%{region.strip()}%"))
        partial_query = partial_query.filter(City.region.ilike(f"%{region.strip()}%"))

    exact = exact_query.order_by(City.name, City.region).limit(limit).all()
    exact_ids = {city.id for city in exact}
    remaining = max(limit - len(exact), 0)
    partial = []
    if remaining:
        partial = [
            city for city in partial_query.order_by(City.name, City.region).limit(limit).all()
            if city.id not in exact_ids
        ][:remaining]

    cities = exact + partial
    return [
        Location(
            name=city.name,
            latitude=city.latitude,
            longitude=city.longitude,
            region=city.region,
            timezone=city.timezone,
            city_id=city.id,
            source="sqlite",
        )
        for city in cities
    ]


def geocode_city(
    query: str,
    country_code: str | None = None,
    limit: int = 5,
    client: OpenWeatherClient | None = None,
) -> list[Location]:
    """Ищет название города через OpenWeather Geocoding API."""
    name = (query or "").strip()
    if len(name) < 2:
        raise ValueError("Введите не менее двух символов названия города.")
    if not 1 <= limit <= 5:
        raise ValueError("OpenWeather Geocoding API возвращает от 1 до 5 результатов.")

    search_name = name
    if country_code:
        country = country_code.strip().upper()
        if len(country) != 2 or not country.isalpha():
            raise ValueError("Код страны должен состоять из двух букв, например RU.")
        search_name = f"{name},{country}"

    api = client or OpenWeatherClient()
    data: Any = api.request_json(
        GEOCODING_DIRECT_URL,
        {"q": search_name, "limit": limit},
    )
    if not isinstance(data, list):
        raise OpenWeatherRequestError("Geocoding API вернул неожиданный формат данных.")

    results: list[Location] = []
    for item in data:
        if not isinstance(item, dict) or item.get("lat") is None or item.get("lon") is None:
            continue
        local_names = item.get("local_names") or {}
        results.append(
            Location(
                name=local_names.get("ru") or item.get("name") or name,
                latitude=float(item["lat"]),
                longitude=float(item["lon"]),
                region=item.get("state"),
                country=item.get("country"),
                source="openweather_geocoding",
            )
        )
    return results


def resolve_city(
    query: str,
    region: str | None = None,
    country_code: str | None = None,
    limit: int = 5,
    client: OpenWeatherClient | None = None,
) -> list[Location]:
    """Сначала ищет в локальной БД; при отсутствии совпадений обращается к API.

    Если в SQLite найдено несколько городов с одинаковым названием,
    возвращает список вариантов — пользователь должен выбрать нужный.
    """
    local_results = search_saved_cities(query, region=region, limit=limit)
    if local_results:
        return local_results
    return geocode_city(query, country_code=country_code, limit=min(limit, 5), client=client)
