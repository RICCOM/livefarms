
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint
from sqlalchemy.orm import relationship

from app.extensions import db


class Boarding(db.Model):
    __tablename__ = "boardings"

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'approved', 'active', "
            "'completed', 'rejected', 'cancelled')",
            name="ck_boardings_valid_status"
        ),
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_boardings_valid_dates"
        ),
    )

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

    # Farmer who submitted the boarding request
    requested_by_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "users.id",
            name="fk_boardings_requested_by_users"
        ),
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
        nullable=True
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

    # Approval audit information
    approved_by_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "users.id",
            name="fk_boardings_approved_by_users"
        ),
        nullable=True
    )

    approved_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    # Rejection audit information
    rejected_by_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "users.id",
            name="fk_boardings_rejected_by_users"
        ),
        nullable=True
    )

    rejected_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    rejection_reason = db.Column(
        db.Text,
        nullable=True
    )

    # Animal arrival / activation information
    activated_by_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "users.id",
            name="fk_boardings_activated_by_users"
        ),
        nullable=True
    )

    activated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    # Hosting completion information
    completed_by_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "users.id",
            name="fk_boardings_completed_by_users"
        ),
        nullable=True
    )

    completed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    # Cancellation audit information
    cancelled_by_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "users.id",
            name="fk_boardings_cancelled_by_users"
        ),
        nullable=True
    )

    cancelled_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    cancellation_reason = db.Column(
        db.Text,
        nullable=True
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

    requested_by = relationship(
        "User",
        foreign_keys=[requested_by_id]
    )

    approved_by = relationship(
        "User",
        foreign_keys=[approved_by_id]
    )

    rejected_by = relationship(
        "User",
        foreign_keys=[rejected_by_id]
    )

    activated_by = relationship(
        "User",
        foreign_keys=[activated_by_id]
    )

    completed_by = relationship(
        "User",
        foreign_keys=[completed_by_id]
    )

    cancelled_by = relationship(
        "User",
        foreign_keys=[cancelled_by_id]
    )

    care_records = relationship(
        "AnimalCareRecord",
        back_populates="boarding",
        lazy="select"
    )
    rate_proposals = relationship(
        "BoardingRateProposal",
        back_populates="boarding",
        lazy="select",
        order_by="BoardingRateProposal.proposed_at.desc()",
        cascade="all, delete-orphan",
    )


    def __repr__(self):
        return (
            f"<Boarding animal_id={self.animal_id} "
            f"farm_id={self.farm_id} "
            f"status={self.status}>"
        )
