"""The rule version beside each sentence's counts (Feature Engineering FE-13; decision C-70).

It names the negation rule, the forward-guidance rule and the word list the counts were made with.
The check is added without looking at the rows already there (NOT VALID): every row written from
now on that has counts must say how they were made. `python -m earnings.linguistic count` counts
again any row that has no version or another one.

Revision ID: 0015
Revises: 0014
"""

from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE transcript_sentence ADD COLUMN linguistic_version text")
    op.execute(
        "ALTER TABLE transcript_sentence ADD CONSTRAINT sentence_counts_have_a_version "
        "CHECK (word_count IS NULL OR linguistic_version IS NOT NULL) NOT VALID"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE transcript_sentence DROP CONSTRAINT sentence_counts_have_a_version")
    op.execute("ALTER TABLE transcript_sentence DROP COLUMN linguistic_version")
