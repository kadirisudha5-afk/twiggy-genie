"""Add structured delivery address JSON columns to users and orders.

Revision ID: 0005_structured_delivery_address
Revises: 0004_dish_category_cuisine_images
Create Date: 2026-12-25
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0005_structured_delivery_address"
down_revision = "0004_dish_category_cuisine_images"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("saved_address_details", sa.JSON(), nullable=True))

    with op.batch_alter_table("orders") as batch_op:
        batch_op.add_column(sa.Column("delivery_address_details", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("orders") as batch_op:
        batch_op.drop_column("delivery_address_details")

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("saved_address_details")
