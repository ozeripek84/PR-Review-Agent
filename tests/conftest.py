import pytest
from langchain_core.messages import AIMessage
from prs import DEV

from pr_review.review import Proof, Reading, Suspicion, Suspicions


class Scripted:
    """A language model with prepared answers, one list for each form."""

    def __init__(self, suspicions=(), proofs=(), value="0", promised=True):
        self.suspicions, self.proofs, self.seen = list(suspicions), list(proofs), []
        self.value, self.promised = value, promised

    def with_structured_output(self, schema, include_raw):
        outer = self

        class Form:
            def invoke(self, messages):
                outer.seen.append((schema, messages[-1][1]))
                if schema is Suspicions:
                    found = [Suspicion(line=n, problem=p, example="") for n, p in outer.suspicions]
                    parsed = Suspicions(suspicions=found)
                elif schema is Proof:
                    parsed = Proof(**dict(zip(("setup", "look_at", "expected"), outer.proofs.pop(0), strict=True)))
                else:
                    assert schema is Reading
                    parsed = Reading(reason="", promised=outer.promised, value=outer.value)
                return {"parsed": parsed, "raw": AIMessage("")}

        return Form()


@pytest.fixture
def scripted():
    return Scripted


@pytest.fixture
def free_delivery():
    """Pull request p1: free delivery from 50 euros. The bug: > instead of >=."""
    return DEV[0]
