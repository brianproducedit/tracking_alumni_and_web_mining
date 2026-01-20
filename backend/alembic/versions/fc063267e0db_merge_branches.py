"""merge_branches

Revision ID: fc063267e0db
Revises: add_audit_logs, df047a06dd43
Create Date: 2025-09-21 11:57:05.899832

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fc063267e0db'
down_revision: Union[str, Sequence[str], None] = ('add_audit_logs', 'df047a06dd43')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
