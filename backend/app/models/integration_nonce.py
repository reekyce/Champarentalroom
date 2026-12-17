
from datetime import datetime, timezone

from extensions import db


class IntegrationNonce(db.Model):
    __tablename__ = "integration_nonces"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    nonce = db.Column(
        db.String(128),
        unique=True,
        nullable=False,
        index=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )

    def __repr__(self):
        return f"<IntegrationNonce {self.id}>"
