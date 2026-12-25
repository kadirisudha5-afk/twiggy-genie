"""Add confirmations table and additional columns on users, dishes, carts, and orders.

Revision ID: 0002_confirmations_and_fields
Revises: 0001_initial_schema
Create Date: 2026-12-23
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002_confirmations_and_fields"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("phone", sa.String(length=32), nullable=True))

    with op.batch_alter_table("dishes") as batch_op:
        batch_op.add_column(sa.Column("description", sa.String(length=500), nullable=True))
        batch_op.add_column(
            sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.true())
        )
        batch_op.alter_column("allergens", existing_type=sa.JSON(), nullable=True)
    op.create_index("ix_dishes_is_available", "dishes", ["is_available"])

    with op.batch_alter_table("carts") as batch_op:
        batch_op.add_column(
            sa.Column("status", sa.String(length=20), nullable=False, server_default="active")
        )
        batch_op.add_column(
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("CURRENT_TIMESTAMP"),
            )
        )

    with op.batch_alter_table("orders") as batch_op:
        batch_op.add_column(sa.Column("order_number", sa.String(length=32), nullable=True))
        batch_op.add_column(sa.Column("confirmation_id", sa.String(length=64), nullable=True))
    op.execute("UPDATE orders SET order_number = 'TWG-' || substr(id, 1, 8) WHERE order_number IS NULL")
    with op.batch_alter_table("orders") as batch_op:
        batch_op.alter_column("order_number", existing_type=sa.String(length=32), nullable=False)
        batch_op.create_unique_constraint("uq_orders_confirmation_id", ["confirmation_id"])
    op.create_index("ix_orders_order_number", "orders", ["order_number"], unique=True)

    op.create_table(
        "confirmations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("confirmation_id", sa.String(length=64), nullable=False),
        sa.Column(
            "user_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "cart_id",
            sa.String(length=36),
            sa.ForeignKey("carts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "restaurant_id",
            sa.String(length=16),
            sa.ForeignKey("restaurants.id"),
            nullable=False,
        ),
        sa.Column("cart_snapshot", sa.JSON(), nullable=False),
        sa.Column("total_amount", sa.Float(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_confirmations_confirmation_id", "confirmations", ["confirmation_id"], unique=True)
    op.create_index("ix_confirmations_user_id", "confirmations", ["user_id"])
    op.create_index("ix_confirmations_cart_id", "confirmations", ["cart_id"])


def downgrade() -> None:
    op.drop_index("ix_confirmations_cart_id", table_name="confirmations")
    op.drop_index("ix_confirmations_user_id", table_name="confirmations")
    op.drop_index("ix_confirmations_confirmation_id", table_name="confirmations")
    op.drop_table("confirmations")

    op.drop_index("ix_orders_order_number", table_name="orders")
    with op.batch_alter_table("orders") as batch_op:
        batch_op.drop_constraint("uq_orders_confirmation_id", type_="unique")
        batch_op.drop_column("confirmation_id")
        batch_op.drop_column("order_number")

    with op.batch_alter_table("carts") as batch_op:
        batch_op.drop_column("created_at")
        batch_op.drop_column("status")

    op.drop_index("ix_dishes_is_available", table_name="dishes")
    with op.batch_alter_table("dishes") as batch_op:
        batch_op.alter_column("allergens", existing_type=sa.JSON(), nullable=False)
        batch_op.drop_column("is_available")
        batch_op.drop_column("description")

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("phone")
