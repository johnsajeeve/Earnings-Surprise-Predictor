"""Packaging checks for the dashboard (Frontend UX-08, UX-10, UX-11).

The live checks need the stack running (`docker compose up -d --wait`), like the other stack tests.
"""

import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

import pytest

from requirement_support import repo_path

DASHBOARD_URL = os.environ.get("TEST_DASHBOARD_URL", "http://dashboard:8501")
OPTION = "browser.gatherUsageStats"


def _option(env_value):
    """The value `streamlit config show` resolves for usage statistics, as the server would."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("STREAMLIT_")}
    if env_value is not None:
        env["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = env_value
    out = subprocess.run(
        [sys.executable, "-m", "streamlit", "config", "show"],
        env=env, cwd="/tmp", capture_output=True, text=True, check=True,
    )  # fmt: skip
    line = re.search(r"^#? ?gatherUsageStats = (\w+)$", out.stdout, re.M)
    assert line, "the option is listed"
    return line.group(1)


def _get(path):
    try:
        with urllib.request.urlopen(DASHBOARD_URL + path, timeout=10) as response:
            return response.status, response.read().decode()
    except urllib.error.URLError as err:
        pytest.fail(f"dashboard not reachable at {DASHBOARD_URL}: {err}")


@pytest.mark.req("UX-08-AC1")
@pytest.mark.code("Dockerfile", "docker-compose.yml")
def test_usage_statistics_are_off_where_the_dashboard_runs():
    # Checked, not assumed: with nothing set, the installed version has the option on.
    assert _option(None) == "true"
    assert _option("false") == "false"
    variable = "STREAMLIT_BROWSER_GATHER_USAGE_STATS"
    dockerfile = repo_path("Dockerfile").read_text("utf-8")
    stage = dockerfile.split("AS dashboard", 1)[1].split("\nFROM ", 1)[0]
    assert f"{variable}=false" in stage
    compose = repo_path("docker-compose.yml").read_text("utf-8")
    service = compose.split("\n  dashboard:", 1)[1].split("\nvolumes:", 1)[0]
    assert re.search(rf'{variable}: "false"', service)


@pytest.mark.req("UX-08-AC2")
@pytest.mark.code("src/dashboard/app.py", "src/dashboard/client.py")
def test_the_dashboard_source_and_the_served_page_load_no_outside_script():
    for path in repo_path("src/dashboard").glob("*.py"):
        source = path.read_text("utf-8")
        assert "<script" not in source.lower(), path.name
        assert "components.html" not in source and "components.iframe" not in source, path.name
        assert "unsafe_allow_html" not in source, path.name
    status, page = _get("/")
    assert status == 200
    sources = re.findall(r'<script[^>]*\ssrc="([^"]+)"', page)
    assert sources  # the page does load its own bundle, so the scan sees something
    assert [s for s in sources if re.match(r"(https?:)?//", s)] == []


@pytest.mark.req("UX-11-AC1")
@pytest.mark.code("docker-compose.yml", "Dockerfile", "requirements-dashboard.txt")
def test_the_dashboard_service_is_pinned_started_by_the_readme_command_and_healthy():
    readme = repo_path("README.md").read_text("utf-8")
    assert "docker compose up --build -d" in readme
    compose = repo_path("docker-compose.yml").read_text("utf-8")
    assert "\n  dashboard:" in compose and "/_stcore/health" in compose
    pins = repo_path("requirements-dashboard.txt").read_text("utf-8")
    assert re.search(r"^streamlit==\d+\.\d+\.\d+$", pins, re.M)
    pending = repo_path("requirements-pending.txt").read_text("utf-8").lower()
    assert not [ln for ln in pending.splitlines() if ln.startswith("streamlit")]  # only a note
    status, body = _get("/_stcore/health")
    assert status == 200 and body.strip() == "ok"


@pytest.mark.req("UX-10-AC1")
@pytest.mark.code("docs/usability-tasks.md")
def test_the_usability_task_script_is_on_file_dated_and_before_any_session():
    script = repo_path("docs/usability-tasks.md").read_text("utf-8")
    written = re.search(r"Written: (\d{1,2} \w+ 20\d\d)", script)
    assert written, "the script carries its date"
    for part in ("Task J1", "Task J2", "without help", "time to complete task J2"):
        assert part in script.replace("Time", "time"), part
    sessions = repo_path("docs/usability-tasks.md").parent / "usability-sessions"
    assert not sessions.exists() or not any(sessions.iterdir())  # no session precedes the script
