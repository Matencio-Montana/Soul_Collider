# Tech stack

Everyone uses the versions below. They are pinned in `pyproject.toml` and `uv.lock`, so never install packages by hand.

## Setup

1. Install uv 0.13.16 (it also installs the right Python for you):

   Windows (PowerShell):
   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/0.13.16/install.ps1 | iex"
   ```
   macOS / Linux:
   ```bash
   curl -LsSf https://astral.sh/uv/0.13.16/install.sh | sh
   ```

2. Open a new terminal in the repo, install and check:
   ```bash
   uv sync --locked
   uv run --locked python check_setup.py
   ```

3. Sign in (needed by part A only):
   - **Claude:** `ant auth login` if you have Anthropic's `ant` command-line tool. Otherwise copy `.env.example` to `.env` and put an API key in it.
   - **Modal:** `uv run modal setup`

Run everything with `uv run --locked python <file>`.

## What we use

| Job | Tool | Version |
|---|---|---|
| Language | Python | 3.13.18 |
| Packages and environment | uv | 0.13.16 |
| Agent, topic bank, "why now" text | Claude API, `anthropic` SDK | 2.21.0 |
| Claude model | `claude-opus-5-5` | set in `config.py` |
| Cloud GPU for embeddings | Modal | 1.7.0 |
| Embeddings | `paraphrase-multilingual-MiniLM-L12-v2` (384 numbers per post) | commit set in `config.py` |
| Embedding libraries | sentence-transformers / transformers / PyTorch | 6.3.0 / 5.27.1 / 2.15.0 |
| Maths, smoothing, splines | NumPy / SciPy | 2.5.5 / 1.18.1 |
| PCA | scikit-learn | 1.10.0 |
| Demo page | HTML canvas and plain JavaScript | no library |
| Backup 3D view | Plotly | 7.2.0 |
| Tests | pytest | 9.2.0 |

- **Agent loop:** the `anthropic` SDK's tool runner, with our own Python functions as tools. No agent framework.
- **Storage:** plain files in `data/`, in the format described in [SCHEMA.md](SCHEMA.md). No database.
- **Visual:** one offline page, drawn on a canvas with plain JavaScript. `viz/page.py` puts the data from `data/data.json` into the page and writes `viz/out/demo.html`. Plotly is only used for the backup view (`pipeline.preview`). `viz/animation.py` holds the path maths the page uses, and still holds the earlier Plotly figure.

## Where things run

| Where | What |
|---|---|
| Laptop | Data generation, smoothing, collision detection, the "what if" search, Claude calls, visual |
| Modal | Embeddings only: T4 GPU for the post bank, parallel CPU containers for Find my match |

PyTorch is large, so it is not installed by default. To compute embeddings on a laptop if Modal is down:
```bash
uv sync --locked --group embed
```

Modal must build its image from the same lockfile:
```python
image = modal.Image.debian_slim(python_version="3.13").uv_sync(
    groups=["embed"], uv_version="0.13.16"
)
```

## Keeping results reproducible

- **Randomness:** use `np.random.default_rng(config.SEED)`. Never call `np.random.*` directly.
- **Embeddings:** always pass `revision=config.EMBED_REVISION` when loading the model.
- **Claude text is different on every run.** Generate it once, then commit `data/data.json` and `data/bank_vecs.npy`. Everyone works from those files.
- **"Now" is `meta.now` in `data.json`**, never today's date.
- The last decimals can differ between computers, so compare numbers with a tolerance.

## Adding or changing a package

```bash
uv add "package==1.2.3"
```
Commit `pyproject.toml` and `uv.lock` together, and tell the other person to run `uv sync --locked`.

Never commit `.env` or any key.
