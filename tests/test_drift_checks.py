"""The drift checks fail on the defects they exist for (Deployment DP-07-AC1). Each runs on a
small copy of the repository with one defect planted, and on the clean copy, which passes. The copy
holds the real scripts, requirement documents and acceptance index; the tests directory holds one
SYNTHETIC test file."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GOOD_TEST = 'import pytest\n\n@pytest.mark.req("FR-01-AC1")\ndef test_a():\n    pass\n'


def run(tree, *args):
    return subprocess.run([sys.executable, *args], cwd=tree, capture_output=True, text=True,
                          timeout=120)  # fmt: skip


@pytest.fixture
def tree(tmp_path):
    """A working copy: the documents, audits and scripts are copied (the checks change them), the
    rest of the repository is linked, and the tests directory holds one SYNTHETIC test file."""
    if not (ROOT / "docs").is_dir() or not (ROOT / ".github").is_dir():
        from requirement_support import not_tested

        not_tested("NEEDS REPO", "the test image does not hold docs, audits and .github")
    copy = tmp_path / "copy"
    copy.mkdir()
    skip = shutil.ignore_patterns("__pycache__")
    for name in ("docs", "audits", "scripts", ".github"):
        shutil.copytree(ROOT / name, copy / name, ignore=skip)
    for name in ("src", "README.md", "docker-compose.yml", "Dockerfile", "CLAUDE.md",
                 "Deterministic_audit.md"):  # fmt: skip
        if (ROOT / name).exists():
            (copy / name).symlink_to(ROOT / name)
    (copy / "tests").mkdir()
    (copy / "tests" / "test_a.py").write_text(GOOD_TEST, "utf-8")
    return copy


@pytest.mark.req("DP-07-AC1")
@pytest.mark.code("scripts/check_requirement_refs.py", "docs/tools/check_requirements.py")
def test_a_duplicate_id_and_a_test_with_an_unknown_reference_each_fail_their_check(tree):
    assert run(tree, "scripts/check_requirement_refs.py").returncode == 0
    assert run(tree, "docs/tools/check_requirements.py").returncode == 0
    (tree / "tests" / "test_a.py").write_text(
        GOOD_TEST.replace("FR-01-AC1", "FR-9999-AC1"), "utf-8"
    )
    failed = run(tree, "scripts/check_requirement_refs.py")
    assert failed.returncode == 1 and "unknown requirement reference FR-9999-AC1" in failed.stdout
    product = tree / "docs" / "requirements" / "product-requirements.md"
    rows = [ln for ln in product.read_text("utf-8").splitlines() if ln.startswith("| NFR-02 |")]
    assert len(rows) == 1
    product.write_text(product.read_text("utf-8") + "\n" + rows[0] + "\n", "utf-8")
    failed = run(tree, "docs/tools/check_requirements.py")
    assert failed.returncode == 1 and "NFR-02" in failed.stdout


@pytest.mark.req("DP-07-AC1")
@pytest.mark.code("audits/generate_traceability.py")
def test_a_stale_generated_file_differs_from_what_the_generator_writes_now(tree):
    assert run(tree, "audits/generate_traceability.py").returncode == 0
    generated = tree / "audits" / "requirements_traceability.md"
    first = generated.read_text("utf-8")
    assert run(tree, "audits/generate_traceability.py").returncode == 0
    assert generated.read_text("utf-8") == first  # the same input gives the same file
    generated.write_text(first + "\nedited by hand\n", "utf-8")  # a stale file
    assert run(tree, "audits/generate_traceability.py").returncode == 0
    assert generated.read_text("utf-8") == first  # the CI diff against the commit would show it


@pytest.mark.req("DP-07")  # the fourth defect of DP-07-AC1; the image of the tests has no git
@pytest.mark.code("scripts/check_commit_refs.py")
def test_a_code_commit_without_a_requirement_id_fails_and_one_with_an_id_passes(tree):
    if shutil.which("git") is None:
        from requirement_support import not_tested

        not_tested("NEEDS ENVIRONMENT", "git is not installed in this image")

    def git(*args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                       cwd=tree, check=True, capture_output=True)  # fmt: skip

    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "baseline")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tree, capture_output=True, text=True)
    (tree / ".github").mkdir()
    (tree / ".github" / "commit-refs-baseline").write_text(head.stdout, "utf-8")
    (tree / "src").mkdir()
    (tree / "src" / "x.py").write_text("X = 1\n", "utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "Change the code")
    failed = run(tree, "scripts/check_commit_refs.py")
    assert failed.returncode == 1 and "names no requirement ID" in failed.stdout
    bad = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tree, capture_output=True, text=True)
    (tree / ".github" / "commit-refs-baseline").write_text(bad.stdout, "utf-8")  # start after it
    (tree / "src" / "x.py").write_text("X = 2\n", "utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "Change the code again (FR-01)")
    assert run(tree, "scripts/check_commit_refs.py").returncode == 0
