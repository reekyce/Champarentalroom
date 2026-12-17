
import hashlib
import hmac
import re
import time

from datetime import datetime, timezone
from functools import wraps

from flask import jsonify, request, current_app
from flask_jwt_extended import (
    verify_jwt_in_request,
    get_jwt_identity
)
from sqlalchemy.exc import IntegrityError

from extensions import db
from app.models import Admin, IntegrationNonce


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):

        verify_jwt_in_request()

        try:
            admin_id = int(get_jwt_identity())
        except (TypeError, ValueError):
            return jsonify({
                "status": "error",
                "message": "Invalid admin identity."
            }), 401

        admin = db.session.get(Admin, admin_id)

        if not admin:
            return jsonify({
                "status": "error",
                "message": "Admin account not found."
            }), 403

        if not admin.is_active:
            return jsonify({
                "status": "error",
                "message": "Admin account is inactive."
            }), 403

        if admin.role != "admin":
            return jsonify({
                "status": "error",
                "message": "Admin access required."
            }), 403

        return fn(*args, **kwargs)

    return wrapper


# =====================================================
# CHAMPAROOM SERVER-TO-SERVER AUTHENTICATION
# =====================================================

def integration_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):

        secret = current_app.config.get(
            "CHAMPAROOM_INTEGRATION_SECRET"
        )

        if not secret:
            current_app.logger.error(
                "CHAMPAROOM_INTEGRATION_SECRET is not configured."
            )

            return jsonify({
                "status": "error",
                "message": "Integration authentication is unavailable."
            }), 503

        timestamp = request.headers.get(
            "X-Integration-Timestamp", ""
        )

        nonce = request.headers.get(
            "X-Integration-Nonce", ""
        )

        signature = request.headers.get(
            "X-Integration-Signature", ""
        )

        # Validate required headers
        if not timestamp or not nonce or not signature:
            return jsonify({
                "status": "error",
                "message": "Missing integration authentication headers."
            }), 401

        # Validate timestamp format
        if not timestamp.isdigit():
            return jsonify({
                "status": "error",
                "message": "Invalid integration timestamp."
            }), 401

        request_time = int(timestamp)
        current_time = int(time.time())

        # Allow a maximum five-minute time difference
        if abs(current_time - request_time) > 300:
            return jsonify({
                "status": "error",
                "message": "Integration request has expired."
            }), 401

        # Validate nonce format
        if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", nonce):
            return jsonify({
                "status": "error",
                "message": "Invalid integration nonce."
            }), 401

        # Validate signature format
        if signature.startswith("sha256="):
            signature = signature[7:]

        if not re.fullmatch(r"[a-fA-F0-9]{64}", signature):
            return jsonify({
                "status": "error",
                "message": "Invalid integration signature format."
            }), 401

        # Hash the exact raw request body
        body = request.get_data(cache=True)

        body_hash = hashlib.sha256(body).hexdigest()

        # Preserve the exact query string bytes
        query_hash_input = request.query_string.hex()

        # Build canonical request
        canonical_request = "\n".join([
            timestamp,
            request.method.upper(),
            request.path,
            query_hash_input,
            body_hash,
            nonce
        ])

        # Generate expected HMAC signature
        expected_signature = hmac.new(
            secret.encode("utf-8"),
            canonical_request.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

        # Compare signatures safely
        if not hmac.compare_digest(
            expected_signature,
            signature.lower()
        ):
            return jsonify({
                "status": "error",
                "message": "Invalid integration signature."
            }), 401

        # Store nonce to prevent request replay
        try:
            used_nonce = IntegrationNonce(
                nonce=nonce,
                created_at=datetime.now(timezone.utc)
            )

            db.session.add(used_nonce)
            db.session.commit()

        except IntegrityError:
            db.session.rollback()

            return jsonify({
                "status": "error",
                "message": "Integration request has already been used."
            }), 409

        except Exception:
            db.session.rollback()

            current_app.logger.exception(
                "Unable to register integration nonce."
            )

            return jsonify({
                "status": "error",
                "message": "Integration authentication failed."
            }), 500

        return fn(*args, **kwargs)

    return wrapper
