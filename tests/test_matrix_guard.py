"""A guard on the tests themselves (Project-Wide DO-03). The audit of 28 November 2026 found
checks that had a real test and also a placeholder, and two unmet checks counted as tested.
"""

import ast
from pathlib import Path

import pytest

TESTS = Path(__file__).parent


def _kinds():
    """{acceptance check: kinds of the tests that name it}: real, placeholder or xfail."""
    found: dict[str, set[str]] = {}
    for path in sorted(TESTS.glob("test_*.py")):
        for node in ast.parse(path.read_text("utf-8")).body:
            if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_"):
                continue
            marks = [d for d in node.decorator_list if isinstance(d, ast.Call)]
            body = [
                s for s in node.body
                if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))
            ]  # fmt: skip
            kind = "real"
            if len(body) == 1 and ast.unparse(body[0]).startswith("not_tested("):
                kind = "placeholder"
            if any(ast.unparse(d.func).endswith("mark.xfail") for d in marks):
                kind = "xfail"
            for d in marks:
                if ast.unparse(d.func).endswith("mark.req"):
                    for arg in d.args:
                        if isinstance(arg, ast.Constant) and "-AC" in str(arg.value):
                            found.setdefault(str(arg.value), set()).add(kind)
    return found


@pytest.mark.req("DO-03")
@pytest.mark.code("tests")
def test_no_check_has_a_real_test_beside_a_placeholder_or_an_expected_failure():
    kinds = _kinds()
    assert len(kinds) > 500  # the tests were read
    assert sorted(ref for ref, k in kinds.items() if "real" in k and len(k) > 1) == []
