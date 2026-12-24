from datetime import datetime, timezone

from sqlalchemy.orm import relationship

from app.extensions import db


class FarmRateHistory(db.Model):
    __tablename__ = "farm_rate_history"

    id = db.Column(db.Integer, primary_key=True)

    farm_id = db.Column(
        db.Integer,
        db.ForeignKey("farms.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    original_farm_id = db.Column(
        db.Integer,
        nullable=False,
        index=True,
    )

    farm_name_snapshot = db.Column(
        db.String(150),
        nullable=False,
    )

    previous_rate = db.Column(
        db.Numeric(12, 2),
        nullable=True
    )

    new_rate = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    currency = db.Column(
        db.String(3),
        nullable=False,
        default="KES"
    )

    changed_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    change_reason = db.Column(
        db.String(255),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    farm = relationship(
        "Farm",
        back_populates="rate_history"
    )

    changed_by = relationship(
        "User",
        foreign_keys=[changed_by_id],
        back_populates="created_farm_rate_changes"
    )

    def __repr__(self):
        return f"<FarmRateHistory farm_id={self.farm_id} new_rate={self.new_rate}>"