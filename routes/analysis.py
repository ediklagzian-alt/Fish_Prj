from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from core.calculator import calculate_species_activity
from core.general_activity import calculate_general_activity
from core.recommendations import get_recommendations
from models import FishSpecies, SpeciesProfile
from services.database import get_moon_phase, save_activity_history
from services.geocoding import resolve_city
from services.location import Location, location_from_coordinates, validate_coordinates
from services.openweather import OpenWeatherClient, OpenWeatherError

analysis_bp = Blueprint("analysis", __name__)


def _get_weather(location):
    client = OpenWeatherClient()
    current = client.get_current_weather(location.latitude, location.longitude)
    forecast = None
    forecast_warning = None
    try:
        forecast = client.get_forecast(location.latitude, location.longitude)
    except OpenWeatherError as exc:
        forecast_warning = f"Прогноз не получен: {exc} Текущая оценка будет менее точной."
    return current, forecast, forecast_warning


def _moon_date(current_weather: dict):
    stamp = current_weather.get("observed_at_utc")
    if stamp:
        try:
            return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(timezone.utc).date()
        except (TypeError, ValueError):
            pass
    return datetime.now(timezone.utc).date()


def _render_analysis(location: Location):
    try:
        current, forecast, forecast_warning = _get_weather(location)
        moon = get_moon_phase(_moon_date(current))
        general = calculate_general_activity(current, forecast, moon)

        fish_results = []
        fishes = FishSpecies.query.filter_by(is_generic=False).order_by(FishSpecies.name).all()
        for fish in fishes:
            profile = SpeciesProfile.query.filter_by(species_id=fish.id).first()
            if profile is None:
                continue
            calculated = calculate_species_activity(current, forecast, moon, profile)
            fish_results.append({"fish": fish, "result": calculated})

        save_activity_history(
            calculation_type="general",
            location=location,
            score=general["score"],
            weather=current,
        )

        forecast_items = (forecast or {}).get("items") or []
        return render_template(
            "result.html",
            location=location,
            current=current,
            general=general,
            fish_results=fish_results,
            forecast_items=forecast_items[:5],
            forecast_warning=forecast_warning,
            moon=moon,
        )
    except OpenWeatherError as exc:
        flash(str(exc), "error")
        return redirect(url_for("main.index"))
    except Exception:
        current_app.logger.exception("Ошибка при расчёте активности")
        flash("Не удалось рассчитать активность. Проверьте данные и повторите попытку.", "error")
        return redirect(url_for("main.index"))


@analysis_bp.post("/analyze")
def analyze():
    city = request.form.get("city", "").strip()
    region = request.form.get("region", "").strip() or None
    country_code = request.form.get("country_code", "").strip() or None
    latitude = request.form.get("latitude", "").strip()
    longitude = request.form.get("longitude", "").strip()

    if latitude or longitude:
        if city:
            flash("Укажите либо город, либо координаты, но не оба варианта одновременно.", "error")
            return redirect(url_for("main.index"))
        try:
            location = location_from_coordinates(latitude, longitude)
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("main.index"))
        return _render_analysis(location)

    if not city:
        flash("Введите город или обе координаты.", "error")
        return redirect(url_for("main.index"))

    try:
        matches = resolve_city(city, region=region, country_code=country_code, limit=5)
    except (ValueError, OpenWeatherError) as exc:
        flash(str(exc), "error")
        return redirect(url_for("main.index"))

    if not matches:
        flash("Город не найден. Попробуйте уточнить регион или ввести координаты.", "error")
        return redirect(url_for("main.index"))
    if len(matches) == 1:
        return _render_analysis(matches[0])
    return render_template("choose_location.html", matches=matches)


@analysis_bp.post("/analyze/location")
def analyze_selected_location():
    try:
        latitude, longitude = validate_coordinates(
            request.form.get("latitude"),
            request.form.get("longitude"),
        )
        city_id_value = request.form.get("city_id", "").strip()
        city_id = int(city_id_value) if city_id_value.isdigit() else None
        location = Location(
            name=request.form.get("name", "Выбранное местоположение"),
            latitude=latitude,
            longitude=longitude,
            region=request.form.get("region") or None,
            country=request.form.get("country") or None,
            city_id=city_id,
            source=request.form.get("source", "selection"),
        )
    except (ValueError, TypeError) as exc:
        flash(f"Некорректное местоположение: {exc}", "error")
        return redirect(url_for("main.index"))
    return _render_analysis(location)


@analysis_bp.get("/fish/<int:species_id>")
def fish_detail(species_id: int):
    species = FishSpecies.query.get_or_404(species_id)
    profile = SpeciesProfile.query.filter_by(species_id=species.id).first()
    if profile is None:
        flash("Для этого вида пока не создан профиль.", "error")
        return redirect(url_for("main.index"))

    try:
        latitude, longitude = validate_coordinates(
            request.args.get("lat"), request.args.get("lon")
        )
        city_id_value = request.args.get("city_id", "")
        city_id = int(city_id_value) if city_id_value.isdigit() else None
        location = Location(
            name=request.args.get("location_name", "Выбранное местоположение"),
            latitude=latitude,
            longitude=longitude,
            city_id=city_id,
        )
        current, forecast, forecast_warning = _get_weather(location)
        moon = get_moon_phase(_moon_date(current))
        result = calculate_species_activity(current, forecast, moon, profile)
        recommendations = get_recommendations(profile, _moon_date(current).month)
        save_activity_history(
            calculation_type="species",
            location=location,
            species_id=species.id,
            score=result["score"],
            weather=current,
        )
    except (ValueError, OpenWeatherError) as exc:
        flash(str(exc), "error")
        return redirect(url_for("main.index"))

    return render_template(
        "fish_detail.html",
        species=species,
        location=location,
        current=current,
        result=result,
        recommendations=recommendations,
        forecast_warning=forecast_warning,
        species_profile_source=profile.source,
        species_profile_confidence=profile.confidence,
    )

