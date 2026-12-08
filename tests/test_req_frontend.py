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
    not_tested("BLOCKED", "waits for open decision D-39")


@pytest.mark.req("UX-08-AC1")
def test_ux_08_ac1_configuration_test():
    """UX-08-AC1: Configuration test."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("UX-08-AC2")
def test_ux_08_ac2_page_source_lists_no_external_script():
    """UX-08-AC2: Page source lists no external script."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("UX-10-AC1")
def test_ux_10_ac1_task_script_is_on_file_and_dated():
    """UX-10-AC1: Task script is on file and dated before the first session."""
    not_tested("NEEDS PERSON", "needs a sign-off, review or approval by a person")


@pytest.mark.req("UX-11-AC1")
def test_ux_11_ac1_service_starts_from_the_readme_command_and():
    """UX-11-AC1: Service starts from the README command and its health check passes."""
    not_tested("BLOCKED", "waits for open decision D-28")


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
