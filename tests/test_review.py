from build import build as put
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from pr_review.baselines import numbered
from pr_review.change import changed_functions
from pr_review.review import Proof, Verdict, build, review
from pr_review.sandbox import run_test

WRONG_TEST = """from parcelkit.pricing import delivery_price
def test_it():
    assert delivery_price(5000, 'home') == 7
"""
BROKEN = "from parcelkit.nowhere import thing\ndef test_it():\n    assert thing()\n"


def run(pr, buggy, model, tmp_path, **options):
    place = put(pr, buggy, tmp_path / "pr")
    return review(pr["title"], pr["body"], place["before"], place["after"], model, **options), place


def test_a_proven_bug_becomes_a_comment(scripted, free_delivery, tmp_path):
    model = scripted([(1, "50 euros exactly is not free")], [free_delivery["test"]])
    out, place = run(free_delivery, True, model, tmp_path)
    (comment,) = out["comments"]
    assert comment["file"] == "parcelkit/pricing.py" and "assert" in comment["output"]
    assert abs(comment["line"] - place["bug"]["first"]) <= 3


def test_the_same_suspicion_about_clean_code_is_dropped(scripted, free_delivery, tmp_path):
    model = scripted([(1, "50 euros exactly is not free")], [free_delivery["test"]] * 2)
    out, _ = run(free_delivery, False, model, tmp_path)
    assert out["comments"] == [] and out["dropped"][0]["why"] == "the test passed"


def test_an_unfair_test_is_dropped(scripted, free_delivery, tmp_path):
    out, _ = run(free_delivery, False, scripted([(1, "x")], [WRONG_TEST], fair=False), tmp_path)
    assert out["comments"] == [] and out["dropped"][0]["why"] == "the test expects too much"


def test_a_broken_test_gets_one_repair(scripted, free_delivery, tmp_path):
    model = scripted([(1, "50")], [BROKEN, free_delivery["test"]])
    out, _ = run(free_delivery, True, model, tmp_path)
    assert len(out["comments"]) == 1
    assert "did not run" in [text for schema, text in model.seen if schema is Proof][1]
    model = scripted([(1, "50")], [BROKEN, BROKEN])
    out, _ = run(free_delivery, True, model, tmp_path / "b")
    assert out["comments"] == [] and out["dropped"][0]["why"] == "no test that runs"


def test_without_proof_every_suspicion_is_a_comment(scripted, free_delivery, tmp_path):
    out, _ = run(free_delivery, False, scripted([(1, "a"), (2, "b")]), tmp_path, prove=False)
    assert len(out["comments"]) == 2


def test_nothing_is_posted_without_a_yes(scripted, free_delivery, tmp_path):
    place = put(free_delivery, True, tmp_path / "pr")
    start = {"title": "", "body": "", "before": str(place["before"]), "after": str(place["after"])}
    for n, (answer, posts) in enumerate([(False, 0), ("yes", 0), (True, 1)]):
        sent = []
        model = scripted([(1, "50")], [free_delivery["test"]])
        graph, thread = (
            build(model, sent.append, saver=InMemorySaver()),
            {"configurable": {"thread_id": str(n)}},
        )
        waiting = graph.invoke(start, thread)
        assert waiting["__interrupt__"] and sent == []
        graph.invoke(Command(resume=answer), thread)
        assert len(sent) == posts


def test_changed_functions_and_their_callers(tmp_path):
    from prs import TEST

    place = put(next(p for p in TEST if p["id"] == "t20"), True, tmp_path)
    found = {f.name: f for f in changed_functions(place["before"], place["after"])}
    assert list(found) == ["price"]  # the report was forgotten, so it is not in the diff
    assert any("turnover" in c for c in found["price"].callers)
    assert "grams" in found["price"].before


def test_the_sandbox_gives_no_secrets_away_and_has_a_limit(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "secret")
    test = "import os\ndef test_it():\n    assert 'GITHUB_TOKEN' not in os.environ\n"
    assert run_test(tmp_path, test).state == "passed"
    monkeypatch.setattr("pr_review.config.TEST_SECONDS", 2)
    assert run_test(tmp_path, "def test_it():\n    while True: pass\n").state == "timeout"
    assert run_test(tmp_path, "def test_it(:\n").state == "broken"


def test_line_numbers_of_a_diff(free_delivery, tmp_path):
    place = put(free_delivery, True, tmp_path)
    text = (place["after"] / "parcelkit/pricing.py").read_text().splitlines()
    for row in numbered(place["diff"]).splitlines():
        if row[:4].strip().isdigit():
            assert text[int(row[:4]) - 1] == row[6:]


def test_the_judge_never_sees_the_code(scripted, free_delivery, tmp_path):
    model = scripted([(1, "50")], [free_delivery["test"]])
    run(free_delivery, True, model, tmp_path)
    schema, text = model.seen[-1]
    assert schema is Verdict and "free for orders of 50 euros" in text and "order_cents > 5000" not in text
