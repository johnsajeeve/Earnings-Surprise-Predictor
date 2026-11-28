"""Tests for the feature engineering requirements (feature-engineering-requirements.md).

Each test exercises one acceptance check, named in @pytest.mark.req(...). A test that
calls not_tested() is a placeholder for code that does not exist yet. It is skipped and
reported as NOT TESTED, never as passed. Replace the call with a real check when the
code is built (Deterministic_audit.md, Phase D).
"""

import pytest

from requirement_support import not_tested


# Placeholders written by scripts/requirement_tests.py scaffold. Replace the call to
# not_tested() with a real check when the code this test exercises is built.
@pytest.mark.req("FE-06-AC2")
def test_fe_06_ac2_the_truncated_share_is_in_the_feature():
    """FE-06-AC2: The truncated share is in the feature report."""
    not_tested("NOT IMPLEMENTED", "needs the feature report (FE-31), Wave 2.5")


@pytest.mark.req("FE-10-AC2")
def test_fe_10_ac2_list_version_is_in_the_feature_set():
    """FE-10-AC2: List version is in the feature-set version."""
    not_tested("NOT IMPLEMENTED", "decided (D-34 is closed); built with the features, Wave 2")


@pytest.mark.req("FE-19-AC1")
def test_fe_19_ac1_fixture_matches():
    """FE-19-AC1: Fixture matches."""
    not_tested("NOT IMPLEMENTED", "decided (D-36 is closed); built with the features, Wave 2")


@pytest.mark.req("FE-20-AC1")
def test_fe_20_ac1_fixture_company_without_gross_profit_is_unavailable():
    """FE-20-AC1: Fixture company without gross profit is unavailable."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("FE-21-AC1")
def test_fe_21_ac1_fixture_with_rising_sues_gives_a_positive():
    """FE-21-AC1: Fixture with rising SUEs gives a positive slope."""
    not_tested("NOT IMPLEMENTED", "decided (D-36 is closed); built with the features, Wave 2")


@pytest.mark.req("FE-21-AC2")
def test_fe_21_ac2_fixture_with_three_prior_values_is_unavailable():
    """FE-21-AC2: Fixture with three prior values is unavailable."""
    not_tested("NOT IMPLEMENTED", "decided (D-36 is closed); built with the features, Wave 2")


@pytest.mark.req("FE-22-AC1")
def test_fe_22_ac1_fixture_matches():
    """FE-22-AC1: Fixture matches."""
    not_tested("NOT IMPLEMENTED", "decided (D-36 is closed); built with the features, Wave 2")


@pytest.mark.req("FE-22-AC2")
def test_fe_22_ac2_a_planted_future_price_has_no_effect():
    """FE-22-AC2: A planted future price has no effect (Data PX-02)."""
    not_tested("NOT IMPLEMENTED", "decided (D-36 is closed); built with the features, Wave 2")


@pytest.mark.req("FE-23-AC1")
def test_fe_23_ac1_a_t0_vector_built_for_a_planted():
    """FE-23-AC1: A T0 vector built for a planted event has no column derived from its own
    transcript.
    """
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("FE-24-AC1")
def test_fe_24_ac1_fixture_with_a_null_feature_trains_and():
    """FE-24-AC1: Fixture with a NULL feature trains and predicts without error on the
    pinned XGBoost version.
    """
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("FE-24-AC2")
def test_fe_24_ac2_no_stored_zero_stands_for_missing():
    """FE-24-AC2: No stored zero stands for "missing"."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("FE-25-AC1")
def test_fe_25_ac1_test_changing_2023_data_leaves_every_fitted():
    """FE-25-AC1: Test: changing 2023 data leaves every fitted value unchanged."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("FE-26-AC1")
def test_fe_26_ac1_one_passing_test_per_registry_entry():
    """FE-26-AC1: One passing test per registry entry."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("FE-27-AC1")
def test_fe_27_ac1_registry_file_exists_and_every_column_of():
    """FE-27-AC1: Registry file exists and every column of the feature matrix has an entry."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("FE-28-AC1")
def test_fe_28_ac1_test_changes_each_component_in_turn_and():
    """FE-28-AC1: Test changes each component in turn and sees a new version."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("FE-28-AC2")
def test_fe_28_ac2_two_runs_are_identical():
    """FE-28-AC2: Two runs are identical."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("FE-29-AC1")
def test_fe_29_ac1_re_running_a_batch_leaves_the_row():
    """FE-29-AC1: Re-running a batch leaves the row count unchanged."""
    not_tested(
        "NOT IMPLEMENTED",
        "feature rows arrive in Wave 2.4; sentence rows are tested under FE-29",
    )


@pytest.mark.req("FE-30-AC1")
def test_fe_30_ac1_the_feature_set_version_in_the_test():
    """FE-30-AC1: The feature-set version in the test-read log equals the frozen version."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("FE-31-AC1")
def test_fe_31_ac1_report_exists_and_the_baseline_is_stored():
    """FE-31-AC1: Report exists and the baseline is stored."""
    not_tested("NEEDS MEASUREMENT", "needs a measured run on real data or hardware")


@pytest.mark.req("FE-32-AC1")
def test_fe_32_ac1_the_notebook_executes_without_error_in_the():
    """FE-32-AC1: The notebook executes without error in the project container."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")


@pytest.mark.req("FE-32-AC2")
def test_fe_32_ac2_a_planted_2023_row_does_not_change():
    """FE-32-AC2: A planted 2023 row does not change the thresholds it proposes."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")
