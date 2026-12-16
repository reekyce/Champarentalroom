
import hashlib
import hmac
import json
from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy.exc import IntegrityError

from extensions import db
from app.models import Operator, WebhookEvent, SyncLog
from app.utils.security import verify_webhook_signature


webhook_bp = Blueprint(
    "webhook",
    __name__,
    url_prefix="/api/webhooks"
)


@webhook_bp.post("/champaroom")
def receive_champaroom_webhook():

    # Read the original request body for signature verification
    raw_body = request.get_data()

    timestamp = request.headers.get("X-Webhook-Timestamp")
    signature = request.headers.get("X-Webhook-Signature")

    secret = current_app.config.get(
        "CHAMPAROOM_WEBHOOK_SECRET"
    )

    # Verify HMAC signature and timestamp
    if not verify_webhook_signature(
        secret,
        timestamp,
        signature,
        raw_body
    ):
        return jsonify({
            "status": "error",
            "message": "Invalid or expired webhook signature."
        }), 401

    # Parse JSON
    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return jsonify({
            "status": "error",
            "message": "Invalid JSON payload."
        }), 400

    if not isinstance(payload, dict):
        return jsonify({
            "status": "error",
            "message": "Payload must be a JSON object."
        }), 400

    event_id = payload.get("event_id")
    event_type = payload.get("event_type")
    data = payload.get("data")

    # Validate event ID
    if (
        not isinstance(event_id, str)
        or not event_id.strip()
        or len(event_id.strip()) > 150
    ):
        return jsonify({
            "status": "error",
            "message": "Invalid event_id."
        }), 400

    event_id = event_id.strip()

    # Validate event type
    if event_type != "operator.upsert":
        return jsonify({
            "status": "error",
            "message": "Unsupported event_type."
        }), 400

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "data must be a JSON object."
        }), 400

    # Validate required profile fields
    required_fields = [
        "source_operator_id",
        "operator_name",
        "business_name",
        "business_location"
    ]

    for field in required_fields:
        value = data.get(field)

        if not isinstance(value, str) or not value.strip():
            return jsonify({
                "status": "error",
                "message": f"{field} is required."
            }), 400

    source_operator_id = data["source_operator_id"].strip()
    operator_name = data["operator_name"].strip()
    business_name = data["business_name"].strip()
    business_location = data["business_location"].strip()

    if len(source_operator_id) > 100:
        return jsonify({
            "status": "error",
            "message": "source_operator_id is too long."
        }), 400

    # Validate optional text fields
    optional_limits = {
        "public_description": 10000,
        "profile_image_url": 500,
        "phone": 30,
        "email": 150
    }

    for field, max_length in optional_limits.items():
        value = data.get(field)

        if value is not None:
            if not isinstance(value, str) or len(value) > max_length:
                return jsonify({
                    "status": "error",
                    "message": f"Invalid {field}."
                }), 400

    # Validate contact visibility
    contact_visible = data.get("contact_visible", False)

    if not isinstance(contact_visible, bool):
        return jsonify({
            "status": "error",
            "message": "contact_visible must be true or false."
        }), 400

    # Validate source account status
    source_status = data.get("source_status", "active")

    if source_status not in ["active", "inactive", "suspended"]:
        return jsonify({
            "status": "error",
            "message": "Invalid source_status."
        }), 400

    # Calculate payload hash
    payload_hash = hashlib.sha256(raw_body).hexdigest()

    # Prevent duplicate event processing
    existing_event = WebhookEvent.query.filter_by(
        event_id=event_id
    ).first()

    if existing_event:

        # Reject reuse of an event ID with different content
        if not hmac.compare_digest(
            existing_event.payload_hash,
            payload_hash
        ):
            return jsonify({
                "status": "error",
                "message": "Event ID already exists with a different payload.",
                "duplicate": False
            }), 409

        # Same event and same payload
        if existing_event.status == "processed":
            return jsonify({
                "status": "success",
                "message": "Event already processed.",
                "duplicate": True
            }), 200

        return jsonify({
            "status": "error",
            "message": "Event is already being processed or requires retry.",
            "duplicate": False
        }), 409

    now = datetime.now(timezone.utc)

    event = WebhookEvent(
        event_id=event_id,
        event_type=event_type,
        payload_hash=payload_hash,
        status="processing"
    )

    db.session.add(event)

    try:
        operator = Operator.query.filter_by(
            source_operator_id=source_operator_id
        ).first()

        if operator is None:
            operator = Operator(
                source_operator_id=source_operator_id,
                operator_name=operator_name,
                business_name=business_name,
                business_location=business_location,
                directory_status="pending"
            )

            db.session.add(operator)

        # Update source-owned profile fields only.
        operator.operator_name = operator_name
        operator.business_name = business_name
        operator.business_location = business_location
        operator.public_description = data.get("public_description")
        operator.profile_image_url = data.get("profile_image_url")
        operator.phone = data.get("phone")
        operator.email = data.get("email")
        operator.contact_visible = contact_visible
        operator.source_status = source_status
        operator.last_synced_at = now

        # IMPORTANT:
        # Never update operator.directory_status here.

        event.status = "processed"
        event.processed_at = now

        db.session.add(SyncLog(
            source_operator_id=source_operator_id,
            event_type=event_type,
            status="success",
            message="Operator profile synchronized successfully."
        ))

        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        # Check whether another request inserted this event first.
        existing_event = WebhookEvent.query.filter_by(
            event_id=event_id
        ).first()

        if existing_event:

            if not hmac.compare_digest(
                existing_event.payload_hash,
                payload_hash
            ):
                return jsonify({
                    "status": "error",
                    "message": "Event ID already exists with a different payload.",
                    "duplicate": False
                }), 409

            if existing_event.status == "processed":
                return jsonify({
                    "status": "success",
                    "message": "Event already processed.",
                    "duplicate": True
                }), 200

            return jsonify({
                "status": "error",
                "message": "Event is already being processed or requires retry.",
                "duplicate": False
            }), 409

        return jsonify({
            "status": "error",
            "message": "Database conflict while processing webhook."
        }), 409

    except Exception:
        db.session.rollback()

        current_app.logger.exception(
            "Champaroom webhook processing failed."
        )

        return jsonify({
            "status": "error",
            "message": "Webhook processing failed."
        }), 500

    return jsonify({
        "status": "success",
        "message": "Operator synchronized successfully.",
        "duplicate": False
    }), 200
