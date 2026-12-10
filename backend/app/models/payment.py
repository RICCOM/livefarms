
from datetime import datetime, timezone

from sqlalchemy.orm import relationship

from app.extensions import db


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # User making the payment
    payer_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    # A payment belongs to either a boarding or an investment contribution
    boarding_id = db.Column(
        db.Integer,
        db.ForeignKey("boardings.id"),
        nullable=True,
        index=True
    )

    participation_id = db.Column(
        db.Integer,
        db.ForeignKey("investment_participations.id"),
        nullable=True,
        index=True
    )

    # Payment amount
    amount = db.Column(
        db.Numeric(14, 2),
        nullable=False
    )

    currency = db.Column(
        db.String(3),
        nullable=False,
        default="KES"
    )

    # Payment method and provider
    payment_method = db.Column(
        db.String(30),
        nullable=False,
        default="mpesa"
    )

    provider = db.Column(
        db.String(50),
        nullable=False,
        default="manual"
    )

    # Internal payment description
    description = db.Column(
        db.String(255),
        nullable=True
    )

    # Transaction status
    status = db.Column(
        db.String(30),
        nullable=False,
        default="pending"
    )

    # M-Pesa / external payment provider references
    provider_transaction_id = db.Column(
        db.String(100),
        unique=True,
        nullable=True
    )

    provider_checkout_id = db.Column(
        db.String(150),
        unique=True,
        nullable=True
    )

    provider_merchant_request_id = db.Column(
        db.String(150),
        nullable=True
    )

    payer_phone_number = db.Column(
        db.String(30),
        nullable=True
    )

    provider_response_code = db.Column(
        db.String(50),
        nullable=True
    )

    provider_response_description = db.Column(
        db.Text,
        nullable=True
    )

    # Payment timestamps
    paid_at = db.Column(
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
    payer = relationship(
        "User",
        foreign_keys=[payer_id]
    )

    boarding = relationship(
        "Boarding"
    )

    participation = relationship(
        "InvestmentParticipation"
    )

    __table_args__ = (
        db.CheckConstraint(
            "amount > 0",
            name="ck_payment_amount_positive"
        ),
        db.CheckConstraint(
            "(boarding_id IS NOT NULL AND participation_id IS NULL) "
            "OR "
            "(boarding_id IS NULL AND participation_id IS NOT NULL)",
            name="ck_payment_exactly_one_payment_target"
        ),
    )

    def __repr__(self):
        return (
            f"<Payment id={self.id} "
            f"amount={self.amount} "
            f"status={self.status}>"
        )
