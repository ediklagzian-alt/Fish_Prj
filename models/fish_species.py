from extensions import db


class FishSpecies(db.Model):
    __tablename__ = "fish_species"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False, unique=True)
    latin_name = db.Column(db.String(150), unique=True)

    description = db.Column(db.Text)
    image = db.Column(db.String(255))

    is_generic = db.Column(db.Boolean, default=False)