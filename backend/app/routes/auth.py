
from datetime import datetime, timezone

from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity,
    get_jwt,
)

from extensions import db
from app.models import Admin, RevokedToken

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}

    username = data.get("username", "")
    password = data.get("password", "")

    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify({
            "status": "error",
            "message": "Invalid request data."
        }), 400

    username = username.strip()

    if not username or not password:
        return jsonify({
            "status": "error",
            "message": "Username and password are required."
        }), 400

    admin = Admin.query.filter_by(username=username).first()

    if not admin or not admin.check_password(password):
        return jsonify({
            "status": "error",
            "message": "Invalid username or password."
        }), 401

    if not admin.is_active:
        return jsonify({
            "status": "error",
            "message": "This account is inactive."
        }), 403

    admin.last_login_at = datetime.now(timezone.utc)
    db.session.commit()

    access_token = create_access_token(
        identity=str(admin.id),
        additional_claims={"role": admin.role}
    )

    return jsonify({
        "status": "success",
        "message": "Login successful.",
        "access_token": access_token,
        "admin": {
            "id": admin.id,
            "username": admin.username,
            "email": admin.email,
            "role": admin.role
        }
    }), 200


@auth_bp.get("/me")
@jwt_required()
def me():
    admin_id = get_jwt_identity()
    admin = db.session.get(Admin, int(admin_id))

    if not admin or not admin.is_active:
        return jsonify({
            "status": "error",
            "message": "Admin account not found or inactive."
        }), 404

    return jsonify({
        "status": "success",
        "admin": {
            "id": admin.id,
            "username": admin.username,
            "email": admin.email,
            "role": admin.role
        }
    }), 200


@auth_bp.post("/logout")
@jwt_required()
def logout():
    token_data = get_jwt()
    jti = token_data["jti"]

    existing_token = RevokedToken.query.filter_by(jti=jti).first()

    if not existing_token:
        revoked_token = RevokedToken(
            jti=jti,
            expires_at=datetime.fromtimestamp(
                token_data["exp"],
                tz=timezone.utc
            )
        )

        db.session.add(revoked_token)
        db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Logout successful."
    }), 200
