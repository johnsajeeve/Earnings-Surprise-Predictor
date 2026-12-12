"""The as-of and first-filed reads treat versions of one period whose dates differ by up to seven
days as one period (Database DB-09; Data LB-04, FD-03; decision C-69).

Filings report the same quarter with a start or end date shifted by a few days. Grouping by exact
dates returned such a quarter twice. A version belongs to the period of the earliest-filed version
whose start and end are both within seven days of its own. Only versions filed before the date
asked about are looked at, so a later filing cannot change how earlier ones are grouped.

Dates further apart than seven days stay separate, even where they may be the same quarter.

Revision ID: 0014
Revises: 0013
"""

from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None

SAME_PERIOD_DAYS = 7
TABLES = (("eps_history", "eps_id"), ("fundamentals_filing", "fundamentals_id"))
READS = (("as_of", "DESC"), ("first_filed", "ASC"))


def _grouped(table: str, key: str, order: str) -> str:
    return f"""
        WITH known AS (
            SELECT * FROM {table} WHERE company_id = p_company AND filed_at < p_as_of
        ), placed AS (
            SELECT k.{key} AS row_id, k.derived, k.filed_at, a.period_start, a.period_end
            FROM known k CROSS JOIN LATERAL (
                SELECT w.period_start, w.period_end FROM known w
                WHERE w.derived = k.derived
                  AND abs(w.period_start - k.period_start) <= {SAME_PERIOD_DAYS}
                  AND abs(w.period_end - k.period_end) <= {SAME_PERIOD_DAYS}
                ORDER BY w.filed_at, w.{key}
                LIMIT 1
            ) a
        ), chosen AS (
            SELECT DISTINCT ON (period_start, period_end, derived) row_id
            FROM placed
            ORDER BY period_start, period_end, derived, filed_at {order}, row_id {order}
        )
        SELECT t.* FROM {table} t JOIN chosen ON chosen.row_id = t.{key}
        ORDER BY t.period_start, t.period_end, t.derived
    """


def _exact(table: str, key: str, order: str) -> str:
    return f"""
        SELECT DISTINCT ON (period_start, period_end, derived) *
        FROM {table}
        WHERE company_id = p_company AND filed_at < p_as_of
        ORDER BY period_start, period_end, derived, filed_at {order}, {key} {order}
    """


def _replace(body) -> None:  # type: ignore[no-untyped-def]
    for table, key in TABLES:
        for name, order in READS:
            op.execute(
                f"""
                CREATE OR REPLACE FUNCTION {table}_{name}(p_company text, p_as_of date)
                RETURNS SETOF {table} LANGUAGE sql STABLE AS $$ {body(table, key, order)} $$
                """
            )


def upgrade() -> None:
    _replace(_grouped)


def downgrade() -> None:
    _replace(_exact)
