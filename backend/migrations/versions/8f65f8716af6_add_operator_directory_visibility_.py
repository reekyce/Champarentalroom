
"""Add operator directory visibility settings

Revision ID: 8f65f8716af6
Revises: b063ad633f14
"""

from alembic import op
import sqlalchemy as sa


revision = '8f65f8716af6'
down_revision = 'b063ad633f14'
branch_labels = None
depends_on = None


def upgrade():
    # Add new fields with safe defaults for existing operators.
    op.add_column(
        'operators',
        sa.Column(
            'directory_enabled',
            sa.Boolean(),
            nullable=False,
            server_default=sa.false()
        )
    )

    op.add_column(
        'operators',
        sa.Column(
            'phone_visible',
            sa.Boolean(),
            nullable=False,
            server_default=sa.false()
        )
    )

    op.add_column(
        'operators',
        sa.Column(
            'email_visible',
            sa.Boolean(),
            nullable=False,
            server_default=sa.false()
        )
    )

    # Preserve existing contact consent.
    op.execute("""
        UPDATE operators
        SET
            phone_visible = contact_visible,
            email_visible = contact_visible
    """)

    # Existing operators remain unpublished.
    op.create_index(
        'ix_operators_directory_enabled',
        'operators',
        ['directory_enabled'],
        unique=False
    )

    op.drop_column('operators', 'contact_visible')


def downgrade():
    op.add_column(
        'operators',
        sa.Column(
            'contact_visible',
            sa.Boolean(),
            nullable=False,
            server_default=sa.false()
        )
    )

    # Restore the previous combined consent field.
    op.execute("""
        UPDATE operators
        SET contact_visible = (
            phone_visible OR email_visible
        )
    """)

    op.drop_index(
        'ix_operators_directory_enabled',
        table_name='operators'
    )

    op.drop_column('operators', 'email_visible')
    op.drop_column('operators', 'phone_visible')
    op.drop_column('operators', 'directory_enabled')
