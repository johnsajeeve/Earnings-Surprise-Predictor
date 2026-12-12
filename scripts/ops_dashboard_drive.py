"""30 dashboard page loads and ticker lookups with Streamlit's AppTest, for the memory measurement
(Deployment DP-02). Run inside the SCRATCH stack's dashboard container by
scripts/ops_pipeline_run.sh: the API address and token come from the environment. No browser
is used."""

from streamlit.testing.v1 import AppTest

ok = 0
for ticker in ["IBM", "AMD", "BAC", "CAT", "GD"] * 6:  # 30 page loads and lookups
    at = AppTest.from_file("/app/dashboard/app.py", default_timeout=60).run()
    at.text_input[0].input(ticker)
    at.button[0].click().run()
    ok += 0 if at.exception else 1
print("lookups without exception:", ok, "of 30")
