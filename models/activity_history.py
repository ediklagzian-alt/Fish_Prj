from datetime import datetime

from extensions import db


class ActivityHistory(db.Model):
    __tablename__ = "activity_history"

    id = db.Column(db.Integer, primary_key=True)

    city_id = db.Column(
        db.Integer,
        db.ForeignKey("cities.id")
    )

    species_id = db.Column(
        db.Integer,
        db.ForeignKey("fish_species.id"),
        nullable=True
    )

    calculation_type = db.Column(
        db.String(20),
        nullable=False,
        default="species"
    )

    location_name = db.Column(db.String(150))

    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)

    air_temperature = db.Column(db.Float)
    pressure = db.Column(db.Float)
    wind_speed = db.Column(db.Float)

    activity_score = db.Column(
        db.Integer,
        nullable=False
    )

    weather_snapshot = db.Column(db.JSON)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )