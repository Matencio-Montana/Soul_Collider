# viz (B)

Build the demo page: `uv run --locked python viz/page.py` → `viz/out/demo.html` (offline, open in a browser).
It reads `data/data.json`, or `viz/fake/data.json` if that is missing. Use `--data <file>` for another file.

Open the page, click **Play**, and choose a pair in the list to see its intro card. A pair without an intro shows "reason pending".
If `data.json` has a "what if" in `branches`, the page shows it too.
