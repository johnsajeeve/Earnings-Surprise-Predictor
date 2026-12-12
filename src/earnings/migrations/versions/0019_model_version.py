"""model_version (Product Section 11, ModelVersion; Modelling MD-09, MD-11; Product ML-03, ML-05,
MR-01; decision C-75).

Append-only: one row per registered model version, written after its metrics report exists. The
owner and purpose are the inventory entry of MR-01; the calibration holds the fitted temperatures
(MD-11). Whether a version may be served is not stored here: it is checked from the report, the
test-read log and the sign-off (ML-06).

Revision ID: 0019
Revises: 0018
"""

from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE model_version (
            model_version text PRIMARY KEY
                CONSTRAINT model_version_name CHECK (model_version <> ''),
            feature_set_version text NOT NULL
                CONSTRAINT model_version_features CHECK (feature_set_version <> ''),
            trained_on_from date NOT NULL,
            trained_on_to date NOT NULL,
            training_event_count integer NOT NULL
                CONSTRAINT model_version_events CHECK (training_event_count > 0),
            metrics jsonb NOT NULL,
            calibration jsonb NOT NULL,
            artefact_path text NOT NULL CONSTRAINT model_version_path CHECK (artefact_path <> ''),
            checksum text NOT NULL CONSTRAINT model_version_checksum CHECK (length(checksum) = 64),
            seed integer NOT NULL,
            owner text NOT NULL CONSTRAINT model_version_owner CHECK (btrim(owner) <> ''),
            purpose text NOT NULL CONSTRAINT model_version_purpose CHECK (btrim(purpose) <> ''),
            retrained_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT model_version_window CHECK (trained_on_from <= trained_on_to)
        )
        """
    )
    op.execute("REVOKE UPDATE, DELETE ON model_version FROM earnings_worker")


def downgrade() -> None:
    op.execute("DROP TABLE model_version")
