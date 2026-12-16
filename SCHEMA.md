# Shared data format

Agreed format between A (agent & ML, writes the data) and B (visual & story, reads it).
If you need to change it, tell the other person first.

## Files

| File | Content |
|---|---|
| `data/data.json` | Everything below |
| `data/bank_vecs.npy` | One 384-number vector per bank post, in the same order as `bank` |

## `data.json`

```json
{
  "meta": {"now": "2026-12-16", "start": "2026-06-16"},
  "people": [{"id": "p0001", "name": "...", "profile": "..."}],
  "bank": [{"id": "b0001", "topic": "climbing", "text": "..."}],
  "posts": [{"person": "p0001", "t": "2026-07-04", "bank_id": "b0001"}],
  "traj": [{"person": "p0001", "t": "2026-07-04", "xyz": [0.1, 0.2, 0.3]}],
  "collisions": [{
    "id": "c01", "a": "p0001", "b": "p0003",
    "t_star": "2027-01-12", "d_star": 0.08,
    "meet_before": "2027-01-10",
    "evidence": {"a": ["b0001"], "b": ["b0042"]},
    "reason": "..."
  }],
  "branches": [{
    "collision": "c01", "person": "p0001", "trait": "robotics", "t0": "2026-12-16",
    "traj": [{"t": "2026-12-23", "xyz": [0.1, 0.2, 0.3]}],
    "t_star": "2027-01-05", "d_star": 0.05
  }]
}
```

The values above are examples.

## Fields

| Block | Meaning |
|---|---|
| `meta` | `now` is today in the simulation, `start` is the first day of history |
| `people` | One entry per person |
| `bank` | Ready-made posts written by Claude (about 150 topics × 20 posts) |
| `posts` | Who posted which bank post, and when |
| `traj` | Past position of each person, one point per week, for display |
| `collisions` | Top pairs found by the detector, best first |
| `branches` | "What if" futures: one person gets a new trait from `t0` |

## Rules

- Dates are `YYYY-MM-DD`.
- People IDs are `p0001`, bank IDs are `b0001`, collision IDs are `c01`.
- `xyz` is **for display only**. `t_star` and `d_star` are computed in 50 dimensions (PCA).
- `traj` and `branches` use the same 3D projection, otherwise the ghost trails will not line up.
- `evidence` never shows the same bank post for both people.
- Collisions are **computed**, never written by hand. The planted pairs in the fake data are not part of this file.
- Demo target: 300 people. 1000 is a bonus.
