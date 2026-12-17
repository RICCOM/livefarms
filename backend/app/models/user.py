
from datetime import datetime, timezone

# from sqlalchemy import String, DateTime

from sqlalchemy.orm import relationship

from werkzeug.security import generate_password_hash, check_password_hash


from app.extensions import db

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)

    email = db.Column(
        db.String(255),
        unique=True,
        nullable=False,
        index=True
    )

    phone_number = db.Column(
        db.String(30),
        unique=True,
        nullable=False
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.String(30),
        nullable=False,
        default="farmer"
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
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
    animals = relationship(
        "Animal",
        back_populates="owner",
        lazy="select"
    )

    farms = relationship(
        "Farm",
        back_populates="owner",
        lazy="select"
    )
    farm_manager_assignments = relationship(
        "FarmManagerAssignment",
        foreign_keys="FarmManagerAssignment.user_id",
        back_populates="manager",
        lazy="select"
    )

    created_farm_manager_assignments = relationship(
        "FarmManagerAssignment",
        foreign_keys="FarmManagerAssignment.assigned_by_id",
        back_populates="assigned_by",
        lazy="select"
    )
    created_farm_rate_changes = relationship(
        "FarmRateHistory",
        foreign_keys="FarmRateHistory.changed_by_id",
        back_populates="changed_by",
        lazy="select"
    )
    def set_password(self, password):
        """Hash and store a user's password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify a password against the stored hash."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.email}>"
