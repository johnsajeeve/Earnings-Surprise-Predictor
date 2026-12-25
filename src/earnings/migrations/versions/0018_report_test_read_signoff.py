"""evaluation_report, test_read_log and signoff (Database document Section 9; Modelling MD-08,
MD-21; Product ML-02, ML-06; decision C-75).

All three are append-only. `test_read_log` holds at most one row, enforced by a unique index on a
constant, so a second read of the test years is refused by the database itself. `model_version` is
plain text: the ModelVersion table comes with wave 3.5.

Revision ID: 0018
Revises: 0017
"""

from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE evaluation_report (
            report_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            model_version text NOT NULL
                CONSTRAINT evaluation_report_model CHECK (model_version <> ''),
            prediction_point text NOT NULL CONSTRAINT evaluation_report_point
                CHECK (prediction_point IN ('T0', 'T1')),
            metric text NOT NULL CONSTRAINT evaluation_report_metric CHECK (metric <> ''),
            value double precision NOT NULL,
            low double precision,
            high double precision,
            label_route text NOT NULL CONSTRAINT evaluation_report_route CHECK (label_route <> ''),
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT evaluation_report_bounds CHECK (
                (low IS NULL AND high IS NULL)
                OR (low IS NOT NULL AND high IS NOT NULL AND low <= high)
            )
        )
        """
    )
    op.execute(
        """
        CREATE TABLE test_read_log (
            read_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            read_at timestamptz NOT NULL DEFAULT now(),
            job text NOT NULL CONSTRAINT test_read_log_job CHECK (job <> ''),
            model_version text NOT NULL CONSTRAINT test_read_log_model CHECK (model_version <> ''),
            feature_set_version text NOT NULL
                CONSTRAINT test_read_log_features CHECK (feature_set_version <> ''),
            row_count integer NOT NULL CONSTRAINT test_read_log_rows CHECK (row_count > 0)
        )
        """
    )
    op.execute("CREATE UNIQUE INDEX test_read_log_once ON test_read_log ((true))")
    op.execute(
        """
        CREATE TABLE signoff (
            signoff_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            subject_kind text NOT NULL CONSTRAINT signoff_kind
                CHECK (subject_kind IN ('model version', 'dataset version')),
            subject text NOT NULL CONSTRAINT signoff_subject CHECK (subject <> ''),
            reviewer text NOT NULL CONSTRAINT signoff_reviewer CHECK (btrim(reviewer) <> ''),
            signed_on date NOT NULL,
            record text NOT NULL CONSTRAINT signoff_record CHECK (btrim(record) <> ''),
            created_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    for table in ("evaluation_report", "test_read_log", "signoff"):
        op.execute(f"REVOKE UPDATE, DELETE ON {table} FROM earnings_worker")


def downgrade() -> None:
    for table in ("signoff", "test_read_log", "evaluation_report"):
        op.execute(f"DROP TABLE {table}")
