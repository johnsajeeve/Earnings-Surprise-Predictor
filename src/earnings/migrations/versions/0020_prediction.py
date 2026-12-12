"""prediction (Product Section 11, Prediction, with the prediction point of decision C-75;
Modelling MD-22; Product FR-01, FR-04, FR-11, FR-22).

Append-only: one row for each event, prediction point and model version, so a second scoring run
adds none. The class is `predicted_class` (the Section 11 name `class` is a reserved word in many
tools). `top_features` holds the three largest SHAP values of the predicted class; `input_as_of`
holds the as-of time of each input group and any warnings.

Revision ID: 0020
Revises: 0019
"""

from alembic import op

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE prediction (
            prediction_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            event_id bigint NOT NULL REFERENCES earnings_event (event_id),
            prediction_point text NOT NULL
                CONSTRAINT prediction_point CHECK (prediction_point IN ('T0', 'T1')),
            model_version text NOT NULL REFERENCES model_version (model_version),
            feature_set_version text NOT NULL
                CONSTRAINT prediction_features CHECK (feature_set_version <> ''),
            predicted_class text NOT NULL
                CONSTRAINT prediction_class CHECK (predicted_class IN ('miss', 'in-line', 'beat')),
            probabilities jsonb NOT NULL,
            confidence double precision NOT NULL
                CONSTRAINT prediction_confidence CHECK (confidence > 0 AND confidence <= 1),
            top_features jsonb NOT NULL,
            input_as_of jsonb NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT prediction_one_per_point UNIQUE (event_id, prediction_point, model_version)
        )
        """
    )
    op.execute("CREATE INDEX prediction_event ON prediction (event_id)")
    op.execute("REVOKE UPDATE, DELETE ON prediction FROM earnings_worker")


def downgrade() -> None:
    op.execute("DROP TABLE prediction")
