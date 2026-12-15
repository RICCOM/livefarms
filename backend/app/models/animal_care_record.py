
from datetime import datetime, timezone

from sqlalchemy.orm import relationship

from app.extensions import db


class AnimalCareRecord(db.Model):
    __tablename__ = "animal_care_records"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Animal receiving care
    animal_id = db.Column(
        db.Integer,
        db.ForeignKey("animals.id"),
        nullable=False,
        index=True
    )

    # Farm where the care was provided
    farm_id = db.Column(
        db.Integer,
        db.ForeignKey("farms.id"),
        nullable=False,
        index=True
    )

    # Boarding period associated with this care record
    boarding_id = db.Column(
        db.Integer,
        db.ForeignKey("boardings.id"),
        nullable=False,
        index=True
    )

    # Farm manager who recorded the care
    recorded_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    record_type = db.Column(
        db.String(50),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=False
    )

    recorded_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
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
        back_populates="care_records"
    )

    farm = relationship(
        "Farm",
        back_populates="care_records"
    )

    boarding = relationship(
        "Boarding",
        back_populates="care_records"
    )

    recorded_by = relationship(
        "User",
        foreign_keys=[recorded_by_id]
    )

    def __repr__(self):
        return (
            f"<AnimalCareRecord animal_id={self.animal_id} "
            f"type={self.record_type}>"
        )
