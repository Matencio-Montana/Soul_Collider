"""See data.json in 3D, with every detected pair meeting. A starting point for the real visual.

Run: uv run --locked python -m pipeline.preview
Writes .preview/index.html and opens it. The page itself is pipeline/preview.html.
"""
import json
import webbrowser
from datetime import timedelta
from pathlib import Path

import numpy as np
from plotly.offline import get_plotlyjs
from sklearn.decomposition import PCA

from pipeline.collisions import DATA, load_world
from pipeline.paths import smooth, topic_positions
from pipeline.people import WEEKS

AHEAD = 8  # weeks of prediction
OUT = DATA.parent / ".preview" / "index.html"


def page_data(world, vecs):
    spots = topic_positions(world.data["bank"], vecs)
    past, ahead = np.arange(-WEEKS, 1), np.arange(1, AHEAD + 1)
    tracks = []
    for posts in world.posts.values():
        x, v = smooth([w for w, _ in posts], spots[[i for _, i in posts]], past)
        tracks.append(np.vstack([x, x[-1] + np.outer(ahead, v[-1])]))
    tracks = np.array(tracks)
    dims = tracks.shape[2]
    # Fit on the past only, like make_data, so the picture matches `traj`.
    flat = PCA(3, svd_solver="full").fit(tracks[:, :len(past)].reshape(-1, dims))
    xyz = flat.transform(tracks.reshape(-1, dims)).reshape(len(tracks), -1, 3)

    bank = {b["id"]: b for b in world.data["bank"]}
    pairs = []
    for c in world.data["collisions"]:
        if c.get("kind") == "near_miss":  # only a "what if", not a detected pair
            continue
        a, b = world.ids.index(c["a"]), world.ids.index(c["b"])
        pairs.append({
            "a": a, "b": b, "na": world.names[c["a"]], "nb": world.names[c["b"]],
            "meet": c["meet_before"], "reason": c["reason"],
            "ea": [bank[i] for i in c["evidence"]["a"]],
            "eb": [bank[i] for i in c["evidence"]["b"]],
            # Real distance, not the 3D one: two dots can look close and not be.
            "dist": np.linalg.norm(tracks[a] - tracks[b], axis=1).round(4).tolist(),
        })
    return {
        "xyz": xyz.round(4).tolist(),
        "names": [world.names[i] for i in world.ids],
        "pairs": pairs,
        "days": [f"{world.now + timedelta(weeks=int(w)):%d %b %Y}" for w in [*past, *ahead]],
    }


def main():
    data = page_data(load_world(), np.load(DATA / "bank_vecs.npy"))
    if not data["pairs"]:
        raise SystemExit("No collisions in data.json. Run pipeline.make_data first.")
    page = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    page = page.replace("__DATA__", json.dumps(data).replace("</", "<\\/"))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(page.replace("__PLOTLY__", get_plotlyjs()), encoding="utf-8", newline="\n")
    print(f"written: {OUT}")
    webbrowser.open(OUT.as_uri())


if __name__ == "__main__":
    main()
