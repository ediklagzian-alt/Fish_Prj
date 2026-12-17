from extensions import db


class MoonPhase(db.Model):
    __tablename__ = "moon_phases"

    id = db.Column(db.Integer, primary_key=True)

    date = db.Column(db.Date, nullable=False, unique=True)

    area = db.Column(db.Float)
    category = db.Column(db.Integer)
    phase = db.Column(db.Float)