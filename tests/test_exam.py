"""The exam is tested before anybody sits it: every hidden test tells the twins apart."""

import pytest
from build import build
from prs import DEV, TEST
from prs2 import TEST2

from pr_review.sandbox import run_test


@pytest.mark.parametrize("pr", DEV + TEST + TEST2, ids=lambda p: p["id"])
def test_the_hidden_test_tells_the_twins_apart(pr, tmp_path):
    clean, bad = build(pr, False, tmp_path / "clean"), build(pr, True, tmp_path / "bad")
    assert run_test(clean["after"], pr["test"]).state == "passed"
    assert run_test(bad["after"], pr["test"]).state == "failed"
    old = (clean["after"] / "tests" / "test_parcelkit.py").read_text()
    assert run_test(clean["after"], old).state == run_test(bad["after"], old).state == "passed"
    assert clean["bug"] is None and bad["bug"]["first"] >= 1
