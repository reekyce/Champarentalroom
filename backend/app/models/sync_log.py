
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint

from extensions import db


class SyncLog(db.Model):
    __tablename__ = "sync_logs"

    __table_args__ = (
        CheckConstraint(
            "event_type IN ('operator.upsert', 'rooms.sync')",
            name="check_sync_log_event_type"
        ),

        CheckConstraint(
            "status IN ('success', 'failed')",
            name="check_sync_log_status"
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # ==========================================
    # SOURCE OPERATOR IDENTIFICATION
    # ==========================================

    source_operator_id = db.Column(
        db.String(100),
        index=True
    )

    # ==========================================
    # SYNCHRONIZATION INFORMATION
    # ==========================================

    event_type = db.Column(
        db.String(50),
        nullable=False
    )

    status = db.Column(
        db.String(30),
        nullable=False
    )

    message = db.Column(
        db.Text
    )

    # ==========================================
    # TIMESTAMP
    # ==========================================

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )

    # ==========================================
    # REPRESENTATION
    # ==========================================

    def __repr__(self):
        return f"<SyncLog {self.id}>"
