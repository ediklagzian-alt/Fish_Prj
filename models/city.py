from extensions import db


class City(db.Model):
    __tablename__ = "cities"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)
    region = db.Column(db.String(100), nullable=False)

    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)

    timezone = db.Column(db.String(20))
    population = db.Column(db.Integer)

    __table_args__ = (
        db.UniqueConstraint(
            "name",
            "region",
            name="uq_city_region"
        ),
    )