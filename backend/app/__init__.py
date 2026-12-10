from flask import Flask
from dotenv import load_dotenv

from app.config.settings import Config
from app.extensions import db, migrate
from app import models

def create_app(config_class=Config):

    load_dotenv()

    app = Flask(__name__)

    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)

    from app.routes.health import health_bp

    app.register_blueprint(
        health_bp,
        url_prefix="/api/v1"
    )

    return app