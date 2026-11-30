"""threshold_freeze (Database document Section 9, ThresholdFreeze; Data LB-06, VL-06; Ingestion
IG-19; decision C-73).

Append-only: a change of the class cut-offs after the freeze is a new row with its record, so every
change stays visible. The newest row is the one in force.

Revision ID: 0017
Revises: 0016
"""

from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE threshold_freeze (
            freeze_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            low double precision NOT NULL,
            high double precision NOT NULL,
            clip_low double precision NOT NULL,
            clip_high double precision NOT NULL,
            window_from date NOT NULL,
            window_to date NOT NULL,
            events integer NOT NULL CONSTRAINT threshold_freeze_events CHECK (events > 0),
            code_version text NOT NULL CONSTRAINT threshold_freeze_code CHECK (code_version <> ''),
            record text NOT NULL CONSTRAINT threshold_freeze_record CHECK (btrim(record) <> ''),
            frozen_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT threshold_freeze_order CHECK (low <= high AND clip_low <= clip_high),
            CONSTRAINT threshold_freeze_window CHECK (window_from <= window_to)
        )
        """
    )
    op.execute("REVOKE UPDATE, DELETE ON threshold_freeze FROM earnings_worker")


def downgrade() -> None:
    op.execute("DROP TABLE threshold_freeze")
