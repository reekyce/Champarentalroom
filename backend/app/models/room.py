
from datetime import datetime, timezone

from extensions import db


class Room(db.Model):
    __tablename__ = "rooms"

    __table_args__ = (
        db.UniqueConstraint(
            "source_operator_id",
            "source_room_id",
            name="uq_room_source_operator_room"
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Source identification from Champaroom
    source_operator_id = db.Column(
        db.String(100),
        nullable=False,
        index=True
    )

    source_room_id = db.Column(
        db.Integer,
        nullable=False
    )

    # Public room information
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

    # Public room status: Available or Occupied
    status = db.Column(
        db.String(30),
        nullable=False
    )

    # Synchronization timestamps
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

    def __repr__(self):
        return f"<Room {self.room_number}>"
