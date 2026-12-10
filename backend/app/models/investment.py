
from datetime import datetime, timezone

from sqlalchemy.orm import relationship

from app.extensions import db


class Investment(db.Model):
    __tablename__ = "investments"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # User who created the investment opportunity
    created_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    # Optional association with a farm or animal
    farm_id = db.Column(
        db.Integer,
        db.ForeignKey("farms.id"),
        nullable=True,
        index=True
    )

    animal_id = db.Column(
        db.Integer,
        db.ForeignKey("animals.id"),
        nullable=True,
        index=True
    )

    title = db.Column(
        db.String(200),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=False
    )

    investment_type = db.Column(
        db.String(50),
        nullable=False
    )

    # Funding information
    target_amount = db.Column(
        db.Numeric(14, 2),
        nullable=False
    )

    minimum_contribution = db.Column(
        db.Numeric(14, 2),
        nullable=False
    )

    maximum_contribution = db.Column(
        db.Numeric(14, 2),
        nullable=True
    )

    currency = db.Column(
        db.String(3),
        nullable=False,
        default="KES"
    )

    # Opportunity availability
    opening_date = db.Column(
        db.Date,
        nullable=True
    )

    closing_date = db.Column(
        db.Date,
        nullable=True
    )

    status = db.Column(
        db.String(30),
        nullable=False,
        default="draft"
    )

    # Additional information
    terms_and_conditions = db.Column(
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
    creator = relationship(
        "User",
        foreign_keys=[created_by_id]
    )

    farm = relationship("Farm")

    animal = relationship("Animal")

    participations = relationship(
        "InvestmentParticipation",
        back_populates="investment",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        db.CheckConstraint(
            "target_amount > 0",
            name="ck_investment_target_positive"
        ),
        db.CheckConstraint(
            "minimum_contribution > 0",
            name="ck_investment_minimum_positive"
        ),
        db.CheckConstraint(
            "maximum_contribution IS NULL OR "
            "maximum_contribution >= minimum_contribution",
            name="ck_investment_maximum_valid"
        ),
        db.CheckConstraint(
            "closing_date IS NULL OR opening_date IS NULL "
            "OR closing_date >= opening_date",
            name="ck_investment_dates_valid"
        ),
    )

    def __repr__(self):
        return f"<Investment {self.title}>"


class InvestmentParticipation(db.Model):
    __tablename__ = "investment_participations"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    investment_id = db.Column(
        db.Integer,
        db.ForeignKey("investments.id"),
        nullable=False,
        index=True
    )

    investor_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    amount = db.Column(
        db.Numeric(14, 2),
        nullable=False
    )

    status = db.Column(
        db.String(30),
        nullable=False,
        default="pending"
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
    investment = relationship(
        "Investment",
        back_populates="participations"
    )

    investor = relationship("User")

    __table_args__ = (
        db.CheckConstraint(
            "amount > 0",
            name="ck_participation_amount_positive"
        ),
    )

    def __repr__(self):
        return (
            f"<InvestmentParticipation "
            f"investment_id={self.investment_id} "
            f"investor_id={self.investor_id}>"
        )
