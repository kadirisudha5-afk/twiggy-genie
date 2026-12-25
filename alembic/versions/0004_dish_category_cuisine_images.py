"""Add category, cuisine, and image_url to dishes and image_url to restaurants.

Revision ID: 0004_dish_category_cuisine_images
Revises: 0003_chat_sessions
Create Date: 2026-12-24
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0004_dish_category_cuisine_images"
down_revision = "0003_chat_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("restaurants") as batch_op:
        batch_op.add_column(sa.Column("image_url", sa.String(length=500), nullable=True))

    with op.batch_alter_table("dishes") as batch_op:
        batch_op.add_column(
            sa.Column("category", sa.String(length=64), nullable=False, server_default="Mains")
        )
        batch_op.add_column(
            sa.Column("cuisine", sa.String(length=64), nullable=False, server_default="Indian")
        )
        batch_op.add_column(sa.Column("image_url", sa.String(length=500), nullable=True))
    op.create_index("ix_dishes_category", "dishes", ["category"])
    op.create_index("ix_dishes_cuisine", "dishes", ["cuisine"])


def downgrade() -> None:
    op.drop_index("ix_dishes_cuisine", table_name="dishes")
    op.drop_index("ix_dishes_category", table_name="dishes")
    with op.batch_alter_table("dishes") as batch_op:
        batch_op.drop_column("image_url")
        batch_op.drop_column("cuisine")
        batch_op.drop_column("category")

    with op.batch_alter_table("restaurants") as batch_op:
        batch_op.drop_column("image_url")
