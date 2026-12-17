
from datetime import datetime, timezone

from extensions import db


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    admin_id = db.Column(
        db.Integer,
        db.ForeignKey("admins.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    action = db.Column(
        db.String(100),
        nullable=False
    )

    entity_type = db.Column(
        db.String(50)
    )

    entity_id = db.Column(
        db.String(100)
    )

    description = db.Column(
        db.Text
    )

    ip_address = db.Column(
        db.String(45)
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )

    admin = db.relationship("Admin")

    def __repr__(self):
        return f"<ActivityLog {self.id}>"
