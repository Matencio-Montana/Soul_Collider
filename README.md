# Soul Collider

**Matchmakers pair people by who they are. We pair them by where they are going.**

People's interests move over time. Soul Collider spots two people whose interests are about to meet, and a Claude agent tells them why they should meet now, before they drift apart.

Built for Track 03 (Matchmaker Agent).

## See it

Install [uv](https://docs.astral.sh/uv/) 0.13.16 (one command, in [STACK.md](STACK.md)), then:

```bash
uv sync --locked
uv run --locked python -m pipeline.preview
```

A 3D view opens in your browser. Each dot is a person. Click a pair to watch them move towards each other and meet. No account or key is needed.

## How it works

1. **Posts become positions.** Each post is turned into a vector on a Modal GPU. Posts about similar things end up close together.
2. **Positions become paths.** We smooth each person's posts over time, which gives where they are today and which way they are heading.
3. **Paths become collisions.** For every pair, we calculate when they will be closest and how close they will get: `t* = -(r·v) / |v|²`, where `r` is the gap between them and `v` is how fast it changes. We keep pairs that meet in the next 1 to 8 weeks.
4. **Claude finds the reason.** The agent scans the pairs, picks the best ones, reads both people's posts, and writes a two-sentence intro with a "meet before" date.

The maths finds who and when. Claude explains why.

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
uv run --locked python -m pipeline.agent --intros 3
```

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
| `python -m pipeline.make_data` | Rebuild the simulated data. Uses Modal only if the posts changed |
| `python -m pipeline.collisions` | Print the detected pairs |
| `python -m pipeline.agent` | Let Claude write the intros |
| `python -m pipeline.preview` | Open the 3D view |
| `python -m pipeline.check_data` | Check that `data.json` is valid |
| `pytest` | Run the tests |

## Built with

- **Claude** (`claude-opus-5-5`): the agent and its intros
- **Modal**: embeddings on a cloud GPU
- **Python, NumPy, scikit-learn, Plotly**: paths, detection and the 3D view

More detail: [PIPELINE.md](PIPELINE.md) (original plan), [SCHEMA.md](SCHEMA.md) (data format), [STACK.md](STACK.md) (exact versions).
