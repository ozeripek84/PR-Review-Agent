import pytest
from langchain_core.messages import AIMessage
from prs import DEV

from pr_review.review import Proof, Suspicion, Suspicions, Verdict


class Scripted:
    """A language model with prepared answers, one list for each form."""

    def __init__(self, suspicions=(), proofs=(), fair=True):
        self.suspicions, self.proofs, self.fair, self.seen = list(suspicions), list(proofs), fair, []

    def with_structured_output(self, schema, include_raw):
        outer = self

        class Form:
            def invoke(self, messages):
                outer.seen.append((schema, messages[-1][1]))
                if schema is Suspicions:
                    found = [Suspicion(line=n, problem=p, example="") for n, p in outer.suspicions]
                    parsed = Suspicions(suspicions=found)
                elif schema is Proof:
                    parsed = Proof(test=outer.proofs.pop(0))
                else:
                    assert schema is Verdict
                    parsed = Verdict(reason="", passes=outer.fair)
                return {"parsed": parsed, "raw": AIMessage("")}

        return Form()


@pytest.fixture
def scripted():
    return Scripted


@pytest.fixture
def free_delivery():
    """Pull request p1: free delivery from 50 euros. The bug: > instead of >=."""
    return DEV[0]
