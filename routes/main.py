from flask import Blueprint, render_template

from models import FishSpecies

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def index():
    fishes = FishSpecies.query.order_by(FishSpecies.name).all()
    return render_template("index.html", fishes=fishes)
