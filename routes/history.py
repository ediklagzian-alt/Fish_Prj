from flask import Blueprint, render_template

from services.database import get_history

history_bp = Blueprint("history", __name__)


@history_bp.get("/history")
def history_page():
    return render_template("history.html", records=get_history(50))
