
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint

from extensions import db


class WebhookEvent(db.Model):
    __tablename__ = "webhook_events"

    __table_args__ = (
        CheckConstraint(
            "event_type IN ('operator.upsert', 'rooms.sync')",
            name="check_webhook_event_type"
        ),

        CheckConstraint(
            "status IN ('received', 'processing', 'processed', 'failed')",
            name="check_webhook_event_status"
        ),

        CheckConstraint(
            "length(payload_hash) = 64",
            name="check_webhook_payload_hash"
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # ==========================================
    # UNIQUE EVENT IDENTIFICATION
    # ==========================================

    event_id = db.Column(
        db.String(150),
        unique=True,
        nullable=False,
        index=True
    )

    # ==========================================
    # EVENT INFORMATION
    # ==========================================

    event_type = db.Column(
        db.String(50),
        nullable=False
    )

    payload_hash = db.Column(
        db.String(64),
        nullable=False
    )

    # ==========================================
    # PROCESSING STATUS
    # ==========================================

    status = db.Column(
        db.String(30),
        default="received",
        nullable=False,
        index=True
    )

    # ==========================================
    # TIMESTAMPS
    # ==========================================

    received_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    processed_at = db.Column(
        db.DateTime(timezone=True)
    )

    # ==========================================
    # REPRESENTATION
    # ==========================================

    def __repr__(self):
        return f"<WebhookEvent {self.event_id}>"
