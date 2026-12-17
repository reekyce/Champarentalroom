
"""Create synchronized public rooms

Revision ID: a8dad097fe30
Revises: 8f65f8716af6
Create Date: 2026-12-17 12:39:03.111661

"""

from alembic import op
import sqlalchemy as sa


revision = 'a8dad097fe30'
down_revision = '8f65f8716af6'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('operators', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                'show_available_rooms',
                sa.Boolean(),
                nullable=False,
                server_default=sa.true()
            )
        )

        batch_op.add_column(
            sa.Column(
                'show_occupied_rooms',
                sa.Boolean(),
                nullable=False,
                server_default=sa.false()
            )
        )


def downgrade():
    with op.batch_alter_table('operators', schema=None) as batch_op:
        batch_op.drop_column('show_occupied_rooms')
        batch_op.drop_column('show_available_rooms')
