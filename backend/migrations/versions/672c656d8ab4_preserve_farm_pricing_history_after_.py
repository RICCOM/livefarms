
"""Preserve farm pricing history after farm deletion

Revision ID: 672c656d8ab4
Revises: 7976e0d93d18
Create Date: 2026-12-24 12:34:04.178429

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "672c656d8ab4"
down_revision = "7976e0d93d18"
branch_labels = None
depends_on = None


OLD_FARM_FK = "farm_rate_history_farm_id_fkey"
NEW_FARM_FK = "fk_farm_rate_history_farm_id_farms"


def upgrade():
    # 1. Add snapshot columns as nullable temporarily.
    with op.batch_alter_table("farm_rate_history") as batch_op:
        batch_op.add_column(
            sa.Column("original_farm_id", sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("farm_name_snapshot", sa.String(150), nullable=True)
        )

    # 2. Backfill existing history using the original farm records.
    op.execute(
        sa.text("""
            UPDATE farm_rate_history AS history
            SET
                original_farm_id = history.farm_id,
                farm_name_snapshot = farms.name
            FROM farms
            WHERE farms.id = history.farm_id
        """)
    )

    # 3. Make historical identity fields mandatory.
    with op.batch_alter_table("farm_rate_history") as batch_op:
        batch_op.alter_column(
            "original_farm_id",
            existing_type=sa.Integer(),
            nullable=False,
        )
        batch_op.alter_column(
            "farm_name_snapshot",
            existing_type=sa.String(150),
            nullable=False,
        )

    # 4. Replace the existing farm foreign key.
    with op.batch_alter_table("farm_rate_history") as batch_op:
        batch_op.alter_column(
            "farm_id",
            existing_type=sa.Integer(),
            nullable=True,
        )

        batch_op.drop_constraint(
            OLD_FARM_FK,
            type_="foreignkey",
        )

        batch_op.create_foreign_key(
            NEW_FARM_FK,
            "farms",
            ["farm_id"],
            ["id"],
            ondelete="SET NULL",
        )

        # 5. Index the permanent original farm identifier.
        batch_op.create_index(
            "ix_farm_rate_history_original_farm_id",
            ["original_farm_id"],
            unique=False,
        )


def downgrade():
    # Refuse to downgrade if a farm has already been deleted.
    # Restoring a non-nullable farm_id would otherwise require
    # discarding or falsifying historical information.
    bind = op.get_bind()

    deleted_farm_history_exists = bind.execute(
        sa.text("""
            SELECT EXISTS (
                SELECT 1
                FROM farm_rate_history
                WHERE farm_id IS NULL
            )
        """)
    ).scalar()

    if deleted_farm_history_exists:
        raise RuntimeError(
            "Cannot downgrade: farm rate history contains records "
            "whose original farms have been deleted. "
            "Downgrade would compromise audit-history retention."
        )

    # Restore the original foreign key behavior.
    with op.batch_alter_table("farm_rate_history") as batch_op:
        batch_op.drop_constraint(
            NEW_FARM_FK,
            type_="foreignkey",
        )

        batch_op.create_foreign_key(
            OLD_FARM_FK,
            "farms",
            ["farm_id"],
            ["id"],
        )

        batch_op.alter_column(
            "farm_id",
            existing_type=sa.Integer(),
            nullable=False,
        )

        batch_op.drop_index(
            "ix_farm_rate_history_original_farm_id"
        )

        batch_op.drop_column("farm_name_snapshot")
        batch_op.drop_column("original_farm_id")
