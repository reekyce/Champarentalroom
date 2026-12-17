
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint

from extensions import db


class OperatorReview(db.Model):
    __tablename__ = "operator_reviews"

    __table_args__ = (
        CheckConstraint(
            "new_status IN "
            "('pending', 'approved', 'rejected', 'suspended')",
            name="check_operator_review_new_status"
        ),
        CheckConstraint(
            "previous_status IS NULL OR previous_status IN "
            "('pending', 'approved', 'rejected', 'suspended')",
            name="check_operator_review_previous_status"
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    operator_id = db.Column(
        db.Integer,
        db.ForeignKey("operators.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    admin_id = db.Column(
        db.Integer,
        db.ForeignKey("admins.id", ondelete="SET NULL"),
        nullable=True
    )

    previous_status = db.Column(
        db.String(30)
    )

    new_status = db.Column(
        db.String(30),
        nullable=False
    )

    reason = db.Column(
        db.Text
    )

    reviewed_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    operator = db.relationship(
        "Operator",
        back_populates="reviews"
    )

    admin = db.relationship("Admin")

    def __repr__(self):
        return f"<OperatorReview {self.id}>"
