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


auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/api/auth"
)


# =====================================================
# ADMIN LOGIN
# =====================================================

@auth_bp.post("/login")
def login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Invalid request data."
        }), 400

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

    admin = Admin.query.filter_by(
        username=username
    ).first()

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

    if admin.role != "admin":
        return jsonify({
            "status": "error",
            "message": "Admin access required."
        }), 403

    try:
        admin.last_login_at = datetime.now(timezone.utc)
        db.session.commit()

        access_token = create_access_token(
            identity=str(admin.id),
            additional_claims={
                "role": admin.role
            }
        )

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to complete login."
        }), 500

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


# =====================================================
# GET CURRENT ADMIN
# =====================================================

@auth_bp.get("/me")
@jwt_required()
def me():

    try:
        admin_id = int(get_jwt_identity())
    except (TypeError, ValueError):
        return jsonify({
            "status": "error",
            "message": "Invalid admin identity."
        }), 401

    admin = db.session.get(Admin, admin_id)

    if not admin or not admin.is_active:
        return jsonify({
            "status": "error",
            "message": "Admin account not found or inactive."
        }), 403

    if admin.role != "admin":
        return jsonify({
            "status": "error",
            "message": "Admin access required."
        }), 403

    return jsonify({
        "status": "success",
        "admin": {
            "id": admin.id,
            "username": admin.username,
            "email": admin.email,
            "role": admin.role
        }
    }), 200


# =====================================================
# ADMIN LOGOUT
# =====================================================

@auth_bp.post("/logout")
@jwt_required()
def logout():

    token_data = get_jwt()
    jti = token_data.get("jti")

    if not jti:
        return jsonify({
            "status": "error",
            "message": "Invalid token information."
        }), 400

    existing_token = RevokedToken.query.filter_by(
        jti=jti
    ).first()

    if not existing_token:

        revoked_token = RevokedToken(
            jti=jti,
            expires_at=datetime.fromtimestamp(
                token_data["exp"],
                tz=timezone.utc
            )
        )

        try:
            db.session.add(revoked_token)
            db.session.commit()

        except Exception:
            db.session.rollback()

            return jsonify({
                "status": "error",
                "message": "Unable to complete logout."
            }), 500

    return jsonify({
        "status": "success",
        "message": "Logout successful."
    }), 200