
from datetime import datetime, timezone

from sqlalchemy.orm import relationship

from app.extensions import db


class Boarding(db.Model):
    __tablename__ = "boardings"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Animal being hosted
    animal_id = db.Column(
        db.Integer,
        db.ForeignKey("animals.id"),
        nullable=False,
        index=True
    )

    # Farm hosting the animal
    farm_id = db.Column(
        db.Integer,
        db.ForeignKey("farms.id"),
        nullable=False,
        index=True
    )

    # Boarding agreement dates
    start_date = db.Column(
        db.Date,
        nullable=False
    )

    end_date = db.Column(
        db.Date,
        nullable=True
    )

    # Agreed recurring boarding charge
    agreed_monthly_rate = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    currency = db.Column(
        db.String(3),
        nullable=False,
        default="KES"
    )

    billing_cycle = db.Column(
        db.String(20),
        nullable=False,
        default="monthly"
    )

    # Boarding lifecycle
    status = db.Column(
        db.String(30),
        nullable=False,
        default="pending"
    )

    notes = db.Column(
        db.Text,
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
    animal = relationship(
        "Animal",
        back_populates="boarding_records"
    )

    farm = relationship(
        "Farm",
        back_populates="boarding_records"
    )

    def __repr__(self):
        return (
            f"<Boarding animal_id={self.animal_id} "
            f"farm_id={self.farm_id} "
            f"status={self.status}>"
        )
