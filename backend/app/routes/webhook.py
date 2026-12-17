
import hashlib
import hmac
import json

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy.exc import IntegrityError

from extensions import db

from app.models import (
    Operator,
    Room,
    WebhookEvent,
    SyncLog
)

from app.utils.security import verify_webhook_signature


webhook_bp = Blueprint(
    "webhook",
    __name__,
    url_prefix="/api/webhooks"
)


# =====================================================
# VALIDATE AND SYNCHRONIZE PUBLIC ROOMS
# =====================================================

def sync_operator_rooms(source_operator_id, rooms_data, operator):

    if not isinstance(rooms_data, list):
        raise ValueError("rooms must be a list.")

    validated_rooms = []
    seen_room_ids = set()

    # Validate the entire snapshot before changing the database.
    for item in rooms_data:

        if not isinstance(item, dict):
            raise ValueError("Each room must be a JSON object.")

        source_room_id = item.get("source_room_id")
        room_number = item.get("room_number")
        room_name = item.get("room_name")
        floor = item.get("floor")
        monthly_rent = item.get("monthly_rent")
        capacity = item.get("capacity", 1)
        description = item.get("description")
        status = item.get("status")

        # Source room ID
        if (
            isinstance(source_room_id, bool)
            or not isinstance(source_room_id, int)
            or source_room_id < 1
        ):
            raise ValueError("Invalid source_room_id.")

        if source_room_id in seen_room_ids:
            raise ValueError(
                f"Duplicate source_room_id: {source_room_id}."
            )

        seen_room_ids.add(source_room_id)

        # Room number
        if (
            not isinstance(room_number, str)
            or not room_number.strip()
            or len(room_number.strip()) > 30
        ):
            raise ValueError("Invalid room_number.")

        # Floor
        if (
            isinstance(floor, bool)
            or not isinstance(floor, int)
            or floor < 0
        ):
            raise ValueError("Invalid room floor.")

        # Monthly rent
        if isinstance(monthly_rent, bool) or monthly_rent is None:
            raise ValueError("Invalid monthly_rent.")

        try:
            rent = Decimal(str(monthly_rent))

            if not rent.is_finite() or rent < 0:
                raise ValueError("Invalid monthly_rent.")

            rent = rent.quantize(Decimal("0.01"))

            if rent > Decimal("99999999.99"):
                raise ValueError("Monthly rent is too large.")

        except (InvalidOperation, TypeError):
            raise ValueError("Invalid monthly_rent.")

        # Capacity
        if (
            isinstance(capacity, bool)
            or not isinstance(capacity, int)
            or capacity < 1
        ):
            raise ValueError("Invalid room capacity.")

        # Public statuses only
        if status not in ["Available", "Occupied"]:
            raise ValueError(
                "Room status must be Available or Occupied."
            )

        # Optional room name
        if room_name is not None:
            if (
                not isinstance(room_name, str)
                or len(room_name) > 100
            ):
                raise ValueError("Invalid room_name.")

            room_name = room_name.strip() or None

        # Optional description
        if description is not None:
            if (
                not isinstance(description, str)
                or len(description) > 10000
            ):
                raise ValueError("Invalid room description.")

        # Apply operator visibility settings.
        if (
            status == "Available"
            and not operator.show_available_rooms
        ):
            continue

        if (
            status == "Occupied"
            and not operator.show_occupied_rooms
        ):
            continue

        validated_rooms.append({
            "source_room_id": source_room_id,
            "room_number": room_number.strip(),
            "room_name": room_name,
            "floor": floor,
            "monthly_rent": rent,
            "capacity": capacity,
            "description": description,
            "status": status
        })

    # Full snapshot replacement.
    # This removes deleted, hidden and maintenance rooms.
    Room.query.filter_by(
        source_operator_id=str(source_operator_id)
    ).delete(synchronize_session=False)

    now = datetime.now(timezone.utc)

    for item in validated_rooms:

        db.session.add(
            Room(
                source_operator_id=str(source_operator_id),
                source_room_id=item["source_room_id"],
                room_number=item["room_number"],
                room_name=item["room_name"],
                floor=item["floor"],
                monthly_rent=item["monthly_rent"],
                capacity=item["capacity"],
                description=item["description"],
                status=item["status"],
                last_synced_at=now
            )
        )

    return len(validated_rooms)


# =====================================================
# RECEIVE CHAMPAROOM WEBHOOK
# =====================================================

@webhook_bp.post("/champaroom")
def receive_champaroom_webhook():

    # -------------------------------------------------
    # VERIFY SIGNATURE
    # -------------------------------------------------

    raw_body = request.get_data()

    timestamp = request.headers.get("X-Webhook-Timestamp")
    signature = request.headers.get("X-Webhook-Signature")

    secret = current_app.config.get(
        "CHAMPAROOM_WEBHOOK_SECRET"
    )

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

    # -------------------------------------------------
    # PARSE JSON
    # -------------------------------------------------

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

    if event_type not in [
        "operator.upsert",
        "rooms.sync"
    ]:
        return jsonify({
            "status": "error",
            "message": "Unsupported event_type."
        }), 400

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "data must be a JSON object."
        }), 400

    # -------------------------------------------------
    # SOURCE OPERATOR ID
    # -------------------------------------------------

    source_operator_id = data.get("source_operator_id")

    if (
        not isinstance(source_operator_id, str)
        or not source_operator_id.strip()
        or len(source_operator_id.strip()) > 100
    ):
        return jsonify({
            "status": "error",
            "message": "Invalid source_operator_id."
        }), 400

    source_operator_id = source_operator_id.strip()

    # -------------------------------------------------
    # OPERATOR UPSERT VALIDATION
    # -------------------------------------------------

    if event_type == "operator.upsert":

        operator_name = data.get("operator_name")

        if (
            not isinstance(operator_name, str)
            or not operator_name.strip()
            or len(operator_name.strip()) > 150
        ):
            return jsonify({
                "status": "error",
                "message": "Invalid operator_name."
            }), 400

        operator_name = operator_name.strip()

        # Directory settings
        directory_enabled = data.get("directory_enabled", False)
        phone_visible = data.get("phone_visible", False)
        email_visible = data.get("email_visible", False)

        show_available_rooms = data.get(
            "show_available_rooms", True
        )

        show_occupied_rooms = data.get(
            "show_occupied_rooms", False
        )

        visibility_fields = {
            "directory_enabled": directory_enabled,
            "phone_visible": phone_visible,
            "email_visible": email_visible,
            "show_available_rooms": show_available_rooms,
            "show_occupied_rooms": show_occupied_rooms
        }

        for field, value in visibility_fields.items():

            if not isinstance(value, bool):
                return jsonify({
                    "status": "error",
                    "message": f"{field} must be true or false."
                }), 400

        if not directory_enabled:
            phone_visible = False
            email_visible = False
            show_available_rooms = False
            show_occupied_rooms = False

        # Business details
        business_name = data.get("business_name")
        business_location = data.get("business_location")

        if business_name is not None:
            if (
                not isinstance(business_name, str)
                or len(business_name) > 200
            ):
                return jsonify({
                    "status": "error",
                    "message": "Invalid business_name."
                }), 400

        if business_location is not None:
            if (
                not isinstance(business_location, str)
                or len(business_location) > 255
            ):
                return jsonify({
                    "status": "error",
                    "message": "Invalid business_location."
                }), 400

        business_name = (business_name or "").strip()
        business_location = (business_location or "").strip()

        if directory_enabled and (
            not business_name or not business_location
        ):
            return jsonify({
                "status": "error",
                "message": (
                    "Business name and location are required "
                    "when directory publication is enabled."
                )
            }), 400

        # Optional text fields
        optional_limits = {
            "public_description": 10000,
            "profile_image_url": 500,
            "phone": 30,
            "email": 150
        }

        for field, max_length in optional_limits.items():

            value = data.get(field)

            if value is not None and (
                not isinstance(value, str)
                or len(value) > max_length
            ):
                return jsonify({
                    "status": "error",
                    "message": f"Invalid {field}."
                }), 400

        # Source status
        source_status = data.get("source_status", "active")

        if source_status not in [
            "active",
            "inactive",
            "suspended"
        ]:
            return jsonify({
                "status": "error",
                "message": "Invalid source_status."
            }), 400

    # -------------------------------------------------
    # ROOM SYNC VALIDATION
    # -------------------------------------------------

    elif event_type == "rooms.sync":

        rooms_data = data.get("rooms")

        if not isinstance(rooms_data, list):
            return jsonify({
                "status": "error",
                "message": "rooms must be a list."
            }), 400

    # -------------------------------------------------
    # DUPLICATE EVENT PROTECTION
    # -------------------------------------------------

    payload_hash = hashlib.sha256(raw_body).hexdigest()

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
                "message": (
                    "Event ID already exists with a different payload."
                )
            }), 409

        if existing_event.status == "processed":
            return jsonify({
                "status": "success",
                "message": "Event already processed.",
                "duplicate": True
            }), 200

        return jsonify({
            "status": "error",
            "message": (
                "Event requires retry or is being processed."
            )
        }), 409

    # -------------------------------------------------
    # PROCESS EVENT
    # -------------------------------------------------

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
        ).with_for_update().first()

        # =================================================
        # OPERATOR UPSERT
        # =================================================

        if event_type == "operator.upsert":

            # Do not create incomplete profiles.
            if operator is None and not directory_enabled:

                event.status = "processed"
                event.processed_at = now

                db.session.add(SyncLog(
                    source_operator_id=source_operator_id,
                    event_type=event_type,
                    status="success",
                    message=(
                        "Directory is disabled. "
                        "No operator profile was created."
                    )
                ))

                db.session.commit()

                return jsonify({
                    "status": "success",
                    "message": (
                        "Directory is disabled. No profile created."
                    ),
                    "duplicate": False
                }), 200

            if operator is None:

                operator = Operator(
                    source_operator_id=source_operator_id,
                    operator_name=operator_name,
                    business_name=business_name,
                    business_location=business_location,
                    directory_status="pending"
                )

                db.session.add(operator)

            # Source-owned profile fields
            operator.operator_name = operator_name

            if business_name:
                operator.business_name = business_name

            if business_location:
                operator.business_location = business_location

            operator.public_description = (
                data.get("public_description")
            )

            operator.profile_image_url = (
                data.get("profile_image_url")
            )

            # Contact privacy
            operator.phone = (
                data.get("phone") if phone_visible else None
            )

            operator.email = (
                data.get("email") if email_visible else None
            )

            # Directory settings
            operator.directory_enabled = directory_enabled
            operator.phone_visible = phone_visible
            operator.email_visible = email_visible

            operator.show_available_rooms = (
                show_available_rooms
            )

            operator.show_occupied_rooms = (
                show_occupied_rooms
            )

            operator.source_status = source_status
            operator.last_synced_at = now

            # Never overwrite directory_status.
            # Admin approval remains independent.

            # Remove stale rooms when publication is disabled
            # or the source operator is no longer active.
            if (
                not directory_enabled
                or source_status != "active"
            ):
                Room.query.filter_by(
                    source_operator_id=source_operator_id
                ).delete(synchronize_session=False)

            message = (
                "Operator profile synchronized successfully."
            )

        # =================================================
        # ROOMS SYNC
        # =================================================

        elif event_type == "rooms.sync":

            if operator is None:

                raise ValueError(
                    "Operator must be synchronized before rooms."
                )

            # Remove all rooms if the operator cannot publish.
            if (
                not operator.directory_enabled
                or operator.source_status != "active"
            ):

                Room.query.filter_by(
                    source_operator_id=source_operator_id
                ).delete(synchronize_session=False)

                synced_count = 0

                message = (
                    "Operator publication is disabled or inactive. "
                    "All public rooms were removed."
                )

            else:

                synced_count = sync_operator_rooms(
                    source_operator_id,
                    rooms_data,
                    operator
                )

                message = (
                    f"Successfully synchronized "
                    f"{synced_count} public rooms."
                )

        # -------------------------------------------------
        # SAVE EVENT AND SYNC LOG
        # -------------------------------------------------

        event.status = "processed"
        event.processed_at = now

        db.session.add(SyncLog(
            source_operator_id=source_operator_id,
            event_type=event_type,
            status="success",
            message=message
        ))

        # Commit event, logs and room changes together.
        db.session.commit()

    except ValueError as error:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    
    except IntegrityError:

        db.session.rollback()

        # Check whether another concurrent request
        # successfully processed this exact event.
        existing_event = WebhookEvent.query.filter_by(
            event_id=event_id
        ).first()

        if existing_event:

            same_payload = hmac.compare_digest(
                existing_event.payload_hash,
                payload_hash
            )

            if not same_payload:
                return jsonify({
                    "status": "error",
                    "message": (
                        "Event ID already exists with a different payload."
                    )
                }), 409

            if existing_event.status == "processed":
                return jsonify({
                    "status": "success",
                    "message": "Event already processed.",
                    "duplicate": True
                }), 200

        current_app.logger.exception(
            "Database conflict processing Champaroom webhook."
        )

        return jsonify({
            "status": "error",
            "message": (
                "Database conflict while processing webhook."
            )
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
        "message": message,
        "duplicate": False
    }), 200
