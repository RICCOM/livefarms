
from datetime import datetime, timezone
from sqlalchemy.orm import relationship

from app.extensions import db


class Farm(db.Model):
    __tablename__ = "farms"

    id = db.Column(db.Integer, primary_key=True)

    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    name = db.Column(
        db.String(150),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    county = db.Column(
        db.String(100),
        nullable=False
    )

    town = db.Column(
        db.String(100),
        nullable=True
    )

    physical_address = db.Column(
        db.String(255),
        nullable=True
    )

    capacity = db.Column(
        db.Integer,
        nullable=False
    )

    available_capacity = db.Column(
        db.Integer,
        nullable=False
    )

    facilities = db.Column(
        db.Text,
        nullable=True
    )

    status = db.Column(
        db.String(30),
        nullable=False,
        default="pending"
    )
    monthly_rate = db.Column(
        db.Numeric(12, 2),
        nullable=True
    )

    currency = db.Column(
        db.String(3),
        nullable=False,
        default="KES"
    )

    rate_last_reviewed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    rate_updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    owner = relationship(
        "User",
        back_populates="farms"
    )

    boarding_records = relationship(
        "Boarding",
        back_populates="farm"
    )
    manager_assignments = relationship(
        "FarmManagerAssignment",
        back_populates="farm",
        lazy="select"
    )
    care_records = relationship(
        "AnimalCareRecord",
        back_populates="farm",
        lazy="select",
    )

    rate_history = relationship(
        "FarmRateHistory",
        back_populates="farm",
        lazy="select",
        order_by="FarmRateHistory.created_at.desc()",
        passive_deletes=True,
    )

    def __repr__(self):
        return f"<Farm {self.name}>"
