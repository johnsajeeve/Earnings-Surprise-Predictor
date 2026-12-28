"""CHECK on the class probabilities of a prediction (Database DB-06: probabilities each between 0
and 1; Product FR-01: the three probabilities sum to 1.00 within rounding).

`probabilities` is jsonb, so the check is a function. A prediction is accepted only when the object
has exactly the keys miss, in-line and beat, each a number from 0 to 1, and the three sum to 1
within 0.01. The table has no rows to check when this runs on a database with no model promoted.

Revision ID: 0022
Revises: 0021
"""

from alembic import op

revision = "0022"
down_revision = "0021"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE FUNCTION prediction_probabilities_ok(p jsonb) RETURNS boolean
        LANGUAGE sql IMMUTABLE AS $$
            SELECT jsonb_typeof(p) = 'object'
               AND (SELECT array_agg(k ORDER BY k) FROM jsonb_object_keys(p) AS k)
                   = ARRAY['beat', 'in-line', 'miss']
               AND jsonb_typeof(p -> 'miss') = 'number'
               AND jsonb_typeof(p -> 'in-line') = 'number'
               AND jsonb_typeof(p -> 'beat') = 'number'
               AND (p ->> 'miss')::numeric BETWEEN 0 AND 1
               AND (p ->> 'in-line')::numeric BETWEEN 0 AND 1
               AND (p ->> 'beat')::numeric BETWEEN 0 AND 1
               AND abs((p ->> 'miss')::numeric + (p ->> 'in-line')::numeric
                       + (p ->> 'beat')::numeric - 1) <= 0.01
        $$
        """
    )
    op.execute(
        "ALTER TABLE prediction ADD CONSTRAINT prediction_probabilities "
        "CHECK (prediction_probabilities_ok(probabilities))"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE prediction DROP CONSTRAINT prediction_probabilities")
    op.execute("DROP FUNCTION prediction_probabilities_ok(jsonb)")
