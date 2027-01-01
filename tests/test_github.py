import json
import subprocess

import pytest

from pr_review import github

COMMENT = {
    "file": "a/price.py",
    "line": 7,
    "problem": "50 euros is not free.",
    "fact": "`f(50)` gives 4, it should give 0.",
    "test": "def test_it():\n    assert 0\n",
}


def test_the_review_neither_approves_nor_blocks():
    sent = github.payload("abc", [COMMENT])
    assert sent["event"] == "COMMENT" and sent["commit_id"] == "abc"
    assert sent["comments"][0]["path"] == "a/price.py" and sent["comments"][0]["line"] == 7
    assert sent["comments"][0]["body"].startswith("`f(50)` gives 4")
    assert "assert 0" in sent["comments"][0]["body"]


def _git(*args, cwd):
    who = ("-c", "user.name=t", "-c", "user.email=t@example.com")
    return subprocess.run(["git", *who, *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def hub(tmp_path, monkeypatch):
    """A pretend GitHub: a git repository on disk, and a `gh` that knows one pull request."""
    far = tmp_path / "far"
    far.mkdir()
    _git("init", "-b", "main", cwd=far)
    (far / "price.py").write_text("def price():\n    return 1\n")
    _git("add", ".", cwd=far)
    _git("commit", "-m", "one", cwd=far)
    _git("checkout", "-b", "change", cwd=far)
    (far / "price.py").write_text("def price():\n    return 2\n")
    _git("commit", "-am", "two", cwd=far)
    head = _git("rev-parse", "HEAD", cwd=far)
    _git("update-ref", "refs/pull/5/head", head, cwd=far)
    _git("checkout", "main", cwd=far)
    (far / "other.py").write_text("x = 1\n")  # main has moved on since, which is not part of the change
    _git("add", ".", cwd=far)
    _git("commit", "-m", "three", cwd=far)
    real, sent = github.run, []

    def run(*command, cwd=None, send=None):
        if command[:3] == ("gh", "pr", "view"):
            return json.dumps({"title": "T", "body": None, "baseRefName": "main", "headRefOid": head})
        if command[:3] == ("gh", "repo", "clone"):
            return real("git", "clone", "--quiet", str(far), command[4])
        if command[:2] == ("gh", "api"):
            sent.append((command[2], json.loads(send)))
            return ""
        return real(*command, cwd=cwd, send=send)

    monkeypatch.setattr(github, "run", run)
    return sent


def test_before_is_where_the_branch_started(hub, tmp_path):
    pr = github.fetch("me/it", 5, tmp_path)
    assert "return 1" in (tmp_path / "before" / "price.py").read_text()
    assert "return 2" in (tmp_path / "after" / "price.py").read_text()
    assert not (tmp_path / "before" / "other.py").exists()
    assert pr["body"] == ""


def test_saved_drafts_are_posted_later(hub, tmp_path, monkeypatch):
    draft = tmp_path / "drafts.json"
    draft.write_text(json.dumps({"repo": "me/it", "number": 5, "commit": "abc", "comments": [COMMENT]}))
    monkeypatch.setattr("sys.argv", ["pr-review", "--post", str(draft)])
    github.main()
    assert hub[0][0] == "repos/me/it/pulls/5/reviews" and len(hub[0][1]["comments"]) == 1


@pytest.mark.parametrize(("typed", "posts"), [("yes", 1), ("y", 0), ("", 0)])
def test_only_a_typed_yes_posts(hub, monkeypatch, typed, posts):
    class Graph:
        def __init__(self, post):
            self.post = post

        def invoke(self, given, thread):
            if isinstance(given, dict):
                return {"comments": [COMMENT]}
            if given.resume is True:
                self.post([COMMENT])

    monkeypatch.setattr(github, "build", lambda llm, post, saver: Graph(post))
    monkeypatch.setattr(github, "model", lambda: None)
    monkeypatch.setattr("builtins.input", lambda text: typed)
    monkeypatch.setattr("sys.argv", ["pr-review", "me/it", "5"])
    github.main()
    assert len(hub) == posts
