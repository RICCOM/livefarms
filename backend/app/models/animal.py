
from datetime import datetime, timezone

from sqlalchemy.orm import relationship

from app.extensions import db


class Animal(db.Model):
    __tablename__ = "animals"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # The farmer who owns this animal
    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    # Unique livestock identification
    tag_number = db.Column(
        db.String(100),
        unique=True,
        nullable=False,
        index=True
    )

    name = db.Column(
        db.String(100),
        nullable=True
    )

    species = db.Column(
        db.String(50),
        nullable=False
    )

    breed = db.Column(
        db.String(100),
        nullable=True
    )

    gender = db.Column(
        db.String(20),
        nullable=False
    )

    date_of_birth = db.Column(
        db.Date,
        nullable=True
    )

    weight_kg = db.Column(
        db.Numeric(10, 2),
        nullable=True
    )

    health_status = db.Column(
        db.String(50),
        nullable=False,
        default="unknown"
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    # Registration and management status
    status = db.Column(
        db.String(30),
        nullable=False,
        default="registered"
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
        back_populates="animals"
    )

    boarding_records = relationship(
        "Boarding",
        back_populates="animal"
    )
    care_records = relationship(
    "AnimalCareRecord",
    back_populates="animal",
    lazy="select"
    )

    def __repr__(self):
        return f"<Animal {self.tag_number}>"
