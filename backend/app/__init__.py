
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
    Room,
)

from app.routes.auth import auth_bp
from app.routes.admin import admin_bp
from app.routes.public import public_bp
from app.routes.webhook import webhook_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Validate required configuration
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

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    # JWT token revocation check
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        jti = jwt_payload.get("jti")

        if not jti:
            return True

        return db.session.query(
            db.exists().where(RevokedToken.jti == jti)
        ).scalar()

    # Register API routes
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(public_bp)
    app.register_blueprint(webhook_bp)

    # Configure CORS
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

    # Health check
    @app.get("/api/health")
    def health():
        return jsonify({
            "status": "success",
            "message": "Champarentalroom API is running"
        }), 200
        
        # Handle oversized requests
    @app.errorhandler(413)
    def request_entity_too_large(error):
        return jsonify({
            "status": "error",
            "message": "Request body is too large. Maximum allowed size is 5 MB."
        }), 413
        
    @app.get("/api/debug/routes")
    def debug_routes():
        return jsonify({
            "routes": [
                {
                    "rule": str(rule),
                    "endpoint": rule.endpoint,
                    "methods": sorted(rule.methods)
                }
                for rule in app.url_map.iter_rules()
            ]
        }), 200

    return app


