from build import build as put
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from pr_review.baselines import numbered
from pr_review.change import changed_functions
from pr_review.review import Proof, Reading, build, review, tidy, told, write_test
from pr_review.sandbox import run_test

FREE = ("", "delivery_price(5000, 'home')", "0")
WRONG = ("", "delivery_price(5000, 'home')", "7")
BROKEN = ("from parcelkit.nowhere import thing", "thing()", "0")


def run(pr, buggy, model, tmp_path, **options):
    place = put(pr, buggy, tmp_path / "pr")
    return review(pr["title"], pr["body"], place["before"], place["after"], model, **options), place


def test_a_proven_bug_becomes_a_comment(scripted, free_delivery, tmp_path):
    model = scripted([(1, "50 euros exactly is not free")], [FREE])
    out, place = run(free_delivery, True, model, tmp_path)
    (comment,) = out["comments"]
    assert comment["file"] == "parcelkit/pricing.py"
    assert comment["fact"] == "`delivery_price(5000, 'home')` gives 390, it should give 0."
    assert abs(comment["line"] - place["bug"]["first"]) <= 3


def test_the_same_suspicion_about_clean_code_is_dropped(scripted, free_delivery, tmp_path):
    model = scripted([(1, "50 euros exactly is not free")], [FREE] * 2)
    out, _ = run(free_delivery, False, model, tmp_path)
    assert out["comments"] == [] and out["dropped"][0]["why"] == "the test passed"


def test_both_readings_have_to_agree(scripted, free_delivery, tmp_path):
    out, _ = run(free_delivery, False, scripted([(1, "x")], [WRONG], value="0"), tmp_path / "a")
    assert out["comments"] == [] and out["dropped"][0]["why"] == "a second reading expects 0"
    out, _ = run(free_delivery, True, scripted([(1, "x")], [FREE], value="unknown"), tmp_path / "b")
    assert out["comments"] == [] and out["dropped"][0]["why"] == "nobody promised this"
    out, _ = run(free_delivery, True, scripted([(1, "x")], [FREE], value="2 - 2"), tmp_path / "c")
    assert len(out["comments"]) == 1  # the same value may be written in another way


def test_what_an_error_leaves_behind(tmp_path):
    from prs import DEV

    place = put(next(p for p in DEV if p["id"] == "p3"), True, tmp_path)
    setup = "a, b = Stock({'box': 1}), Stock()\nerror(lambda: a.move(b, 'box', 5))"
    done = run_test(place["after"], write_test("parcelkit.stock", setup, "b.items", "{}"))
    assert done.state == "failed" and told(done.output) == "{'box': 5}"


def test_a_broken_test_gets_one_repair(scripted, free_delivery, tmp_path):
    model = scripted([(1, "50")], [BROKEN, FREE])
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
        model = scripted([(1, "50")], [FREE])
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


def test_the_second_reading_sees_neither_the_code_nor_the_first_answer(scripted, free_delivery, tmp_path):
    model = scripted([(1, "50")], [("", "delivery_price(5000, 'home')", "12 - 12")])
    run(free_delivery, True, model, tmp_path)
    schema, text = model.seen[-1]
    assert schema is Reading and "free for orders of 50 euros" in text and "ZONES" in text
    assert "order_cents > 5000" not in text and "12 - 12" not in text and "ZONES[zone]" not in text


def test_slips_of_the_pen_are_repaired():
    def after(setup, look_at, expected):
        return tuple(tidy(Proof(setup=setup, look_at=look_at, expected=expected), "shares").model_dump().values())

    fine = ("", "shares({})", "{}")
    assert after(*fine) == fine
    assert after("", "error(lambda: shares({}))", "{}") == fine  # a value is expected, not an error
    assert after("shares({})", "1", "{}") == fine  # the call stood in the setup
    wrapped = ("", "error(lambda: shares({}))", "'ValueError'")
    assert after("", "shares({})", "ValueError") == after("", "shares({})", "ValueError('no')") == wrapped
    assert after(*wrapped) == wrapped
    assert after("", "error(lambda: shares({}))", "'no error'")[1].startswith("error(")
    left = ("s = Stock()\nerror(lambda: s.shares(5))", "s.items", "{}")
    assert after(*left) == left  # what an error left behind is a fair question
