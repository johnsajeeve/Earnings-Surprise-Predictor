"""Rebuild the stored EPS and fundamentals rows of named companies from their stored SEC payload,
after a rule changed (decision C-76: the earliest-filed EPS for a key, and the net-revenue tag).

The two tables are append-only for the worker, and a changed rule cannot replace a row under the
unique key, so this runs as the migrator. It parses the stored payload first, so nothing is deleted
unless the new rows exist. It prints what changed. Nothing is fetched from outside.

    python -m earnings.correct_data CIK [CIK ...]
"""

import sys
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.pool import NullPool

from earnings import eda, migrate
from earnings import financials as fin
from earnings.config import get_settings


def _snapshot(conn: Any, company_id: str) -> dict[str, set[tuple[Any, ...]]]:
    eps = conn.execute(
        text("SELECT period_start, period_end, derived, accession, filed_at, eps_diluted "
             "FROM eps_history WHERE company_id = :c"), {"c": company_id})  # fmt: skip
    rev = conn.execute(
        text("SELECT period_start, period_end, derived, accession, filed_at, revenue, "
             "revenue_tag, gross_profit, operating_income FROM fundamentals_filing "
             "WHERE company_id = :c"), {"c": company_id})  # fmt: skip
    return {"eps": {tuple(r) for r in eps}, "fundamentals": {tuple(r) for r in rev}}


def reload_company(engine: Engine, company_id: str) -> dict[str, Any]:
    """Delete and rebuild one company's two tables. `engine` must be the migrator's."""
    found = fin._payload(engine, fin.FACTS_URL.format(cik=company_id))
    if found is None:
        raise LookupError(f"no stored company facts for {company_id}")
    body = found[1]
    if not fin.eps_rows(body, fin.company_splits(engine, company_id)) and not fin.fundamentals_rows(
        body
    ):
        raise RuntimeError(f"{company_id}: the payload gives no rows, nothing is deleted")
    with engine.connect() as conn:
        before = _snapshot(conn, company_id)
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM eps_history WHERE company_id = :c"), {"c": company_id})
        conn.execute(text("DELETE FROM fundamentals_filing WHERE company_id = :c"),
                     {"c": company_id})  # fmt: skip
    fin.load_financials(engine, company_id)
    with engine.connect() as conn:
        after = _snapshot(conn, company_id)
    return {
        table: {"before": len(before[table]), "after": len(after[table]),
                "removed": sorted(before[table] - after[table], key=str),
                "added": sorted(after[table] - before[table], key=str)}
        for table in before
    }  # fmt: skip


def visible(rows: list[tuple[Any, ...]]) -> tuple[list[tuple[Any, ...]], int]:
    """The rows whose period ended by 31 December 2021, and how many later ones are left out of
    the printout (sealed years, decision C-74). Column 1 of every row is the period end."""
    shown = [r for r in rows if r[1] <= eda.LAST_DAY]
    return shown, len(rows) - len(shown)


def _show(value: Any) -> str:
    return str(value) if isinstance(value, (date, Decimal)) else repr(value)


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    database = get_settings().postgres_db
    engine = create_engine(migrate.migrator_url(database), poolclass=NullPool)
    for company_id in argv[1:]:
        result = reload_company(engine, company_id)
        for table, d in result.items():
            print(f"{company_id} {table}: {d['before']} -> {d['after']} rows, "
                  f"{len(d['removed'])} removed, {len(d['added'])} added")  # fmt: skip
            for sign, rows in (("-", d["removed"]), ("+", d["added"])):
                shown, hidden = visible(rows)
                for r in shown[:6]:
                    print("   ", sign, ", ".join(_show(v) for v in r))
                if hidden:
                    print(f"    {sign} {hidden} row(s) of 2022 or later not shown (sealed years)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
