
from flask import Flask
from dotenv import load_dotenv

from app.config.settings import Config
from app.extensions import db, migrate, jwt
from app import models

from app.routes.farm_managers import farm_manager_bp
from app.routes.farms import farms_bp
from app.routes.animal_care import animal_care_bp
from app.routes.animals import animals_bp
# from app.routes.boardings import boardings_bp

def create_app(config_class=Config):
    load_dotenv()

    app = Flask(__name__)

    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    from app.routes.health import health_bp
    from app.routes.auth import auth_bp

    app.register_blueprint(
        health_bp,
        url_prefix="/api/v1"
    )
    app.register_blueprint(
        auth_bp,
        url_prefix="/api/v1/auth"
    )
    app.register_blueprint(
        farm_manager_bp,
        url_prefix="/api/v1"
    )
    app.register_blueprint(
        farms_bp,
        url_prefix="/api/v1"
    )
    app.register_blueprint(
        animal_care_bp,
        url_prefix="/api/v1"
    )
    app.register_blueprint(
        animals_bp,
        url_prefix="/api/v1"
    )
#     # app.register_blueprint(
#     # boardings_bp,
#     # url_prefix="/api/v1"
# )

    return app
