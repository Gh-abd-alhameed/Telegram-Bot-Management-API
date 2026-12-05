"""add_content_vector_to_datasets

Revision ID: cbc5c80f262c
Revises: d7e2a9c41b83
Create Date: 2026-10-22 22:59:35.095608

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector


# revision identifiers, used by Alembic.
revision: str = 'cbc5c80f262c'
down_revision: Union[str, Sequence[str], None] = 'd7e2a9c41b83'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.add_column(
        'ai_training_datasets',
        sa.Column('content_vector', Vector(1024), nullable=True)
    )
    op.execute(
        "CREATE INDEX idx_ai_training_datasets_content_vector ON ai_training_datasets "
        "USING hnsw (content_vector vector_cosine_ops)"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('idx_ai_training_datasets_content_vector', table_name='ai_training_datasets')
    op.drop_column('ai_training_datasets', 'content_vector')
    # Optional: op.execute("DROP EXTENSION IF EXISTS vector")
