"""Add boarding lifecycle audit fields and animal care records

Revision ID: 1c63677fa48f
Revises: 9d1975cb9b58
Create Date: 2026-12-15 09:52:32.915749

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "1c63677fa48f"
down_revision = "9d1975cb9b58"
branch_labels = None
depends_on = None


def upgrade():
    # Create animal care records table.
    op.create_table(
        "animal_care_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("animal_id", sa.Integer(), nullable=False),
        sa.Column("farm_id", sa.Integer(), nullable=False),
        sa.Column("boarding_id", sa.Integer(), nullable=False),
        sa.Column("recorded_by_id", sa.Integer(), nullable=False),
        sa.Column("record_type", sa.String(length=50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["animal_id"], ["animals.id"]
        ),
        sa.ForeignKeyConstraint(
            ["boarding_id"], ["boardings.id"]
        ),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"]
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_id"], ["users.id"]
        ),
        sa.PrimaryKeyConstraint("id")
    )

    # Create animal care record indexes.
    with op.batch_alter_table("animal_care_records") as batch_op:
        batch_op.create_index(
            batch_op.f("ix_animal_care_records_animal_id"),
            ["animal_id"],
            unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_animal_care_records_boarding_id"),
            ["boarding_id"],
            unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_animal_care_records_farm_id"),
            ["farm_id"],
            unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_animal_care_records_recorded_by_id"),
            ["recorded_by_id"],
            unique=False
        )

    # Add boarding lifecycle audit fields.
    with op.batch_alter_table("boardings") as batch_op:
        batch_op.add_column(
            sa.Column("requested_by_id", sa.Integer(), nullable=False)
        )
        batch_op.add_column(
            sa.Column("approved_by_id", sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column("rejected_by_id", sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("rejected_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column("rejection_reason", sa.Text(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("activated_by_id", sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("activated_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column("completed_by_id", sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column("cancelled_by_id", sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column("cancellation_reason", sa.Text(), nullable=True)
        )

        # Index for boarding requester.
        batch_op.create_index(
            batch_op.f("ix_boardings_requested_by_id"),
            ["requested_by_id"],
            unique=False
        )

        # Named foreign keys for lifecycle actors.
        batch_op.create_foreign_key(
            "fk_boardings_requested_by_users",
            "users",
            ["requested_by_id"],
            ["id"]
        )
        batch_op.create_foreign_key(
            "fk_boardings_approved_by_users",
            "users",
            ["approved_by_id"],
            ["id"]
        )
        batch_op.create_foreign_key(
            "fk_boardings_rejected_by_users",
            "users",
            ["rejected_by_id"],
            ["id"]
        )
        batch_op.create_foreign_key(
            "fk_boardings_activated_by_users",
            "users",
            ["activated_by_id"],
            ["id"]
        )
        batch_op.create_foreign_key(
            "fk_boardings_completed_by_users",
            "users",
            ["completed_by_id"],
            ["id"]
        )
        batch_op.create_foreign_key(
            "fk_boardings_cancelled_by_users",
            "users",
            ["cancelled_by_id"],
            ["id"]
        )

    # Validate boarding lifecycle status values.
    op.create_check_constraint(
        "ck_boardings_valid_status",
        "boardings",
        "status IN ('pending', 'approved', 'active', "
        "'completed', 'rejected', 'cancelled')"
    )

    # Validate boarding date range.
    op.create_check_constraint(
        "ck_boardings_valid_dates",
        "boardings",
        "end_date IS NULL OR end_date >= start_date"
    )


def downgrade():
    # Remove boarding check constraints first.
    op.drop_constraint(
        "ck_boardings_valid_dates",
        "boardings",
        type_="check"
    )
    op.drop_constraint(
        "ck_boardings_valid_status",
        "boardings",
        type_="check"
    )

    # Remove boarding lifecycle audit fields.
    with op.batch_alter_table("boardings") as batch_op:
        batch_op.drop_constraint(
            "fk_boardings_cancelled_by_users",
            type_="foreignkey"
        )
        batch_op.drop_constraint(
            "fk_boardings_completed_by_users",
            type_="foreignkey"
        )
        batch_op.drop_constraint(
            "fk_boardings_activated_by_users",
            type_="foreignkey"
        )
        batch_op.drop_constraint(
            "fk_boardings_rejected_by_users",
            type_="foreignkey"
        )
        batch_op.drop_constraint(
            "fk_boardings_approved_by_users",
            type_="foreignkey"
        )
        batch_op.drop_constraint(
            "fk_boardings_requested_by_users",
            type_="foreignkey"
        )

        batch_op.drop_index(
            batch_op.f("ix_boardings_requested_by_id")
        )

        batch_op.drop_column("cancellation_reason")
        batch_op.drop_column("cancelled_at")
        batch_op.drop_column("cancelled_by_id")
        batch_op.drop_column("completed_at")
        batch_op.drop_column("completed_by_id")
        batch_op.drop_column("activated_at")
        batch_op.drop_column("activated_by_id")
        batch_op.drop_column("rejection_reason")
        batch_op.drop_column("rejected_at")
        batch_op.drop_column("rejected_by_id")
        batch_op.drop_column("approved_at")
        batch_op.drop_column("approved_by_id")
        batch_op.drop_column("requested_by_id")

    # Remove animal care record indexes and table.
    with op.batch_alter_table("animal_care_records") as batch_op:
        batch_op.drop_index(
            batch_op.f("ix_animal_care_records_recorded_by_id")
        )
        batch_op.drop_index(
            batch_op.f("ix_animal_care_records_farm_id")
        )
        batch_op.drop_index(
            batch_op.f("ix_animal_care_records_boarding_id")
        )
        batch_op.drop_index(
            batch_op.f("ix_animal_care_records_animal_id")
        )

    op.drop_table("animal_care_records")
