"""Tests for the frontend requirements (frontend-requirements.md).

Each test exercises one acceptance check, named in @pytest.mark.req(...). A test that
calls not_tested() is a placeholder for code that does not exist yet. It is skipped and
reported as NOT TESTED, never as passed. Replace the call with a real check when the
code is built (Deterministic_audit.md, Phase D).
"""

import pytest

from requirement_support import not_tested


# Placeholders written by scripts/requirement_tests.py scaffold. Replace the call to
# not_tested() with a real check when the code this test exercises is built.
@pytest.mark.req("UX-02-AC1")
def test_ux_02_ac1_one_test_per_error_state_er_01():
    """UX-02-AC1: One test per error state ER-01 to ER-14."""
    not_tested("NOT IMPLEMENTED", "ER-04 is not built and no single test walks ER-01 to ER-14 yet")


@pytest.mark.req("UX-12-AC1")
def test_ux_12_ac1_placeholder():
    """UX-12-AC1: A fixture company with missing data and a removed company each show their
    notes on the card.
    """
    not_tested("NOT IMPLEMENTED", "the dashboard is not built (Wave 6)")


@pytest.mark.req("UX-13-AC1")
def test_ux_13_ac1_placeholder():
    """UX-13-AC1: The link is on the prediction card and the page it opens asks for no personal
    data.
    """
    not_tested("NOT IMPLEMENTED", "the dashboard is not built (Wave 6)")
