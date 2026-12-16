# Soul Collider

**Matchmakers pair people by who they are. We pair them by where they are going.**

People's interests move over time. Soul Collider spots two people whose interests are about to meet, and a Claude agent tells them why they should meet now, before they drift apart.

Built for Track 03 (Matchmaker Agent).

## See it

Install [uv](https://docs.astral.sh/uv/) 0.13.16 (one command, in [STACK.md](STACK.md)), then:

```bash
uv sync --locked
uv run --locked python viz/page.py
```

Then open `viz/out/demo.html` in a browser, click **Start**, and use the left and right arrow keys to move through the five steps. The space between two names is the distance between their interests in the 3D view, so the names slide together as their interests converge.

For the second page, also run `uv run --locked python viz/match.py`. Then **Try it yourself** on the last step opens it: all matches, a profile from a simulated inbox, and **Find my match**, a replay of saved agent runs.

No account, key or internet connection is needed to view the page.

**Backup view:** `uv run --locked python -m pipeline.preview` builds a simpler 3D view and opens it in your browser.

## How it works

1. **Posts become positions.** Each post is turned into a vector on a Modal GPU. Posts about similar things end up close together.
2. **Positions become paths.** We smooth each person's posts over time, which gives where they are today and which way they are heading.
3. **Paths become collisions.** For every pair, we calculate when they will be closest and how close they will get: `t* = -(r·v) / |v|²`, where `r` is the gap between them and `v` is how fast it changes. We keep pairs that meet in the next 1 to 8 weeks.
4. **Claude finds the reason.** The agent scans the pairs, picks the best ones, reads both people's posts, and writes a two-sentence intro with a "meet before" date.

The maths finds who and when. Claude explains why.

**What if?** Some pairs only just miss each other. `pipeline.branch` looks for one small change, a different side interest for one person, that turns a near-miss into a meeting. This is calculated, not written by Claude.

## The agent

Claude decides what to do next using three tools:

| Tool | What it does |
|---|---|
| `find_collisions` | Lists the pairs that are about to meet |
| `get_evidence` | Reads both people's profiles and the posts that bring them together |
| `send_intro` | Checks the intro and shows it as a message card |

`send_intro` refuses an intro if Claude has not read that pair's posts first, or if the text is not two sentences. Claude then has to fix it.

To run it, sign in to Claude as described in [STACK.md](STACK.md), then:

```bash
uv run --locked python -m pipeline.agent --intros 6
```

The intros saved in `data/data.json` come from a real run: `claude-opus-5-5` wrote all 6 intros in under a minute. A new run replaces them and removes the "what if", so run `pipeline.branch` again afterwards.

## How well it works

We hid pairs with converging interests in simulated data, then checked whether the detector found them from the posts alone. On 20 new datasets of 50 people:

| Result | |
|---|---|
| Hidden pairs found | 114 of 120 |
| Other pairs reported by mistake | 0 |
| Typical error on the meeting date | 2 days (worst case 9) |

**What this does not show:** accuracy on real people. Simulated people post every day and drift steadily, so they are much easier to predict.

## What is simulated

- The people, their names and their posting history are made up.
- The 384 posts they share were written by Claude.
- Intros are shown on screen only. Nothing is sent to anyone.

The embeddings, paths, collisions and predictions are all computed. The detector never sees the list of hidden pairs.

## Commands

| Command, after `uv run --locked` | What it does |
|---|---|
| `python viz/page.py` | Build the demo page, `viz/out/demo.html` |
| `python -m pipeline.make_data` | Rebuild the simulated data. Uses Modal only if the posts changed. Stops if Claude's intros are saved; `--force` erases them |
| `python -m pipeline.collisions` | Print the detected pairs |
| `python -m pipeline.agent` | Let Claude write the intros |
| `python -m pipeline.branch` | Find one "what if": a small change that turns a near-miss into a meeting |
| `python -m pipeline.preview` | Open the simpler backup view |
| `python -m pipeline.check_data` | Check that `data.json` is valid |
| `pytest` | Run the tests |

## Built with

- **Claude** (`claude-opus-5-5`): the agent and its intros
- **Modal**: embeddings on a cloud GPU (T4), and parallel CPU containers that embed the test posts for Find my match
- **Python, NumPy, scikit-learn**: paths and detection
- **Canvas and plain JavaScript**: the demo page (Plotly is only used for the backup view)

More detail: [PIPELINE.md](PIPELINE.md) (original plan, some parts were cut), [SCHEMA.md](SCHEMA.md) (data format), [STACK.md](STACK.md) (exact versions).
