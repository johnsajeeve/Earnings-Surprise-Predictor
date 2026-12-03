"""The artefact check (API and Serving SV-08, SV-12; Product ML-03, ER-13; Modelling MD-23).

At start-up and in /health the API checks the SHA-256 of the model file of every model version
behind a stored prediction against its ModelVersion record. A failure is logged at error level
naming the artefact, makes /health fail, and makes the prediction endpoints answer 503 with the
Section 12 message. Reads bytes only: no model package is imported (SV-01).
"""

import hashlib
import logging
from pathlib import Path
from typing import Any

from sqlalchemy import Connection, text

logger = logging.getLogger("earnings.request")
MODEL_FILE = "model.ubj"  # the native file name of a training run; a test keeps it equal to train's

_ok: dict[str, bool] = {}  # model version -> its artefact matched at the last check


def verify(artefact_path: str, checksum: str) -> bool:
    try:
        body = (Path(artefact_path) / MODEL_FILE).read_bytes()
    except OSError:
        return False
    return hashlib.sha256(body).hexdigest() == checksum


def _check(conn: Connection, where: str, params: dict[str, Any]) -> dict[str, bool]:
    rows = conn.execute(
        text("SELECT m.model_version, m.artefact_path, m.checksum FROM model_version m "
             f"WHERE {where} ORDER BY m.model_version"),
        params,
    ).all()  # fmt: skip
    found = {}
    for version, path, checksum in rows:
        found[version] = verify(path, checksum)
        if not found[version]:
            logger.error("error=artefact model_version=%s artefact=%s/%s check=failed",
                         version, path, MODEL_FILE)  # fmt: skip
    _ok.update(found)
    return found


def check_all(conn: Connection) -> dict[str, Any]:
    """Every model behind a stored prediction. 'none' when no prediction is stored yet."""
    found = _check(conn, "EXISTS (SELECT 1 FROM prediction p WHERE "
                         "p.model_version = m.model_version)", {})  # fmt: skip
    failed = sorted(v for v, ok in found.items() if not ok)
    status = "failed" if failed else ("ok" if found else "none")
    return {"status": status, "models": len(found), "failed": failed}


def served_ok(conn: Connection, model_version: str) -> bool:
    """Whether a prediction of this model may be served: the last check, or a check now."""
    if model_version not in _ok:
        _check(conn, "m.model_version = :v", {"v": model_version})
    return _ok.get(model_version, False)


def reset() -> None:
    _ok.clear()
