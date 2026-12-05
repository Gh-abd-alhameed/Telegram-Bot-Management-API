"""drop model_roles table

Revision ID: 20261107_drop_model_roles
Revises: 023cedfc3daa
Create Date: 2026-11-07 14:15:00.000000

"""
from alembic import op
import sqlalchemy as sa

def upgrade():
    op.drop_table('model_roles')

def downgrade():
    # No downgrade needed as this is a destructive operation
    pass

# revision identifiers, used by Alembic.
revision = '20261107_drop_model_roles'
down_revision = '023cedfc3daa'
branch_labels = None
depends_on = None