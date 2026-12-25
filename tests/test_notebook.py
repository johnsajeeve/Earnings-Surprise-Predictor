"""The EDA notebook (Feature Engineering FE-32). It is run against SYNTHETIC rows here."""

import json

import pytest
from sqlalchemy import text

from requirement_support import repo_path
from test_thresholds import _training_events

nbformat = pytest.importorskip("nbformat")
nbclient = pytest.importorskip("nbclient")
pytest.importorskip("ipykernel")


def _run():
    """Execute the committed notebook; any error in a cell raises. Returns its printed text."""
    book = nbformat.read(repo_path("notebooks/eda.ipynb"), as_version=4)
    nbformat.validate(book)
    assert all(not c.get("outputs") for c in book.cells)  # committed without outputs
    nbclient.NotebookClient(book, timeout=180, kernel_name="python3").execute()
    out = "".join(o.get("text", "") for c in book.cells if c.cell_type == "code" for o in c.outputs)
    proposed = [line for line in out.splitlines() if line.startswith("PROPOSED ")]
    return out, json.loads(proposed[0].removeprefix("PROPOSED "))


@pytest.mark.req("FE-32-AC1", "FE-32-AC2")
@pytest.mark.code("notebooks/eda.ipynb", "src/earnings/eda.py")
def test_the_notebook_runs_and_a_planted_2023_row_changes_nothing_it_proposes(test_db):
    from earnings.db import get_engine

    worker = get_engine("worker")
    _training_events(worker, [(i - 60) / 20 for i in range(121)])  # SYNTHETIC
    out, before = _run()
    assert "121 usable events" in out and "No threshold freeze record" in out
    assert "No stored records under feature-set version" in out
    assert before["events"] == 121 and before["qualifying"]
    with worker.begin() as conn:  # the planted row: an extreme surprise announced in 2023
        conn.execute(
            text("UPDATE earnings_event SET announcement_date = '2023-05-01', information_date = "
                 "'2023-05-01', transcript_date = '2023-05-01', sue = 1e9 WHERE event_id = "
                 "(SELECT max(event_id) FROM earnings_event)")
        )  # fmt: skip
    _, planted = _run()
    with worker.begin() as conn:
        conn.execute(text("UPDATE earnings_event SET sue = -1e9 WHERE sue = 1e9"))
    _, planted_low = _run()
    assert planted == planted_low  # the value of the 2023 row makes no difference
    assert planted["events"] == 120 and planted["clip_limits"][1] < 3.1
