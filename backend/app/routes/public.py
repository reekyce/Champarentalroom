
from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from extensions import db
from app.models import Operator, Room


public_bp = Blueprint(
    "public",
    __name__,
    url_prefix="/api/public"
)


# =====================================================
# GET PUBLIC BUSINESSES
# SEARCH + PAGINATION
# =====================================================

@public_bp.get("/operators")
def get_public_operators():

    search = request.args.get("search", "").strip()

    # Validate pagination
    try:
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 10))
    except ValueError:
        return jsonify({
            "status": "error",
            "message": "Page and per_page must be integers."
        }), 400

    if page < 1:
        return jsonify({
            "status": "error",
            "message": "Page must be at least 1."
        }), 400

    if per_page < 1 or per_page > 100:
        return jsonify({
            "status": "error",
            "message": "per_page must be between 1 and 100."
        }), 400

    # Base query: approved and active businesses only
    query = Operator.query.filter_by(
        directory_enabled=True,
        directory_status="approved",
        source_status="active"
    )

    # Search businesses
    if search:
        search_term = f"%{search}%"

        query = query.filter(
            or_(
                Operator.business_name.ilike(search_term),
                Operator.operator_name.ilike(search_term),
                Operator.business_location.ilike(search_term)
            )
        )

    # Count matching businesses
    total = query.count()

    # Apply pagination
    operators = (
        query
        .order_by(Operator.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    operator_data = []

    for operator in operators:
        operator_data.append({
            "id": operator.id,
            "source_operator_id": operator.source_operator_id,

            # Public business information
            "business_name": operator.business_name,
            "operator_name": operator.operator_name,
            "business_location": operator.business_location,
            "public_description": operator.public_description,
            "profile_image_url": operator.profile_image_url,

            # Contact information respects privacy settings
            "phone": (
                operator.phone
                if operator.phone_visible else None
            ),
            "email": (
                operator.email
                if operator.email_visible else None
            ),

            # Public directory settings
            "directory_status": operator.directory_status,
            "show_available_rooms": operator.show_available_rooms,
            "show_occupied_rooms": operator.show_occupied_rooms
        })

    return jsonify({
        "status": "success",
        "pagination": {
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (
                (total + per_page - 1) // per_page
            )
        },
        "operators": operator_data
    }), 200


# =====================================================
# GET PUBLIC ROOMS FOR ONE BUSINESS
# STATUS VISIBILITY FILTER
# =====================================================

@public_bp.get("/operators/<string:source_operator_id>/rooms")
def get_public_operator_rooms(source_operator_id):

    # Find approved and active business
    operator = Operator.query.filter_by(
        source_operator_id=source_operator_id,
        directory_enabled=True,
        directory_status="approved",
        source_status="active"
    ).first()

    if not operator:
        return jsonify({
            "status": "error",
            "message": "Business not found or not publicly available."
        }), 404

    # Find rooms belonging to this source operator
    query = Room.query.filter_by(
        source_operator_id=source_operator_id
    )

    # Apply room visibility settings
    allowed_statuses = []

    if operator.show_available_rooms:
        allowed_statuses.append("Available")

    if operator.show_occupied_rooms:
        allowed_statuses.append("Occupied")

    # Maintenance and other statuses are never public
    if not allowed_statuses:
        rooms = []
    else:
        rooms = (
            query
            .filter(Room.status.in_(allowed_statuses))
            .order_by(
                Room.floor.asc(),
                Room.room_number.asc()
            )
            .all()
        )

    room_data = []

    for room in rooms:
        room_data.append({
            "id": room.id,
            "source_room_id": room.source_room_id,
            "room_number": room.room_number,
            "room_name": room.room_name,
            "floor": room.floor,
            "monthly_rent": float(room.monthly_rent),
            "capacity": room.capacity,
            "description": room.description,
            "status": room.status
        })

    return jsonify({
        "status": "success",
        "source_operator_id": source_operator_id,
        "total": len(room_data),
        "rooms": room_data
    }), 200
