# viz (B)

Build the demo page: `uv run --locked python viz/page.py`, then open `viz/out/demo.html` in a browser. It is one file and works offline.

It reads `data/data.json`, or `viz/fake/data.json` if that is missing. Use `--data <file>` for another file.

The page has six steps: Idea, Paths, Meet, What if, Proof, Try it. Try it loads `match.html`, so also run `uv run --locked python viz/match.py`. Use the left and right arrow keys, or click **Next** or a step name. Space plays or pauses in Paths and What if.

| File | What it does |
|---|---|
| `page.py` | Prepares the data and puts it into the page |
| `page.html` | The page itself: canvas and plain JavaScript |
| `animation.py` | The path maths the page uses, and the earlier Plotly figure |
| `load.py` | Reads `data.json` |
