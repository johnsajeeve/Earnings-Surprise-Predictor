"""Tests for the modelling and evaluation requirements (modelling-and-evaluation-requirements.md).

Each test exercises one acceptance check, named in @pytest.mark.req(...). A test that
calls not_tested() is a placeholder for code that does not exist yet. It is skipped and
reported as NOT TESTED, never as passed. Replace the call with a real check when the
code is built (Deterministic_audit.md, Phase D).
"""

import pytest

from requirement_support import not_tested

# Placeholders written by scripts/requirement_tests.py scaffold. Replace the call to
# not_tested() with a real check when the code this test exercises is built.


@pytest.mark.req("MD-02-AC1")
def test_md_02_ac1_report_lists_the_three_models_with_the():
    """MD-02-AC1: Report lists the three models with the feature-set version and prediction
    point of each.
    """
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("MD-25-AC1")
def test_md_25_ac1_placeholder():
    """MD-25-AC1: The report has all three breakdowns with counts, and no rate for a group
    under 30 events.
    """
    not_tested("NOT IMPLEMENTED", "no evaluation report exists yet (Wave 3.4)")
