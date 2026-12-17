
from datetime import datetime, timezone

from extensions import db


class Operator(db.Model):
    __tablename__ = "operators"

    id = db.Column(db.Integer, primary_key=True)

    # Chomparoom source identification
    source_operator_id = db.Column(
        db.String(100),
        unique=True,
        nullable=False,
        index=True
    )

    # Public profile
    operator_name = db.Column(db.String(150), nullable=False)
    business_name = db.Column(db.String(200), nullable=False)
    business_location = db.Column(db.String(255), nullable=False)

    public_description = db.Column(db.Text)
    profile_image_url = db.Column(db.String(500))

    # Contact information and privacy
    phone = db.Column(db.String(30))
    email = db.Column(db.String(150))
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

    # Source account status from Chomparoom
    source_status = db.Column(
        db.String(30),
        default="active",
        nullable=False
    )

    # Directory approval controlled by Champarentalroom
    directory_status = db.Column(
        db.String(30),
        default="pending",
        nullable=False,
        index=True
    )

    # Synchronization timestamps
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

    reviews = db.relationship(
        "OperatorReview",
        back_populates="operator",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Operator {self.business_name}>"
