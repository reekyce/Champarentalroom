
from datetime import datetime, timezone

from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from extensions import db, migrate, jwt

from app.models import (
    Operator,
    Admin,
    OperatorReview,
    SyncLog,
    WebhookEvent,
    ActivityLog,
    RevokedToken,
)

from app.routes.auth import auth_bp
from app.routes.admin import admin_bp
from app.routes.public import public_bp
from app.routes.webhook import webhook_bp



def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    required_settings = [
        "SECRET_KEY",
        "JWT_SECRET_KEY",
        "SQLALCHEMY_DATABASE_URI",
    ]

    for setting in required_settings:
        if not app.config.get(setting):
            raise RuntimeError(
                f"{setting} is missing from backend/.env"
            )

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    # JWT token revocation check
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        jti = jwt_payload["jti"]

        token = RevokedToken.query.filter_by(
            jti=jti
        ).first()

        return token is not None

    # Register API routes
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(public_bp)
    app.register_blueprint(webhook_bp)

    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": [
                    "https://champarentalroom-vv5o.onrender.com",
                    "http://localhost:5173",
                    "http://127.0.0.1:5173",
                ]
            }
        }
    )

    @app.get("/api/health")
    def health():
        return jsonify({
            "status": "success",
            "message": "Champarentalroom API is running"
        }), 200

    return app
