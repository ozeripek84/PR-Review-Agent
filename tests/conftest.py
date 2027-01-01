import pytest
from langchain_core.messages import AIMessage
from prs import DEV

from pr_review.review import Experiment, Reading, Suspicion, Suspicions


class Scripted:
    """A language model with prepared answers, one list for each form."""

    def __init__(self, suspicions=(), experiments=(), values=("0",) * 9):
        self.suspicions, self.experiments, self.seen = list(suspicions), list(experiments), []
        self.values = list(values)

    def with_structured_output(self, schema, include_raw):
        outer = self

        class Form:
            def invoke(self, messages):
                outer.seen.append((schema, messages[-1][1]))
                if schema is Suspicions:
                    found = [Suspicion(line=n, problem=p, example="") for n, p in outer.suspicions]
                    parsed = Suspicions(suspicions=found)
                elif schema is Experiment:
                    setup, look_at = outer.experiments.pop(0)
                    parsed = Experiment(setup=setup, look_at=look_at)
                else:
                    assert schema is Reading
                    parsed = Reading(reason="", value=outer.values.pop(0))
                return {"parsed": parsed, "raw": AIMessage("")}

        return Form()


@pytest.fixture
def scripted():
    return Scripted


@pytest.fixture
def free_delivery():
    """Pull request p1: free delivery from 50 euros. The bug: > instead of >=."""
    return DEV[0]
