
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, Index, text
from sqlalchemy.orm import relationship


from app.extensions import db


class FarmManagerAssignment(db.Model):
    __tablename__ = "farm_manager_assignments"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    farm_id = db.Column(
        db.Integer,
        db.ForeignKey("farms.id"),
        nullable=False,
        index=True
    )

    assigned_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    assigned_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    revoked_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    status = db.Column(
        db.String(30),
        nullable=False,
        default="active"
    )

    manager = relationship(
        "User",
        foreign_keys=[user_id],
        back_populates="farm_manager_assignments"
    )

    farm = relationship(
        "Farm",
        back_populates="manager_assignments"
    )

    assigned_by = relationship(
        "User",
        foreign_keys=[assigned_by_id],
        back_populates="created_farm_manager_assignments"
    )

    __table_args__ = (
    CheckConstraint(
        "status IN ('active', 'revoked')",
        name="ck_farm_manager_assignment_status"
    ),
    CheckConstraint(
        "(status = 'active' AND revoked_at IS NULL) OR "
        "(status = 'revoked' AND revoked_at IS NOT NULL)",
        name="ck_farm_manager_assignment_revocation"
    ),
    Index(
        "uq_active_farm_manager_assignment",
        "user_id",
        "farm_id",
        unique=True,
        postgresql_where=text("status = 'active'"),
        sqlite_where=text("status = 'active'")
    ),
)

    def __repr__(self):
        return (
            f"<FarmManagerAssignment "
            f"user_id={self.user_id} "
            f"farm_id={self.farm_id} "
            f"status={self.status}>"
        )
