"""Facts about the schema that the code and the tests both rely on (Database DB-08, DB-09)."""

# Tables that hold facts which can be corrected by a later row. The worker role has no UPDATE or
# DELETE on them (DB-08). A migration that creates a table of this kind adds it here, and a test
# compares this list with the database.
APPEND_ONLY_TABLES: tuple[str, ...] = (
    "estimate_snapshot",
    "raw_payload",
    "dead_letter",
    "eps_history",
    "fundamentals_filing",
    "price_daily",
    "adjustment_factor",
    "threshold_freeze",
    "evaluation_report",
    "test_read_log",
    "signoff",
    "model_version",
    "prediction",
    "claim_label",
)

# The modules that compute features, relative to src/earnings. A new one is added here in the same
# change; the test of DB-09 reads every file listed.
FEATURE_MODULES: tuple[str, ...] = (
    "sentences.py", "finbert.py", "linguistic.py", "tabular.py", "features.py",
)  # fmt: skip

# Versioned fact tables and the one function that reads them as of a date (DB-09). Feature code
# reads these tables only through the function. See docs/architecture/as-of-reads.md.
AS_OF_FUNCTIONS: dict[str, str] = {
    "estimate_snapshot": "estimate_snapshot_as_of",
    "eps_history": "eps_history_as_of",
    "fundamentals_filing": "fundamentals_filing_as_of",
    "price_daily": "price_daily_before",
    "adjustment_factor": "adjustment_factor_as_of",
}
