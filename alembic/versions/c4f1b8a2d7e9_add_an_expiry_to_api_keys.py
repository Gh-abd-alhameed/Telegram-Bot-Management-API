"""add an expiry to api keys

An API key now carries an explicit lifetime. The owner chooses one of five
options when the key is created (7 days, 1 month, 6 months, 1 year or no
limit) and the choice is stored as a plain timestamp in ``expires_at``:

* ``NULL``  -> the key never expires.
* a value   -> the key stops working at that moment.

The keys that already existed are given one month, which is the lifetime the
project uses for its own credentials.

Revision ID: c4f1b8a2d7e9
Revises: eca8b8fce13e
Create Date: 2026-10-22 09:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c4f1b8a2d7e9'
down_revision: Union[str, Sequence[str], None] = 'eca8b8fce13e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'api_keys',
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
    )

    # The keys that exist today follow the one-month policy.
    op.execute(
        sa.text(
            """
            UPDATE api_keys
            SET expires_at = now() + interval '30 days'
            WHERE expires_at IS NULL
            """
        )
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('api_keys', 'expires_at')
