"""Tests for the API and serving requirements (api-and-serving-requirements.md).

Each test exercises one acceptance check, named in @pytest.mark.req(...). A test that calls
not_tested() is a placeholder for code that does not exist yet. It is skipped and reported as
NOT TESTED, never as passed. Replace the call with a real check when the code is built
(Deterministic_audit.md, Phase D).
"""

import ast

import pytest

from requirement_support import ROOT, not_tested

_MODEL_PACKAGES = {"torch", "transformers", "spacy", "xgboost", "shap", "sklearn", "lightgbm"}


@pytest.mark.req("SV-01-AC1")
@pytest.mark.code("src/earnings/api/main.py", "src/earnings/api/middleware.py")
def test_sv_01_ac1_the_api_code_imports_no_model_package():
    imported = set()
    for path in (ROOT / "src" / "earnings" / "api").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                imported |= {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
    assert not imported & _MODEL_PACKAGES, imported & _MODEL_PACKAGES


# Placeholders written by scripts/requirement_tests.py scaffold. Replace the call to
# not_tested() with a real check when the code this test exercises is built.
@pytest.mark.req("SV-08-AC2")
def test_sv_08_ac2_the_error_log_line_exists():
    """SV-08-AC2: The error log line exists."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("SV-16-AC1")
def test_sv_16_ac1_secret_scan_passes():
    """SV-16-AC1: Secret scan passes."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")
