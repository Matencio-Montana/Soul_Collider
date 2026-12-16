# viz (B)

Build the demo page: `uv run --locked python viz/page.py` → `viz/out/demo.html` (offline, open in a browser).
It reads `data/data.json`, or `viz/fake/data.json` if that is missing. Use `--data <file>` for another file.

## When to merge `b-visual` into `main`

The branch only touches `viz/`, so it merges into `main` without conflicts.
The page already runs on A's current `data/data.json` (50 people, 6 collisions, no JS errors).

Merge once A's agent has filled `reason` in `data/data.json` (today every card shows "reason pending"):

1. A pushes `data.json` with `reason` filled for each collision.
2. B runs `viz/page.py` on it and checks the intro cards.
3. Merge `b-visual` into `main`. **Deadline: 15:20 London.** If `reason` is still empty at 15:15, merge anyway: the card handles it.

`branches` is empty for now, so ghost trails (extra) wait until A adds one.
