
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint

from extensions import db


class Operator(db.Model):
    __tablename__ = "operators"

    __table_args__ = (
        CheckConstraint(
            "source_status IN ('active', 'inactive', 'suspended')",
            name="check_operator_source_status"
        ),
        CheckConstraint(
            "directory_status IN ('pending', 'approved', 'rejected', 'suspended')",
            name="check_operator_directory_status"
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # ==========================================
    # CHAMPAROOM SOURCE IDENTIFICATION
    # ==========================================

    source_operator_id = db.Column(
        db.String(100),
        unique=True,
        nullable=False,
        index=True
    )

    # ==========================================
    # PUBLIC BUSINESS PROFILE
    # ==========================================

    operator_name = db.Column(
        db.String(150),
        nullable=False
    )

    business_name = db.Column(
        db.String(200),
        nullable=False
    )

    business_location = db.Column(
        db.String(255),
        nullable=False
    )

    public_description = db.Column(db.Text)

    profile_image_url = db.Column(
        db.String(500)
    )

    # ==========================================
    # CONTACT INFORMATION
    # ==========================================

    phone = db.Column(
        db.String(30)
    )

    email = db.Column(
        db.String(150)
    )

    # ==========================================
    # DIRECTORY PUBLICATION CONSENT
    # CONTROLLED BY CHAMPAROOM OPERATOR
    # ==========================================

    directory_enabled = db.Column(
        db.Boolean,
        default=False,
        nullable=False,
        index=True
    )

    phone_visible = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    email_visible = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    show_available_rooms = db.Column(
        db.Boolean,
        default=True,
        nullable=False
    )

    show_occupied_rooms = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    # ==========================================
    # SOURCE ACCOUNT STATUS
    # SYNCHRONIZED FROM CHAMPAROOM
    # ==========================================

    source_status = db.Column(
        db.String(30),
        default="active",
        nullable=False
    )

    # ==========================================
    # DIRECTORY APPROVAL STATUS
    # CONTROLLED BY CHAMPARENTALROOM ADMIN
    # ==========================================

    directory_status = db.Column(
        db.String(30),
        default="pending",
        nullable=False,
        index=True
    )

    # ==========================================
    # SYNCHRONIZATION TIMESTAMPS
    # ==========================================

    last_synced_at = db.Column(
        db.DateTime(timezone=True)
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # ==========================================
    # RELATIONSHIPS
    # ==========================================

    reviews = db.relationship(
        "OperatorReview",
        back_populates="operator",
        cascade="all, delete-orphan"
    )

    # ==========================================
    # REPRESENTATION
    # ==========================================

    def __repr__(self):
        return f"<Operator {self.business_name}>"
