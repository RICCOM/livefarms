from datetime import date, datetime, timezone
from sqlalchemy import CheckConstraint
from sqlalchemy.orm import relationship
from app.extensions import db


class BoardingRateProposal(db.Model):
    __tablename__ = "boarding_rate_proposals"

    __table_args__ = (
        CheckConstraint(
            "status IN ('proposed', 'accepted', 'declined', 'superseded')",
            name="ck_boarding_rate_proposals_valid_status"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    boarding_id = db.Column(
        db.Integer,
        db.ForeignKey("boardings.id"),
        nullable=False,
        index=True
    )

    proposed_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    monthly_rate = db.Column(db.Numeric(12, 2), nullable=False)
    currency = db.Column(db.String(3), nullable=False, default="KES")

    status = db.Column(
        db.String(20),
        nullable=False,
        default="proposed"
    )

    proposed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    responded_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    responded_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    response_note = db.Column(db.Text, nullable=True)

    boarding = relationship(
        "Boarding",
        back_populates="rate_proposals"
    )

    proposed_by = relationship(
        "User",
        foreign_keys=[proposed_by_id]
    )

    responded_by = relationship(
        "User",
        foreign_keys=[responded_by_id]
    )
