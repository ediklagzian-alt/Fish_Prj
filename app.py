from flask import Flask

from config import Config
from extensions import db

import models
from routes.main import main_bp
from routes.analysis import analysis_bp
from routes.history import history_bp


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    db.init_app(app)

    app.register_blueprint(main_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(history_bp)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
