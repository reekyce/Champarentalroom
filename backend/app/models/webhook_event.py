
from datetime import datetime, timezone

from extensions import db


class WebhookEvent(db.Model):
    __tablename__ = "webhook_events"

    id = db.Column(db.Integer, primary_key=True)

    event_id = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    event_type = db.Column(
        db.String(50),
        nullable=False
    )

    payload_hash = db.Column(
        db.String(64),
        nullable=False
    )

    status = db.Column(
        db.String(30),
        default="received",
        nullable=False
    )

    received_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    processed_at = db.Column(
        db.DateTime(timezone=True)
    )

    def __repr__(self):
        return f"<WebhookEvent {self.event_id}>"
