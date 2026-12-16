# Soul_Collider: hackathon rules for Claude

**Code freeze: 16:00 London time, Wednesday 16 December 2026.** We submit the GitHub repo and a 2-minute demo video.
A simple demo that works beats a better one that is unfinished.

Read first: [PIPELINE.md](PIPELINE.md) (what we build), [SCHEMA.md](SCHEMA.md) (data format), [STACK.md](STACK.md) (versions and setup).
For times and priorities, this file wins over PIPELINE.md and the 300-person target in SCHEMA.md.

## Checkpoints

Run `TZ=Europe/London date` (Bash) at the start of each task and compare with this table. If we are late, say so and cut from the list below.

| By | A: agent and data | B: visual and story |
|---|---|---|
| 14:00 | Signed in to Claude and Modal. Topic bank generated and committed. `data/data.json` has 50 people with posts | Visual reads a `data.json` file instead of making its own data |
| 14:30 | Embeddings, paths and detected collisions are in `data.json` | Intro card shows `reason` and `meet_before` |
| 15:00 | Claude agent runs: scan, pick, evidence, reason, intro | Visual works with A's real data |
| 15:20 | **Full demo works from start to finish, merged to `main`** | **Same** |
| 15:40 | Extras, one at a time. Then no new features | Same |
| 15:55 | README done, final push | Demo video recorded |

## Priorities

**Must work by 15:20**
1. Data for 50 people, embedded on Modal.
2. Computed collisions (never written by hand).
3. A Claude agent that uses tools and writes the "why now" reason from real posts.
4. 3D animation and intro card that read `data.json`.

**Extras, in this order, only once all of the above works**
1. One precomputed "what if" branch for a near-miss, shown as a ghost trail.
2. 300 people.
3. Trait slider that switches between precomputed branches.

**Already cut. Do not build:** 1000 people, UMAP, real WhatsApp sending, booking link, accounts, database, web backend.

If the "what if" branch is not ready by 15:40, remove it from the demo script.

## How to work

- Build the shortest version that runs end to end, then improve it.
- Stuck for 15 minutes: stop, say so, and use the fallback.
- Make small choices yourself and mention them in one line. Ask only if the answer changes the demo or the other person's work.
- No long design documents, big refactors or multi-agent workflows today.
- Test only what would break the demo: the collision maths and the format of `data.json`.
- Run the code before saying it works.

## Fallbacks

| Problem | Do this |
|---|---|
| Modal fails | Embed on the laptop: `uv sync --locked --group embed` |
| Model download drops | Retry. Once downloaded, it is cached |
| Claude API fails during the demo | Show the results saved in `data.json` |
| Real data is late | B continues with a small fake `data.json` in the same format |
| Live demo is risky | Play the recorded video |

## Rules that avoid lost time

- A owns `pipeline/` and `data/`. B owns `viz/`. Do not edit the other person's folder without asking.
- Tell the other person before changing SCHEMA.md or `config.py`.
- Save Claude's generated text and commit it. Never generate it again during the demo.
- Packages: `uv add "package==x.y.z"` only, then commit `pyproject.toml` and `uv.lock`.
- Work on a branch and commit every working step. `main` must always run. Ask before pushing to `main`.
- Never commit `.env` or keys.
- Say in the pitch that the people are simulated.

## Commands

```bash
uv sync --locked                          # install
uv run --locked python check_setup.py     # check this computer
uv run --locked python <file>             # run anything
uv run --locked pytest                    # tests, once there are some
```
