
from flask import Blueprint, jsonify, request
from sqlalchemy import or_
from flask_jwt_extended import get_jwt_identity

from extensions import db
from app.models import (Operator,OperatorReview,ActivityLog, SyncLog)
from app.utils.decorators import admin_required, integration_required


admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/api/admin"
)


# =====================================================
# ADMIN DASHBOARD
# =====================================================

@admin_bp.get("/dashboard")
@admin_required
def dashboard():

    total_operators = Operator.query.count()

    approved_operators = Operator.query.filter_by(
        directory_status="approved"
    ).count()

    pending_operators = Operator.query.filter_by(
        directory_status="pending"
    ).count()

    rejected_operators = Operator.query.filter_by(
        directory_status="rejected"
    ).count()

    suspended_operators = Operator.query.filter_by(
        directory_status="suspended"
    ).count()

    recent_operators = (
        Operator.query
        .order_by(Operator.created_at.desc())
        .limit(5)
        .all()
    )

    recent_data = []

    for operator in recent_operators:
        recent_data.append({
            "id": operator.id,
            "operator_name": operator.operator_name,
            "business_name": operator.business_name,
            "directory_status": operator.directory_status,
            "source_status": operator.source_status,
            "created_at": (
                operator.created_at.isoformat()
                if operator.created_at else None
            )
        })

    return jsonify({
        "status": "success",
        "dashboard": {
            "total_operators": total_operators,
            "approved_operators": approved_operators,
            "pending_operators": pending_operators,
            "rejected_operators": rejected_operators,
            "suspended_operators": suspended_operators
        },
        "recent_operators": recent_data
    }), 200



@admin_bp.get("/integration/operators")
@integration_required
def integration_get_operators():

    search = request.args.get("search", "").strip()
    status = request.args.get("status", "pending").strip().lower()

    # Validate pagination
    try:
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 100))
    except (ValueError, TypeError):
        return jsonify({
            "status": "error",
            "message": "Invalid pagination parameters."
        }), 400

    if page < 1 or per_page < 1 or per_page > 100:
        return jsonify({
            "status": "error",
            "message": "Invalid pagination parameters."
        }), 400

    # Validate directory status
    allowed_statuses = {
        "pending",
        "approved",
        "rejected",
        "suspended"
    }

    if status not in allowed_statuses:
        return jsonify({
            "status": "error",
            "message": "Invalid directory status."
        }), 400

    # Base query
    query = Operator.query

    # Pending applications must have explicit publication consent
    # and an active source account.
    if status == "pending":
        query = query.filter(
            Operator.directory_status == "pending",
            Operator.directory_enabled.is_(True),
            Operator.source_status == "active"
        )
    else:
        query = query.filter(
            Operator.directory_status == status
        )

    # Search operators and businesses
    if search:
        search_term = f"%{search}%"

        query = query.filter(
            or_(
                Operator.operator_name.ilike(search_term),
                Operator.business_name.ilike(search_term)
            )
        )

    # Count matching operators
    total = query.count()

    total_pages = (total + per_page - 1) // per_page

    # Fetch paginated operators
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
            "source_operator_id": operator.source_operator_id,
            "operator_name": operator.operator_name,
            "business_name": operator.business_name,
            "business_location": operator.business_location,
            "profile_image_url": operator.profile_image_url,

            # Publication permission
            "directory_enabled": operator.directory_enabled,

            # Privacy settings
            "phone_visible": operator.phone_visible,
            "email_visible": operator.email_visible,
            "show_available_rooms": operator.show_available_rooms,
            "show_occupied_rooms": operator.show_occupied_rooms,

            # Account statuses
            "directory_status": operator.directory_status,
            "source_status": operator.source_status,

            # Timestamp
            "created_at": (
                operator.created_at.isoformat()
                if operator.created_at else None
            )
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


# GET OPERATOR DETAILS

@admin_bp.get("/integration/operators/<int:operator_id>")
@integration_required
def integration_get_operator_details(operator_id):

    operator = db.session.get(Operator, operator_id)

    if not operator:
        return jsonify({
            "status": "error",
            "message": "Operator not found."
        }), 404

    return jsonify({
        "status": "success",
        "operator": {
            "id": operator.id,
            "source_operator_id": operator.source_operator_id,
            "operator_name": operator.operator_name,
            "business_name": operator.business_name,
            "business_location": operator.business_location,
            "public_description": operator.public_description,
            "profile_image_url": operator.profile_image_url,
            "phone": operator.phone,
            "email": operator.email,
            "directory_enabled": operator.directory_enabled,
            "phone_visible": operator.phone_visible,
            "email_visible": operator.email_visible,
            "show_available_rooms": operator.show_available_rooms,
            "show_occupied_rooms": operator.show_occupied_rooms,
            "source_status": operator.source_status,
            "directory_status": operator.directory_status,
            "last_synced_at": (
                operator.last_synced_at.isoformat()
                if operator.last_synced_at else None
            ),
            "created_at": (
                operator.created_at.isoformat()
                if operator.created_at else None
            ),
            "updated_at": (
                operator.updated_at.isoformat()
                if operator.updated_at else None
            )
        }
    }), 200


# APPROVE OPERATOR THROUGH CHAMPAROOM

@admin_bp.post("/integration/operators/<int:operator_id>/approve")
@integration_required
def integration_approve_operator(operator_id):

    operator = db.session.get(Operator, operator_id)

    if not operator:
        return jsonify({
            "status": "error",
            "message": "Operator not found."
        }), 404

    if not operator.directory_enabled:
        return jsonify({
            "status": "error",
            "message": "Operator has not enabled public directory listing."
        }), 409

    if operator.source_status != "active":
        return jsonify({
            "status": "error",
            "message": "Inactive operators cannot be approved."
        }), 409

    if operator.directory_status != "pending":
        return jsonify({
            "status": "error",
            "message": "Only pending operators can be approved.",
            "current_status": operator.directory_status
        }), 409

    data = request.get_json(silent=True) or {}
    reason = data.get("reason", "")

    if not isinstance(reason, str):
        return jsonify({
            "status": "error",
            "message": "Reason must be a string."
        }), 400

    reason = reason.strip()
    previous_status = operator.directory_status

    try:
        operator.directory_status = "approved"

        review = OperatorReview(
            operator_id=operator.id,
            admin_id=None,
            previous_status=previous_status,
            new_status="approved",
            reason=reason or "Approved through Champaroom."
        )

        activity = ActivityLog(
            admin_id=None,
            action="approve_operator",
            entity_type="operator",
            entity_id=str(operator.id),
            description=(
                f"Operator approved through Champaroom integration: "
                f"{operator.business_name}"
            ),
            ip_address=None
        )

        db.session.add(review)
        db.session.add(activity)
        db.session.commit()

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to approve operator."
        }), 500

    return jsonify({
        "status": "success",
        "message": "Operator approved successfully.",
        "operator": {
            "id": operator.id,
            "business_name": operator.business_name,
            "previous_status": previous_status,
            "directory_status": operator.directory_status,
            "directory_enabled": operator.directory_enabled,
            "source_status": operator.source_status
        }
    }), 200


# REJECT OPERATOR THROUGH CHAMPAROOM

@admin_bp.post("/integration/operators/<int:operator_id>/reject")
@integration_required
def integration_reject_operator(operator_id):

    operator = db.session.get(Operator, operator_id)

    if not operator:
        return jsonify({
            "status": "error",
            "message": "Operator not found."
        }), 404

    if not operator.directory_enabled:
        return jsonify({
            "status": "error",
            "message": "Operator has not enabled public directory listing."
        }), 409

    if operator.source_status != "active":
        return jsonify({
            "status": "error",
            "message": "Inactive operators cannot be rejected."
        }), 409

    if operator.directory_status != "pending":
        return jsonify({
            "status": "error",
            "message": "Only pending operators can be rejected.",
            "current_status": operator.directory_status
        }), 409

    data = request.get_json(silent=True) or {}
    reason = data.get("reason", "")

    if not isinstance(reason, str):
        return jsonify({
            "status": "error",
            "message": "Reason must be a string."
        }), 400

    reason = reason.strip()

    if not reason:
        return jsonify({
            "status": "error",
            "message": "A rejection reason is required."
        }), 400

    previous_status = operator.directory_status

    try:
        operator.directory_status = "rejected"

        review = OperatorReview(
            operator_id=operator.id,
            admin_id=None,
            previous_status=previous_status,
            new_status="rejected",
            reason=reason
        )

        activity = ActivityLog(
            admin_id=None,
            action="reject_operator",
            entity_type="operator",
            entity_id=str(operator.id),
            description=(
                f"Operator rejected through Champaroom integration: "
                f"{operator.business_name}. Reason: {reason}"
            ),
            ip_address=None
        )

        db.session.add(review)
        db.session.add(activity)
        db.session.commit()

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to reject operator."
        }), 500

    return jsonify({
        "status": "success",
        "message": "Operator rejected successfully.",
        "operator": {
            "id": operator.id,
            "business_name": operator.business_name,
            "previous_status": previous_status,
            "directory_status": operator.directory_status,
            "source_status": operator.source_status,
            "rejection_reason": reason
        }
    }), 200


# =====================================================
# GET ALL OPERATORS
# SEARCH + FILTER + PAGINATION
# =====================================================

@admin_bp.get("/operators")
@admin_required
def get_operators():

    # Get query parameters
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip().lower()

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

    # Validate directory status
    allowed_statuses = {
        "pending",
        "approved",
        "rejected",
        "suspended"
    }

    if status and status not in allowed_statuses:
        return jsonify({
            "status": "error",
            "message": "Invalid directory status.",
            "allowed_statuses": sorted(allowed_statuses)
        }), 400

    # Base query
    query = Operator.query

    # Search operator and business names
    if search:
        search_term = f"%{search}%"

        query = query.filter(
            or_(
                Operator.operator_name.ilike(search_term),
                Operator.business_name.ilike(search_term)
            )
        )

    # Filter by directory status
    if status:
        query = query.filter_by(
            directory_status=status
        )

    # Total matching records
    total = query.count()

    # Calculate total pages
    total_pages = (total + per_page - 1) // per_page

    # Fetch paginated results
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
            "source_operator_id": operator.source_operator_id,
            "operator_name": operator.operator_name,
            "business_name": operator.business_name,
            "business_location": operator.business_location,
            "profile_image_url": operator.profile_image_url,

            # Publication permission
            "directory_enabled": operator.directory_enabled,

            # Privacy settings
            "phone_visible": operator.phone_visible,
            "email_visible": operator.email_visible,
            "show_available_rooms": operator.show_available_rooms,
            "show_occupied_rooms": operator.show_occupied_rooms,

            # Account statuses
            "directory_status": operator.directory_status,
            "source_status": operator.source_status,

            "created_at": (
                operator.created_at.isoformat()
                if operator.created_at else None
            )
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
# GET OPERATOR DETAILS
# =====================================================


@admin_bp.get("/operators/<int:operator_id>")
@admin_required
def get_operator_details(operator_id):

    operator = db.session.get(Operator, operator_id)

    if not operator:
        return jsonify({
            "status": "error",
            "message": "Operator not found."
        }), 404

    return jsonify({
        "status": "success",
        "operator": {
            "id": operator.id,
            "source_operator_id": operator.source_operator_id,

            # Public profile
            "operator_name": operator.operator_name,
            "business_name": operator.business_name,
            "business_location": operator.business_location,
            "public_description": operator.public_description,
            "profile_image_url": operator.profile_image_url,

            # Contact information
            "phone": operator.phone,
            "email": operator.email,

            # Publication permission
            "directory_enabled": operator.directory_enabled,

            # Independent privacy settings
            "phone_visible": operator.phone_visible,
            "email_visible": operator.email_visible,
            "show_available_rooms": operator.show_available_rooms,
            "show_occupied_rooms": operator.show_occupied_rooms,

            # Account statuses
            "source_status": operator.source_status,
            "directory_status": operator.directory_status,

            # Timestamps
            "last_synced_at": (
                operator.last_synced_at.isoformat()
                if operator.last_synced_at else None
            ),
            "created_at": (
                operator.created_at.isoformat()
                if operator.created_at else None
            ),
            "updated_at": (
                operator.updated_at.isoformat()
                if operator.updated_at else None
            )
        }
    }), 200


# =====================================================
# APPROVE OPERATOR
# =====================================================


@admin_bp.post("/operators/<int:operator_id>/approve")
@admin_required
def approve_operator(operator_id):

    operator = db.session.get(Operator, operator_id)

    if not operator:
        return jsonify({
            "status": "error",
            "message": "Operator not found."
        }), 404

    # Check publication consent
    if not operator.directory_enabled:
        return jsonify({
            "status": "error",
            "message": "Operator has not enabled public directory listing."
        }), 409

    # Check source account status
    if operator.source_status != "active":
        return jsonify({
            "status": "error",
            "message": "Inactive operators cannot be approved.",
            "source_status": operator.source_status
        }), 409

    # Only pending operators can be approved
    if operator.directory_status != "pending":
        return jsonify({
            "status": "error",
            "message": "Only pending operators can be approved.",
            "current_status": operator.directory_status
        }), 409

    data = request.get_json(silent=True) or {}
    reason = data.get("reason", "")

    if not isinstance(reason, str):
        return jsonify({
            "status": "error",
            "message": "Reason must be a string."
        }), 400

    admin_id = int(get_jwt_identity())
    previous_status = operator.directory_status

    try:
        # Update directory approval status
        operator.directory_status = "approved"

        # Save review history
        review = OperatorReview(
            operator_id=operator.id,
            admin_id=admin_id,
            previous_status=previous_status,
            new_status="approved",
            reason=reason.strip() or None
        )

        # Save admin activity
        activity = ActivityLog(
            admin_id=admin_id,
            action="approve_operator",
            entity_type="operator",
            entity_id=str(operator.id),
            description=(
                f"Approved operator: {operator.business_name}"
            ),
            ip_address=request.remote_addr
        )

        db.session.add(review)
        db.session.add(activity)

        db.session.commit()

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to approve operator."
        }), 500

    return jsonify({
        "status": "success",
        "message": "Operator approved successfully.",
        "operator": {
            "id": operator.id,
            "business_name": operator.business_name,
            "previous_status": previous_status,
            "directory_status": operator.directory_status,
            "directory_enabled": operator.directory_enabled,
            "source_status": operator.source_status
        }
    }), 200


# =====================================================
# REJECT OPERATOR
# =====================================================

@admin_bp.post("/operators/<int:operator_id>/reject")
@admin_required
def reject_operator(operator_id):

    operator = db.session.get(Operator, operator_id)

    if not operator:
        return jsonify({
            "status": "error",
            "message": "Operator not found."
        }), 404

    if operator.directory_status != "pending":
        return jsonify({
            "status": "error",
            "message": "Only pending operators can be rejected.",
            "current_status": operator.directory_status
        }), 409

    data = request.get_json(silent=True) or {}
    reason = data.get("reason", "")

    if not isinstance(reason, str):
        return jsonify({
            "status": "error",
            "message": "Reason must be a string."
        }), 400

    reason = reason.strip()

    if not reason:
        return jsonify({
            "status": "error",
            "message": "A rejection reason is required."
        }), 400

    admin_id = int(get_jwt_identity())
    previous_status = operator.directory_status

    try:
        # Update directory status only
        operator.directory_status = "rejected"

        # Save review history
        review = OperatorReview(
            operator_id=operator.id,
            admin_id=admin_id,
            previous_status=previous_status,
            new_status="rejected",
            reason=reason
        )

        # Save admin activity
        activity = ActivityLog(
            admin_id=admin_id,
            action="reject_operator",
            entity_type="operator",
            entity_id=str(operator.id),
            description=(
                f"Rejected operator: {operator.business_name}. "
                f"Reason: {reason}"
            ),
            ip_address=request.remote_addr
        )

        db.session.add(review)
        db.session.add(activity)
        db.session.commit()

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to reject operator."
        }), 500

    return jsonify({
        "status": "success",
        "message": "Operator rejected successfully.",
        "operator": {
            "id": operator.id,
            "business_name": operator.business_name,
            "previous_status": previous_status,
            "directory_status": operator.directory_status,
            "source_status": operator.source_status,
            "rejection_reason": reason
        }
    }), 200



# =====================================================
# SUSPEND OPERATOR
# =====================================================

@admin_bp.post("/operators/<int:operator_id>/suspend")
@admin_required
def suspend_operator(operator_id):

    operator = db.session.get(Operator, operator_id)

    if not operator:
        return jsonify({
            "status": "error",
            "message": "Operator not found."
        }), 404
    
    # Check source account status
    if operator.source_status != "active":
        return jsonify({
            "status": "error",
            "message": "Inactive operators cannot be rejected."
        }), 409

    if operator.directory_status != "approved":
        return jsonify({
            "status": "error",
            "message": "Only approved operators can be suspended.",
            "current_status": operator.directory_status
        }), 409

    data = request.get_json(silent=True) or {}
    reason = data.get("reason", "")

    if not isinstance(reason, str):
        return jsonify({
            "status": "error",
            "message": "Reason must be a string."
        }), 400

    reason = reason.strip()

    if not reason:
        return jsonify({
            "status": "error",
            "message": "A suspension reason is required."
        }), 400

    admin_id = int(get_jwt_identity())
    previous_status = operator.directory_status

    try:
        # Update directory status only
        operator.directory_status = "suspended"

        # Save review history
        review = OperatorReview(
            operator_id=operator.id,
            admin_id=admin_id,
            previous_status=previous_status,
            new_status="suspended",
            reason=reason
        )

        # Save admin activity
        activity = ActivityLog(
            admin_id=admin_id,
            action="suspend_operator",
            entity_type="operator",
            entity_id=str(operator.id),
            description=(
                f"Suspended operator: {operator.business_name}. "
                f"Reason: {reason}"
            ),
            ip_address=request.remote_addr
        )

        db.session.add(review)
        db.session.add(activity)
        db.session.commit()

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to suspend operator."
        }), 500

    return jsonify({
        "status": "success",
        "message": "Operator suspended successfully.",
        "operator": {
            "id": operator.id,
            "business_name": operator.business_name,
            "previous_status": previous_status,
            "directory_status": operator.directory_status,
            "source_status": operator.source_status,
            "suspension_reason": reason
        }
    }), 200


# =====================================================
# RESTORE SUSPENDED OPERATOR
# =====================================================

@admin_bp.post("/operators/<int:operator_id>/restore")
@admin_required
def restore_operator(operator_id):

    operator = db.session.get(Operator, operator_id)

    if not operator:
        return jsonify({
            "status": "error",
            "message": "Operator not found."
        }), 404

    if operator.directory_status != "suspended":
        return jsonify({
            "status": "error",
            "message": "Only suspended operators can be restored.",
            "current_status": operator.directory_status
        }), 409

    data = request.get_json(silent=True) or {}
    reason = data.get("reason", "")

    if not isinstance(reason, str):
        return jsonify({
            "status": "error",
            "message": "Reason must be a string."
        }), 400

    reason = reason.strip()

    if not reason:
        return jsonify({
            "status": "error",
            "message": "A restoration reason is required."
        }), 400

    admin_id = int(get_jwt_identity())
    previous_status = operator.directory_status

    try:
        # Return operator to pending review
        operator.directory_status = "pending"

        # Save review history
        review = OperatorReview(
            operator_id=operator.id,
            admin_id=admin_id,
            previous_status=previous_status,
            new_status="pending",
            reason=reason
        )

        # Save admin activity
        activity = ActivityLog(
            admin_id=admin_id,
            action="restore_operator",
            entity_type="operator",
            entity_id=str(operator.id),
            description=(
                f"Restored operator to pending: "
                f"{operator.business_name}. Reason: {reason}"
            ),
            ip_address=request.remote_addr
        )

        db.session.add(review)
        db.session.add(activity)
        db.session.commit()

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to restore operator."
        }), 500

    return jsonify({
        "status": "success",
        "message": "Operator restored to pending review successfully.",
        "operator": {
            "id": operator.id,
            "business_name": operator.business_name,
            "previous_status": previous_status,
            "directory_status": operator.directory_status,
            "source_status": operator.source_status,
            "restoration_reason": reason
        }
    }), 200

# =====================================================
# GET OPERATOR REVIEW HISTORY
# =====================================================

@admin_bp.get("/operators/<int:operator_id>/reviews")
@admin_required
def get_operator_reviews(operator_id):

    operator = db.session.get(Operator, operator_id)

    if not operator:
        return jsonify({
            "status": "error",
            "message": "Operator not found."
        }), 404

    reviews = (
        OperatorReview.query
        .filter_by(operator_id=operator.id)
        .order_by(OperatorReview.reviewed_at.desc())
        .all()
    )

    review_data = []

    for review in reviews:
        review_data.append({
            "id": review.id,
            "previous_status": review.previous_status,
            "new_status": review.new_status,
            "reason": review.reason,
            "admin": {
                "id": review.admin.id,
                "username": review.admin.username
            } if review.admin else None,
            "reviewed_at": (
                review.reviewed_at.isoformat()
                if review.reviewed_at else None
            )
        })

    return jsonify({
        "status": "success",
        "operator": {
            "id": operator.id,
            "business_name": operator.business_name
        },
        "total_reviews": len(review_data),
        "reviews": review_data
    }), 200


# =====================================================
# GET ADMIN ACTIVITY LOGS
# SEARCH + ACTION FILTER + PAGINATIONs
# =====================================================

@admin_bp.get("/activity-logs")
@admin_required
def get_activity_logs():

    search = request.args.get("search", "").strip()
    action = request.args.get("action", "").strip().lower()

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

    # Base query
    query = ActivityLog.query

    # Filter by action
    if action:
        query = query.filter(
            db.func.lower(ActivityLog.action) == action
        )

    # Search activity information
    if search:
        search_term = f"%{search}%"

        query = query.filter(
            or_(
                ActivityLog.action.ilike(search_term),
                ActivityLog.entity_type.ilike(search_term),
                ActivityLog.entity_id.ilike(search_term),
                ActivityLog.description.ilike(search_term),
                ActivityLog.ip_address.ilike(search_term)
            )
        )

    # Count matching records
    total = query.count()

    total_pages = (total + per_page - 1) // per_page

    # Fetch activity logs
    logs = (
        query
        .order_by(ActivityLog.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    log_data = []

    for log in logs:
        log_data.append({
            "id": log.id,
            "admin": {
                "id": log.admin.id,
                "username": log.admin.username
            } if log.admin else None,
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "description": log.description,
            "ip_address": log.ip_address,
            "created_at": (
                log.created_at.isoformat()
                if log.created_at else None
            )
        })

    return jsonify({
        "status": "success",
        "pagination": {
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages
        },
        "activity_logs": log_data
    }), 200


# =====================================================
# GET ADMIN SYNC LOGS
# SEARCH + STATUS FILTER + PAGINATION
# =====================================================

@admin_bp.get("/sync-logs")
@admin_required
def get_sync_logs():

    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip().lower()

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

   # Validate status
    allowed_statuses = ["success", "failed"]

    if status and status not in allowed_statuses:
        return jsonify({
            "status": "error",
            "message": "Invalid status filter.",
            "allowed_statuses": allowed_statuses
        }), 400

    if status and status not in allowed_statuses:
        return jsonify({
            "status": "error",
            "message": "Invalid status filter."
        }), 400

    # Base query
    query = SyncLog.query

    # Filter by status
    if status:
        query = query.filter(
            db.func.lower(SyncLog.status) == status
        )

    # Search synchronization information
    if search:
        search_term = f"%{search}%"

        query = query.filter(
            or_(
                SyncLog.source_operator_id.ilike(search_term),
                SyncLog.event_type.ilike(search_term),
                SyncLog.message.ilike(search_term)
            )
        )

    total = query.count()
    total_pages = (total + per_page - 1) // per_page

    logs = (
        query
        .order_by(SyncLog.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    log_data = []

    for log in logs:
        log_data.append({
            "id": log.id,
            "source_operator_id": log.source_operator_id,
            "event_type": log.event_type,
            "status": log.status,
            "message": log.message,
            "created_at": (
                log.created_at.isoformat()
                if log.created_at else None
            )
        })

    return jsonify({
        "status": "success",
        "pagination": {
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages
        },
        "sync_logs": log_data
    }), 200
