# Collision Detector — Track 03 (Matchmaker Agent)

> **Pitch:** People move through interest space. Our agent sees two trajectories converging and tells them *why they should meet now*, before they drift apart. A multiverse of counterfactual branches shows which small change would make two people collide.

**Track 03 brief:** build an agent that spots a reason two people should meet.
**Our answer:** the reason is a *collision*. That means a shared direction, a time window, and evidence taken from their own posts.

**Sponsors**
- **Claude:** agent brain, personas, "why now" reasons, counterfactual stories.
- **Modal:** embeddings, plus parallel multiverse branches with `.map()`.
- **Cognition:** we build with Windsurf / Devin. Say it in the pitch.
- **1soul:** input = a 1soul-style match or profile; output = a WhatsApp-style intro message. Ask the 1soul team for an API or sample matches. If they have none, simulate them and say so.

---

## Architecture

A Claude agent (tool use) runs the loop. The tools are Modal functions.

| Tool | What it does |
|---|---|
| `get_trajectories()` | Returns the smoothed trajectory x(t) of every person |
| `find_collisions(horizon)` | Ranks pairs by closest approach in the near future |
| `evidence(a, b, t)` | Finds the posts of A and B closest to their meeting point |
| `branch(person, trait, t0, n)` | Runs n counterfactual futures in parallel on Modal |
| `send_intro(a, b, reason)` | Sends the 1soul / WhatsApp-style intro card |

**Agent loop:** scan → pick the best collision → gather evidence → write "why now" → (optional) search the multiverse for near-misses → send the intro.

---

## Pipeline

**1. Data (Claude), scalable to N = 1000**
- Topic bank: Claude writes about 150 topics × 20 short posts (about 10 calls, run in parallel). Embed the bank once.
- People: each person is a random walk over topics. They start with 2–3 interests and drift each month toward neighbouring topics. Their posts are sampled from the bank and get timestamps.
- Plant about 10 collisions and near-misses by forcing converging drifts. A near-miss is a pair that collides only with a small change.
- N is a parameter: build with N = 50, switch to N = 1000 at 15:00.
- Format the profiles like a 1soul match. Output: `posts.json`.

**2. Embeddings (Modal)**
- Model: `paraphrase-multilingual-MiniLM-L12-v2` on a T4 GPU, with `.map()` over the posts.
- Output: one vector per post, plus its timestamp.

**3. Continuous trajectories**
- Gaussian kernel smoothing over time, in the full embedding space.
- Sample one point per day. This gives a smooth x(t) for each person.

**4. Collision detection (the physics)**
- Relative position: r = x_A − x_B. Relative velocity: v = dr/dt.
- Time of closest approach: t* = −(r·v)/|v|². Distance at that moment: d* = |r + v·t*|.
- Score each pair: small d*, t* within the next 1–8 weeks, and fast convergence.
- Scale: reduce to 50 dimensions with PCA first, then score all pairs with vectorized numpy (500k pairs at N = 1000, a few seconds). `find_collisions` returns only the top 10 to the agent.

**5. Reason to meet (Claude), the core of Track 03**
- Input: the evidence posts, the shared direction (v_A + v_B), t*, and d*.
- Output: a 2-sentence intro plus a suggested "meet before" date.
- Example: *"You've both been moving toward climbing and robot hands for 6 weeks. Meet before mid-January, before your paths split."*

**6. Multiverse = finding hidden reasons**
- **Live (fast):** trait vector = embed("deeply into X") − embed("neutral"). Add it to one person's velocity from time t0 on, controlled by a slider.
- **Story (Modal):** Claude rewrites that person's future posts with the trait. Re-embed them and run N branches in parallel.
- **Agent use:** for near-miss pairs, the agent searches for the trait that makes them collide. Example output: *"If A leans into X, they collide in 3 weeks."* That gives a second kind of reason to meet.

**7. Visual**
- Project with one PCA fit on all points (it is linear, so curves stay smooth). Try UMAP only if time allows.
- Use a cubic spline over t so the motion is continuous.
- Plotly 3D animation (WebGL): all N people form a faint point cloud. Only the top 5–10 pairs get comet trails.
- A line between two people glows as they get closer, and the collision point pulses.
- Multiverse branches appear as faded ghost trails fanning out from t0.
- Controls: a time slider and a trait slider.

**8. Output**
- A 1soul / WhatsApp-style card showing the intro and the reason.
- *Stretch (Track 02):* add a booking link before the "meet before" date.

---

## Split (2 people)

| Time (London) | A — Agent & ML | B — Visual & story |
|---|---|---|
| 12:10–12:25 | **Together:** fix the JSON schema, launch the topic-bank generation (step 1) | |
| 12:25–13:00 | Random-walk generator (N = 50), Modal embeddings, smoothing (steps 1–3) | 3D animation on fake trajectories (step 7) |
| 13:00–14:00 | Lunch | |
| 14:00–15:00 | Collisions, the Claude agent with its tools, `branch()` on Modal (steps 4, 6) | "Why now" prompt, intro card, sliders, ghost trails (steps 5, 7, 8) |
| 15:00–15:30 | **Integrate:** real data goes into the visual, end-to-end run, then **scale N = 50 → 1000** (fallback: 300) | |
| 15:30–16:00 | README, push the repo | Record the 2-minute demo |

**Shared JSON schema**
```json
{
  "people": [{"id": "A", "name": "...", "profile": "..."}],
  "posts": [{"person": "A", "t": "2026-03-04", "text": "...", "vec": [...]}],
  "traj": [{"person": "A", "t": "2026-03-04", "xyz": [0.1, 0.2, 0.3]}],
  "collisions": [{"a": "A", "b": "C", "t_star": "2027-01-12", "d_star": 0.08, "reason": "..."}]
}
```

**Rules**
- B starts on fake trajectories right away. Nobody waits for anybody.
- Fallback: if Modal blocks, compute embeddings and PCA locally. Keep Modal for `branch()`.
- Code freeze is at **16:00**. Submit the GitHub repo and the 2-minute demo.

## 2-minute demo script
1. (15s) The problem: matchmakers match on who you *are*. We match on where you're *going*.
2. (40s) The trajectories animate, a collision is detected, and the "why now" intro appears on the 1soul card.
3. (40s) Multiverse: slide a trait, the branches fan out, and a near-miss turns into a collision.
4. (25s) Stack: Claude agent, Modal for parallel branches, built with Cognition tools, ready for 1soul.