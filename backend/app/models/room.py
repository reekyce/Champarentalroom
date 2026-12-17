
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint

from extensions import db


class Room(db.Model):
    __tablename__ = "rooms"

    __table_args__ = (
        # Prevent duplicate source rooms
        db.UniqueConstraint(
            "source_operator_id",
            "source_room_id",
            name="uq_room_source_operator_room"
        ),

        # Only allow public room statuses
        CheckConstraint(
            "status IN ('Available', 'Occupied')",
            name="check_room_public_status"
        ),

        # Room values must be valid
        CheckConstraint(
            "floor >= 0",
            name="check_room_floor"
        ),

        CheckConstraint(
            "monthly_rent >= 0",
            name="check_room_monthly_rent"
        ),

        CheckConstraint(
            "capacity >= 1",
            name="check_room_capacity"
        ),

        CheckConstraint(
            "source_room_id >= 1",
            name="check_room_source_room_id"
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # ==========================================
    # SOURCE IDENTIFICATION FROM CHAMPAROOM
    # ==========================================

    source_operator_id = db.Column(
        db.String(100),
        nullable=False,
        index=True
    )

    source_room_id = db.Column(
        db.Integer,
        nullable=False
    )

    # ==========================================
    # PUBLIC ROOM INFORMATION
    # ==========================================

    room_number = db.Column(
        db.String(30),
        nullable=False
    )

    room_name = db.Column(
        db.String(100),
        nullable=True
    )

    floor = db.Column(
        db.Integer,
        nullable=False
    )

    monthly_rent = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    capacity = db.Column(
        db.Integer,
        default=1,
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    # ==========================================
    # PUBLIC ROOM STATUS
    # Available or Occupied only
    # ==========================================

    status = db.Column(
        db.String(30),
        nullable=False
    )

    # ==========================================
    # SYNCHRONIZATION TIMESTAMPS
    # ==========================================

    last_synced_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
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
    # REPRESENTATION
    # ==========================================

    def __repr__(self):
        return f"<Room {self.room_number}>"
