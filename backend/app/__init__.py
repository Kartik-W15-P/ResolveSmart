import os
from pathlib import Path
from flask import Flask, send_from_directory
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager

from .config import Config

db = SQLAlchemy()
jwt = JWTManager()


def create_app():
    project_root = Path(__file__).resolve().parent.parent.parent
    frontend_dir = os.path.join(str(project_root), "frontend")

    app = Flask(__name__, static_folder=frontend_dir, static_url_path="")
    app.config.from_object(Config)

    db.init_app(app)
    jwt.init_app(app)
    CORS(app)

    # Import models so SQLAlchemy registers all tables
    from . import models  # noqa: F401

    # Register API Blueprints
    from .auth.routes import auth_bp
    from .complaints.routes import complaints_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(complaints_bp)

    # Optional health/root blueprints if present
    try:
        from .routes.health import health_bp
        app.register_blueprint(health_bp)
    except ImportError:
        pass

    @app.route("/")
    def serve_index():
        return send_from_directory(frontend_dir, "index.html")

    return app