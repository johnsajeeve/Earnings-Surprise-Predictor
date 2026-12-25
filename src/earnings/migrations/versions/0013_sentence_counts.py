"""Linguistic counts on transcript_sentence (Product Section 11, TranscriptSentence; Feature
Engineering FE-10, FE-12 to FE-14; decision C-69).

The counts are empty until `earnings.linguistic` has read the sentence: empty means not counted,
never zero.

Revision ID: 0013
Revises: 0012
"""

from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None

COUNTS = ("hedge_count", "negation_count", "word_count")


def upgrade() -> None:
    for name in COUNTS:
        op.execute(f"ALTER TABLE transcript_sentence ADD COLUMN {name} integer CHECK ({name} >= 0)")
    op.execute("ALTER TABLE transcript_sentence ADD COLUMN forward_guidance boolean")


def downgrade() -> None:
    for name in ("forward_guidance", *COUNTS):
        op.execute(f"ALTER TABLE transcript_sentence DROP COLUMN {name}")
