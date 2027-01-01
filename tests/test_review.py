from build import build as put
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from prs import DEV

from pr_review.baselines import numbered
from pr_review.change import changed_functions
from pr_review.review import Experiment, Reading, as_python, build, review, tidy, told, write_test
from pr_review.sandbox import run_test

FREE = ("", "delivery_price(5000, 'home')")
PAID = ("", "delivery_price(4999, 'home')")
BROKEN = ("from parcelkit.nowhere import thing", "thing()")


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
    out, _ = run(free_delivery, False, scripted([(1, "50 euros exactly is not free")], [FREE] * 3), tmp_path)
    assert out["comments"] == [] and out["dropped"][0]["why"] == "the promise is kept"


def test_the_readings_decide_and_have_to_agree(scripted, free_delivery, tmp_path):
    def why(values, folder, buggy=True):
        out, _ = run(free_delivery, buggy, scripted([(1, "x")], [FREE] * 3, values), tmp_path / folder)
        return out["dropped"][0]["why"] if out["dropped"] else "comment"

    assert why(["0", "2 - 2"], "a") == "comment"  # the same value may be written in another way
    assert why(["0", "7", "0"], "b") == "comment"  # two of three
    assert why(["0", "7", "390"] * 3, "c") == "the readings do not agree"
    assert why(["7", "0", "0"] * 3, "d", buggy=False) == "the promise is kept"  # one wrong reading is not enough
    assert why(["no promise"] * 6, "e") == "nobody promised this"
    assert why(["a positive number"] * 6, "f") == "nobody promised this"


def test_an_input_without_a_bug_leads_to_another_one(scripted, free_delivery, tmp_path):
    model = scripted([(1, "50")], [PAID, FREE], ["390", "0", "0"])
    out, _ = run(free_delivery, True, model, tmp_path)
    assert len(out["comments"]) == 1


def test_a_setup_that_crashes_proves_nothing(scripted, free_delivery, tmp_path):
    bad = ("zone = ZONES['moon']", "delivery_price(5000, zone)")
    out, _ = run(free_delivery, True, scripted([(1, "50")], [bad] * 3), tmp_path)
    assert out["comments"] == [] and out["dropped"][0]["why"] == "no experiment that runs"
    out, _ = run(free_delivery, True, scripted([(1, "50")], [("", "delivery_price(None, 'home')")] * 3), tmp_path / "b")
    assert out["dropped"][0]["why"] == "no experiment that runs"  # nobody calls it with None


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
    assert "did not run" in [text for schema, text in model.seen if schema is Experiment][1]
    model = scripted([(1, "50")], [BROKEN] * 3)
    out, _ = run(free_delivery, True, model, tmp_path / "b")
    assert out["comments"] == [] and out["dropped"][0]["why"] == "no experiment that runs"


def test_a_look_at_something_that_does_not_exist_proves_nothing(scripted, tmp_path):
    place = put(DEV[2], True, tmp_path)
    setup = "a, b = Stock({'box': 1}), Stock()\nerror(lambda: a.move(b, 'box', 5))"
    model = scripted([(21, "adds first")], [(setup, "b.coins"), (setup, "b.items")], [{}, {}])
    out = review("t", "b", place["before"], place["after"], model)
    assert out["comments"][0]["fact"].endswith("`b.items` gives {'box': 5}, it should give {}.")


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


def test_the_readings_see_neither_the_code_nor_what_it_gives(scripted, free_delivery, tmp_path):
    model = scripted([(1, "50")], [FREE])
    run(free_delivery, True, model, tmp_path)
    readings = [text for schema, text in model.seen if schema is Reading]
    assert len(readings) == 2
    for text in readings:
        assert "free for orders of 50 euros" in text and "ZONES" in text
        assert "order_cents > 5000" not in text and "The program gives" not in text and "ZONES[zone]" not in text


def test_slips_of_the_pen_are_repaired():
    def after(setup, look_at):
        return tuple(tidy(Experiment(setup=setup, look_at=look_at), "shares").model_dump().values())

    fine = ("", "shares({})")
    assert after(*fine) == after("", "error(lambda: shares({}))") == after("shares({})", "1") == fine
    assert after("", "shares({}) == {}") == fine  # the value is asked for, not an opinion about it
    left = ("s = Stock()\nerror(lambda: s.shares(5))", "s.items")
    assert after(*left) == left  # what an error left behind is a fair question


def test_values_of_a_reading():
    assert as_python("ValueError('not enough')") == as_python("'ValueError'") == "'ValueError'"
    assert as_python("unknown") == "'unknown'" and as_python("True") == "True"
    assert as_python(390) == "390" and as_python([3, 2]) == "[3, 2]" and as_python(None) == "None"
    assert as_python('{"reason": "both days", "value": 2}') == as_python({"days": 2}, "days") == "2"
    assert as_python({"home": 1.0}, "shares") == "{'home': 1.0}" and as_python("int") == "" and as_python("{2}") == "2"
    assert as_python("No promise.") == as_python("a non-zero integer") == ""
    assert "approx(" in write_test("m", "", "f()", "{'a': 0.33}") and "approx(" not in write_test("m", "", "f()", "33")
