"""feature_vector (Product Section 11, FeatureVector; Database DB-05, DB-12, DB-13; Feature
Engineering FE-29; decision C-72).

One record per event, prediction point and feature-set version. The prediction point is part of
the key, as DB-05 asks. A record without a version is refused (DB-12). The worker writes by upsert
and, like on every table it writes, may not delete.

Revision ID: 0016
Revises: 0015
"""

from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE feature_vector (
            event_id bigint NOT NULL REFERENCES earnings_event (event_id),
            prediction_point text NOT NULL
                CONSTRAINT feature_vector_point CHECK (prediction_point IN ('T0', 'T1')),
            feature_set_version text NOT NULL
                CONSTRAINT feature_vector_version CHECK (feature_set_version <> ''),
            features jsonb NOT NULL,
            computed_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT feature_vector_one_record
                UNIQUE (event_id, feature_set_version, prediction_point)
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE feature_vector")
