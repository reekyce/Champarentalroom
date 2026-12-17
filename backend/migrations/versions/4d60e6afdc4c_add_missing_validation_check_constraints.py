
"""Add missing validation check constraints

Revision ID: 4d60e6afdc4c
Revises: 6f1073e819cc
"""

from alembic import op


revision = "4d60e6afdc4c"
down_revision = "6f1073e819cc"
branch_labels = None
depends_on = None


def upgrade():

    # Operators
    op.create_check_constraint(
        "check_operator_source_status",
        "operators",
        "source_status IN ('active', 'inactive', 'suspended')",
        schema="public",
    )

    op.create_check_constraint(
        "check_operator_directory_status",
        "operators",
        "directory_status IN ('pending', 'approved', 'rejected', 'suspended')",
        schema="public",
    )

    # Rooms
    op.create_check_constraint(
        "check_room_public_status",
        "rooms",
        "status IN ('Available', 'Occupied')",
        schema="public",
    )

    op.create_check_constraint(
        "check_room_floor",
        "rooms",
        "floor >= 0",
        schema="public",
    )

    op.create_check_constraint(
        "check_room_monthly_rent",
        "rooms",
        "monthly_rent >= 0",
        schema="public",
    )

    op.create_check_constraint(
        "check_room_capacity",
        "rooms",
        "capacity >= 1",
        schema="public",
    )

    op.create_check_constraint(
        "check_room_source_room_id",
        "rooms",
        "source_room_id >= 1",
        schema="public",
    )

    # Webhook Events
    op.create_check_constraint(
        "check_webhook_event_type",
        "webhook_events",
        "event_type IN ('operator.upsert', 'rooms.sync')",
        schema="public",
    )

    op.create_check_constraint(
        "check_webhook_event_status",
        "webhook_events",
        "status IN ('received', 'processing', 'processed', 'failed')",
        schema="public",
    )

    op.create_check_constraint(
        "check_webhook_payload_hash",
        "webhook_events",
        "length(payload_hash) = 64",
        schema="public",
    )

    # Sync Logs
    op.create_check_constraint(
        "check_sync_log_event_type",
        "sync_logs",
        "event_type IN ('operator.upsert', 'rooms.sync')",
        schema="public",
    )

    op.create_check_constraint(
        "check_sync_log_status",
        "sync_logs",
        "status IN ('success', 'failed')",
        schema="public",
    )


def downgrade():

    # Sync Logs
    op.drop_constraint(
        "check_sync_log_status", "sync_logs", type_="check", schema="public"
    )
    op.drop_constraint(
        "check_sync_log_event_type", "sync_logs", type_="check", schema="public"
    )

    # Webhook Events
    op.drop_constraint(
        "check_webhook_payload_hash", "webhook_events", type_="check", schema="public"
    )
    op.drop_constraint(
        "check_webhook_event_status", "webhook_events", type_="check", schema="public"
    )
    op.drop_constraint(
        "check_webhook_event_type", "webhook_events", type_="check", schema="public"
    )

    # Rooms
    op.drop_constraint(
        "check_room_source_room_id", "rooms", type_="check", schema="public"
    )
    op.drop_constraint(
        "check_room_capacity", "rooms", type_="check", schema="public"
    )
    op.drop_constraint(
        "check_room_monthly_rent", "rooms", type_="check", schema="public"
    )
    op.drop_constraint(
        "check_room_floor", "rooms", type_="check", schema="public"
    )
    op.drop_constraint(
        "check_room_public_status", "rooms", type_="check", schema="public"
    )

    # Operators
    op.drop_constraint(
        "check_operator_directory_status", "operators", type_="check", schema="public"
    )
    op.drop_constraint(
        "check_operator_source_status", "operators", type_="check", schema="public"
    )
