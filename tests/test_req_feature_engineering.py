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
@pytest.mark.req("FE-30-AC1")
def test_fe_30_ac1_the_feature_set_version_in_the_test():
    """FE-30-AC1: The feature-set version in the test-read log equals the frozen version."""
    not_tested("NOT IMPLEMENTED", "the code this check exercises is not built yet")
