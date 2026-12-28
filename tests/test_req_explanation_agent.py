"""Tests for the explanation agent requirements (explanation-agent-requirements.md).

Each test exercises one acceptance check, named in @pytest.mark.req(...). A test that
calls not_tested() is a placeholder for code that does not exist yet. It is skipped and
reported as NOT TESTED, never as passed. Replace the call with a real check when the
code is built (Deterministic_audit.md, Phase D).
"""

import pytest

from requirement_support import not_tested


# Placeholders written by scripts/requirement_tests.py scaffold. Replace the call to
# not_tested() with a real check when the code this test exercises is built.
@pytest.mark.req("AG-01-AC1")
def test_ag_01_ac1_trace_of_a_run_shows_the_order():
    """AG-01-AC1: Trace of a run shows the order and exactly one generation call."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("AG-02-AC1")
def test_ag_02_ac1_the_agent_s_role_fails_an_update():
    """AG-02-AC1: The agent's role fails an UPDATE on Prediction and FeatureVector."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("AG-23-AC1")
def test_ag_23_ac1_prompt_version_in_the_evaluation_record_is():
    """AG-23-AC1: Prompt version in the evaluation record is dated before the run."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("AG-23-AC2")
def test_ag_23_ac2_regression_report_names_event_ids_and_years():
    """AG-23-AC2: Regression report names event ids and years."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("AG-24-AC1")
def test_ag_24_ac1_protocol_file_exists_and_is_dated_before():
    """AG-24-AC1: Protocol file exists and is dated before the run."""
    not_tested("BLOCKED", "waits for open decision D-06, D-37")


@pytest.mark.req("AG-25-AC1")
def test_ag_25_ac1_results_table_has_all_three_values_per():
    """AG-25-AC1: Results table has all three values per metric and the counter-metrics."""
    not_tested("NEEDS MEASUREMENT", "needs a measured run on real data or hardware")
