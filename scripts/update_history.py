import sys
from pathlib import Path

from sqlalchemy import inspect, text

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from app import app
from extensions import db
import models


def update_history():

    with app.app_context():

        inspector = inspect(db.engine)

        # Проверяем существование таблицы
        if inspector.has_table("activity_history"):

            # Проверяем количество записей через обычный SQL,
            # не используя ORM со старой структурой таблицы
            count = db.session.execute(
                text("SELECT COUNT(*) FROM activity_history")
            ).scalar_one()

            if count > 0:
                raise RuntimeError(
                    "Таблица содержит записи. "
                    "Удаление отменено во избежание потери данных."
                )

            print("Удаляем старую пустую таблицу...")

            db.metadata.tables["activity_history"].drop(
                db.engine,
                checkfirst=True
            )

        print("Создаём обновлённую таблицу...")

        db.create_all()

        print("Таблица activity_history успешно обновлена!")


if __name__ == "__main__":
    update_history()