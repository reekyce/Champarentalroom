
from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from app.models import Operator


public_bp = Blueprint(
    "public",
    __name__,
    url_prefix="/api/public"
)


# =====================================================
# PUBLIC OPERATOR DIRECTORY
# SEARCH + LOCATION FILTER + PAGINATION
# =====================================================

@public_bp.get("/operators")
def get_public_operators():

    search = request.args.get("search", "").strip()
    location = request.args.get("location", "").strip()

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

    # Only approved operators with active source accounts
    query = Operator.query.filter_by(
        directory_status="approved",
        source_status="active"
    )

    # Search operator name, business name, and location
    if search:
        search_term = f"%{search}%"

        query = query.filter(
            or_(
                Operator.operator_name.ilike(search_term),
                Operator.business_name.ilike(search_term),
                Operator.business_location.ilike(search_term)
            )
        )

    # Filter by business location
    if location:
        query = query.filter(
            Operator.business_location.ilike(f"%{location}%")
        )

    total = query.count()

    total_pages = (total + per_page - 1) // per_page

    operators = (
        query
        .order_by(Operator.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    operator_data = []

    for operator in operators:
        operator_data.append({
            "id": operator.id,
            "operator_name": operator.operator_name,
            "business_name": operator.business_name,
            "business_location": operator.business_location,
            "public_description": operator.public_description,
            "profile_image_url": operator.profile_image_url,

            # Respect operator contact privacy
            "contact_visible": operator.contact_visible,
            "phone": operator.phone if operator.contact_visible else None,
            "email": operator.email if operator.contact_visible else None
        })

    return jsonify({
        "status": "success",
        "pagination": {
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages
        },
        "operators": operator_data
    }), 200


# =====================================================
# PUBLIC OPERATOR DETAILS
# =====================================================

@public_bp.get("/operators/<int:operator_id>")
def get_public_operator_details(operator_id):

    operator = Operator.query.filter_by(
        id=operator_id,
        directory_status="approved",
        source_status="active"
    ).first()

    if not operator:
        return jsonify({
            "status": "error",
            "message": "Operator not found."
        }), 404

    return jsonify({
        "status": "success",
        "operator": {
            "id": operator.id,
            "operator_name": operator.operator_name,
            "business_name": operator.business_name,
            "business_location": operator.business_location,
            "public_description": operator.public_description,
            "profile_image_url": operator.profile_image_url,

            # Respect operator contact privacy
            "contact_visible": operator.contact_visible,
            "phone": operator.phone if operator.contact_visible else None,
            "email": operator.email if operator.contact_visible else None
        }
    }), 200
