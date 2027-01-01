# PR Review Agent

A robot that comments on every pull request is soon ignored, because most of its comments are wrong. This one may only speak if it can prove what it says: every comment comes with a small test that fails on the new code. A person reads the comment and the test, and only then is it posted.

It is built with LangGraph and measured with a small open model (`qwen3.5:9b`) on free GitHub runners. Nothing here needs an API key.

```mermaid
flowchart LR
    P([pull request]) --> R[read<br/>which functions changed?]
    R --> S[suspect<br/><i>model</i>]
    S -->|nothing| Q([silence])
    S --> E[set up an experiment<br/><i>model</i>]
    E --> X[run it in the sandbox<br/>what does the code give?]
    X --> J[what was promised?<br/><i>model, without the code</i>]
    J -->|the same| E
    J -->|not clear, or nobody promised this| E
    J -->|something else| T[write the test<br/>it has to fail]
    T --> A{{a person<br/>says yes}}
    A --> C([comment on GitHub])
    J -->|no proof after three tries| Q
```

The model suspects, chooses an input, and reads the promise. Code runs the program, compares the two values and writes the test.

## Results

20 pull requests to an invented library for a parcel service. Every one exists twice: a clean twin, and one with a single planted bug such as `<` in place of `<=`. For every pair a hidden test makes sure that the clean twin is right and that the other one is wrong. The reviewers never see that test. This is the **second exam**: I wrote it after repairing the faults that the [first one](#there-were-two-exams) had shown, and before the repaired agent ran.

A bug counts as found if a comment stands within three lines of it and names it, or if its test passes on the clean twin and fails on the other one. Everything else that a reviewer writes counts as a wrong comment.

<!-- main -->
| Reviewer | Bugs found, of 20 | 95% interval | Silent on a clean twin, of 20 | Wrong comments | Comments that are true | Seconds |
|---|---:|---:|---:|---:|---:|---:|
| **With proof** | 12 | 40% to 80% | 17 | 3 | 80% | 204 |
| The same agent without proof | 8 | 20% to 60% | 16 | 10 | 44% | 22 |
| One prompt with the whole diff | 16 | 60% to 95% | 8 | 17 | 48% | 27 |
<!-- /main -->

**The proof buys silence, not sharper eyes.** One prompt with the whole diff finds more bugs, 16 against 12. But it also complains about 12 of 20 clean changes, and every second comment is wrong. With proof, four of five comments are true and 17 of 20 clean changes stay without a comment. The price is time: more than three minutes per pull request in place of half a minute, on a machine without a graphics card.

So use the proof where people have stopped reading the robot. If a missed bug is worse than a false alarm, use the plain prompt.

The second row is the same program without the experiments. There the model is asked to be careful, because nobody checks what it suspects. In the first row it may be bold.

**Is the proof always right?** No. Of the tests that came with a comment about a real bug, <!-- tests -->
10 of 12
<!-- /tests --> would pass once the bug is repaired. The others point at the right place and expect a wrong value. That is why a person reads the comment before it is posted.

**Is it luck?** The run above uses temperature 0. Here are three more with temperature 0.7:

<!-- repeats -->
| Reviewer | Bugs found in each repeat | Silent on a clean twin | Wrong comments |
|---|---:|---:|---:|
| **With proof** | 8, 9, 11 | 17, 17, 17 | 4, 3, 4 |
| The same agent without proof | 11, 14, 10 | 10, 7, 12 | 18, 24, 20 |
| One prompt with the whole diff | 8, 14, 15 | 7, 6, 7 | 22, 20, 18 |
<!-- /repeats -->

<details>
<summary>Every pull request</summary>

<!-- prs -->
| Pull request | **With proof** | The same agent without proof | One prompt with the whole diff |
|---|---|---|---|
| Extra fee for the islands | missed | missed | found, 1 wrong |
| Split a bill between friends | found, 1 wrong | found | found, 1 wrong |
| The cheapest zone | found | missed | found, 1 wrong |
| Write prices for people | found | missed, 2 wrong | found, 1 wrong |
| The next working day | missed | missed, 1 wrong | found, 1 wrong |
| How many days are left | missed | found, 1 wrong | found |
| The quarter of a year | found | found, 1 wrong | found, 1 wrong |
| Do two holidays overlap? | missed | missed | missed |
| Count the store room | found, 1 wrong | found | found, 1 wrong |
| What has to be ordered | found | missed, 1 wrong | missed, 2 wrong |
| Copy a store room for planning | missed | found | found, 1 wrong |
| Write a parcel number in groups | found | missed, 1 wrong | found |
| Are two names the same? | found | missed | missed |
| The first letters of a name | found, 1 wrong | missed | missed |
| The farthest stop | missed | missed | found, 5 wrong |
| Share stops between drivers | found | missed, 1 wrong | found |
| All places of a parcel | missed | found, 1 wrong | found |
| How many parcels are finished | missed | missed | found, 1 wrong |
| Only the heavy parcels | found | found, 1 wrong | found |
| Running total for the chart | found | found | found, 1 wrong |
<!-- /prs -->

</details>

<details>
<summary>Why the other bugs were missed</summary>

<!-- missed -->
| Pull request | What became of the suspicions |
|---|---|
| Extra fee for the islands | nothing was suspected |
| The next working day | line 25: the promise is kept |
| How many days are left | line 24: nobody promised this |
| Do two holidays overlap? | nothing was suspected |
| Copy a store room for planning | line 22: the readings do not agree |
| The farthest stop | nothing was suspected |
| All places of a parcel | line 29: the promise is kept |
| How many parcels are finished | line 27: the promise is kept |
<!-- /missed -->

</details>

All suspicions, experiments and comments are in [`evals/results`](evals/results).

## There were two exams

The first version was almost never wrong and almost always silent. It found 6 of 20 bugs, and I read what had become of the other 14. Three things stood in its way:

- **It was too shy.** The model was told that many changes have no bug, and then it often suspected nothing. Now it is told to always name the case that is most worth testing; the small model still returned nothing for three bugs of the second exam. A wrong suspicion costs a little time and no trust, because nobody sees it.
- **It gave up too early.** If two readings of the promise disagreed, the suspicion was dropped. Now the agent tries a simpler input.
- **It asked for an opinion.** An experiment such as `stops == [1, 2]` already holds an answer. Code now looks at the value of `stops` only.

After such a repair the first exam is no longer a fair test, because I have seen its answers. So I wrote a second one. Here is the first:

<!-- first -->
| Reviewer | Bugs found, of 20 | In the repeats | Silent on a clean twin, of 20 | In the repeats | Wrong comments |
|---|---:|---:|---:|---:|---:|
| With proof, first version | 6 | 10, 12, 9 | 20 | 18, 15, 15 | 0 |
| With proof, as it is now | 11 | 12 | 19 | 18 | 1 |
| The same agent without proof | 13 | 13, 17, 13 | 11 | 4, 5, 5 | 15 |
| One prompt with the whole diff | 18 | 13, 18, 16 | 3 | 7, 2, 0 | 20 |
<!-- /first -->

## Run it

You need [uv](https://docs.astral.sh/uv/), [Ollama](https://ollama.com) and the [GitHub program `gh`](https://cli.github.com), logged in.

```bash
ollama pull qwen3.5:9b
uv sync
uv run pr-review owner/repo 12
```

It fetches the pull request, shows its comments with their tests, and asks before it posts anything. It works for Python code whose functions say in a docstring what they do.

**In your own repository:** copy [`review.yml`](.github/workflows/review.yml) and create an environment named `post-review` with yourself as a required reviewer. The first job runs code from the pull request and may only read. The second job may write, and GitHub holds it until you press the button.

`uv run pytest` runs the tests without a model. `uv run python evals/run.py --system proof --set dev` measures the development set, and `uv run python evals/report.py` fills the tables of this page.

**A hosted model instead:** set `LLM_PROVIDER`, `LLM_qwen3.5:9b` and the key in the environment, see [`.env.example`](.env.example). I have not measured a hosted model.

**Learn how it works:** [`walkthrough.ipynb`](walkthrough.ipynb) builds a smaller version step by step, with every function explained in plain words.

## Decisions

**The model that judges does not see the code.** In the first version it did, and it took the buggy result for the right one. Now it gets the docstring, the description and the call, and says what the answer has to be.

**Three readings, two have to agree.** The same question is asked with the facts in another order. If no value is named twice, the agent tries a simpler input.

**The old code is asked as well.** If a function behaved the same before the change, the pull request did not break it, and there is no comment.

**An error in the test is not a bug.** A wrong import or a misspelled name makes a test fail too. The sandbox tells the two apart.

**It only comments.** It never approves a pull request and never blocks one.

## What did not work at first

- I asked the model for a whole test. It suspected the right thing and then wrote a wrong value into the test. Now it writes only the input.
- The form had one box for the experiment, and the model filled it with its thoughts. Now there is a box for the reason and a box for the call.
- A box for "any value" was declared as text, and the model wrote half a bracket into it. Now it may write a number or a list as it is.

## Limits

- Only Python, and only functions that can be called with plain values. A bug that needs a database or a network is out of reach.
- Without a docstring or a description there is no promise, and the agent is silent.
- The sandbox is a fence and not a wall: a time limit, no secrets and a copy of the code, but the same user. Run it on a fresh machine, as the workflow does.
- One planted bug in a small change is easier than real life. I wrote the pull requests and the bugs myself.

## Sources

The library and all pull requests are made by me and are free to use under the [MIT licence](LICENSE), like the code. Model: [Qwen 3.5](https://ollama.com/library/qwen3.5).

This is an independent portfolio project. It is not the system or the data of any employer.
