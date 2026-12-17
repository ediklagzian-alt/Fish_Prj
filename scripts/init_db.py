import sys
import csv

from pathlib import Path
from datetime import date

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from app import app
from extensions import db

from models import (
    City,
    FishSpecies,
    SpeciesProfile,
    MoonPhase,
)


DATA_DIR = BASE_DIR / "data"


def import_cities():

    if City.query.first() is not None:
        print("Города уже существуют. Импорт пропущен.")
        return

    file_path = DATA_DIR / "city.csv"

    added = 0
    existing = set()

    with open(file_path, "r", encoding="utf-8-sig") as file:

        reader = csv.DictReader(file)

        for row in reader:

            name = (
                row.get("city") or
                row.get("settlement") or ""
            ).strip()

            region = row.get("region", "").strip()

            if not name or not region:
                continue

            key = (name.casefold(), region.casefold())

            if key in existing:
                continue

            try:
                latitude = float(row["geo_lat"])
                longitude = float(row["geo_lon"])
            except (ValueError, KeyError):
                continue

            population = row.get("population", "").strip()

            city = City(
                name=name,
                region=region,
                latitude=latitude,
                longitude=longitude,
                timezone=row.get("timezone"),
                population=int(population) if population.isdigit() else None
            )

            db.session.add(city)

            existing.add(key)
            added += 1

    db.session.commit()

    print(f"Добавлено городов: {added}")


def import_moon_phases():

    if MoonPhase.query.first() is not None:
        print("Лунные фазы уже существуют. Импорт пропущен.")
        return

    file_path = DATA_DIR / "moon_phases_UTC_1800-2050.csv"

    batch = []
    added = 0

    with open(file_path, "r", encoding="utf-8-sig") as file:

        reader = csv.DictReader(file)

        for row in reader:

            batch.append({
                "date": date.fromisoformat(row["Date"]),
                "area": float(row["Area"]),
                "category": int(row["Category"]),
                "phase": float(row["Phase"])
            })

            if len(batch) >= 5000:

                db.session.execute(
                    MoonPhase.__table__.insert(),
                    batch
                )

                added += len(batch)
                batch.clear()

        if batch:

            db.session.execute(
                MoonPhase.__table__.insert(),
                batch
            )

            added += len(batch)

    db.session.commit()

    print(f"Добавлено записей лунных фаз: {added}")



def seed_fish_species():

    generic_species = FishSpecies.query.filter_by(
        name="Другой вид"
    ).all()

    for species in generic_species:
        SpeciesProfile.query.filter_by(
            species_id=species.id
        ).delete(synchronize_session=False)

        db.session.delete(species)

    species_list = [

        ("Карась", "Carassius spp."),
        ("Щука", "Esox lucius"),
        ("Окунь", "Perca fluviatilis"),
        ("Судак", "Sander lucioperca"),
        ("Лещ", "Abramis brama"),
        ("Плотва", "Rutilus rutilus"),
        ("Карп (сазан)", "Cyprinus carpio"),
        ("Сом", "Silurus glanis"),
        ("Линь", "Tinca tinca"),
        ("Налим", "Lota lota"),

    ]

    for name, latin_name in species_list:

        species = FishSpecies.query.filter_by(
            name=name
        ).first()

        if species is None:

            species = FishSpecies(
                name=name,
                latin_name=latin_name,
                is_generic=False
            )

            db.session.add(species)

    db.session.flush()

    for species in FishSpecies.query.all():

        profile = SpeciesProfile.query.filter_by(
            species_id=species.id
        ).first()

        if profile is None:

            db.session.add(
                SpeciesProfile(
                    species_id=species.id,
                    factor_weights={},
                    parameters={
                        "preferred_baits": [],
                        "best_times": [],
                        "methods": [],
                        "seasonal_notes": []
                    }
                )
            )

    db.session.commit()

    print("Справочник из 10 видов рыб подготовлен.")

def initialize_database():

    with app.app_context():

        print("Создание таблиц...")

        db.create_all()

        print("Импорт городов...")
        import_cities()

        print("Импорт лунных фаз...")
        import_moon_phases()

        print("Добавление видов рыб...")
        seed_fish_species()

        print("\nБаза данных успешно подготовлена!")


if __name__ == "__main__":
    initialize_database()