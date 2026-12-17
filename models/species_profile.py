from extensions import db


class SpeciesProfile(db.Model):
    __tablename__ = "species_profiles"

    id = db.Column(db.Integer, primary_key=True)

    species_id = db.Column(
        db.Integer,
        db.ForeignKey("fish_species.id"),
        nullable=False,
        unique=True
    )

    water_temp_min = db.Column(db.Float)
    water_temp_max = db.Column(db.Float)

    spawning_start_month = db.Column(db.Integer)
    spawning_end_month = db.Column(db.Integer)

    factor_weights = db.Column(db.JSON)

    parameters = db.Column(db.JSON)

    source = db.Column(db.Text)
    confidence = db.Column(db.String(30))