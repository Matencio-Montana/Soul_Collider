# Recording the 2-minute demo

Total: 120 seconds. Speak slowly. The words in the table are enough, do not add more.

## Script

| Time | Show | Do | Say |
|---|---|---|---|
| 0:00 to 0:15 (15s) | Demo page, start of the animation | Nothing yet | "Matchmakers pair people by who they are today. But people change. Soul Collider pairs people by where they are going. All the people here are simulated." |
| 0:15 to 0:35 (20s) | The dots and coloured pairs move | Click **Play**. Let it run to the end | "Each dot is a person. It moves when their posts change. The dashed lines are our prediction. Look at Goran and Sami. Six months ago, they shared no interests. Now both are moving towards theatre and singing." |
| 0:35 to 0:55 (20s) | Card of **Goran Silva + Sami Lindqvist** | Point at the intro, then at "Meet before 21 January" | "The maths finds who and when. Then our Claude agent reads their posts and explains why now. Goran has a lead role in community theatre. Sami is directing for the first time. Claude tells them to meet before January 21st." |
| 0:55 to 1:35 (40s) **Only if it is on `main` by 15:40** | Card and white trail of **What if: Vera Silva + Quinn Moreau** | Choose it in the list (the view zooms in). Drag the time slider to 16 Dec, "today", then click **Play** | "Some people just miss each other. Here are Quinn and Vera. On their current paths, they never get close enough to be a match. So we ask: what if? What if Quinn got into astronomy instead of AI ethics? The dotted line is Quinn without the change. The white line is Quinn with the change. One small change, and now they meet. This is calculated, not a story. It gives us a second kind of reason to introduce two people." |
| 1:35 to 2:00 (25s) | README, "How it works" | Scroll slowly | "Claude is the agent. It uses three tools: find pairs, read the evidence, send the intro. Modal turns the posts into vectors on a cloud GPU. The intro card is designed for a chat like 1soul. Today, sending is simulated. Soul Collider: meet before your paths split." |

### If the "what if" is not on `main` by 15:40

Use this row instead. Record the terminal part **before** the main video, as a separate clip.

| Time | Show | Do | Say |
|---|---|---|---|
| 0:55 to 1:35 (40s) | 15s: card of **Quinn Lindqvist + Tess Okafor**. 25s: the agent running in the terminal | Choose the pair in the list. Then play the clip | "Here is a second pair. Quinn and Tess both started posting about cooking and languages. Claude says: share a meal before January 19th. And here is the agent at work. First, it scans for pairs. Then it reads the posts of both people. Only then can it write an intro. If it skips the reading, our tool refuses the message. So every reason comes from real evidence in the posts." |

Command for the clip (writing all 6 took about 25 seconds):

```bash
uv run --locked python -m pipeline.agent --intros 6
```

This calls Claude, replaces the saved intros and removes the "what if". Put the committed data back straight after:

```bash
git restore data/data.json
```

`git restore` also deletes any other change to that file that is not committed. Check `git status` before you start.

## Before recording

- [ ] You are on `main` with the latest version: `git switch main`, then `git pull`.
- [ ] The data is valid: `uv run --locked python -m pipeline.check_data` prints `OK`.
- [ ] The page is new: `uv run --locked python viz/page.py`, then open `viz/out/demo.html`.
- [ ] The first card is Goran Silva + Sami Lindqvist, and it shows an intro, not "reason pending".
- [ ] The "what if" is in the list. If not, use the replacement row.
- [ ] You played the animation once to the end, then dragged the slider back to the start.
- [ ] Browser is full screen. Notifications are off. No `.env` file or key is on screen.
- [ ] You read the script aloud once with a timer.

## If something fails

| Problem | Do this |
|---|---|
| The animation is slow | Close other programs, or drag the slider by hand |
| **Play** does nothing | The animation is at the end. Drag the slider back to the start |
| The demo page does not work | Use the backup view: `uv run --locked python -m pipeline.preview` |
| A card says "reason pending" | You have old data. Run `git restore data/data.json`, then build the page again |
| Claude or the internet is down | Use the saved intros. The page works offline |
| You pass 2 minutes | Shorten the "what if" or its replacement, not the start |

## Questions judges may ask

**Is the data real?**
No. The people and their posting history are simulated, and Claude wrote the 384 posts they share. The embeddings, paths, meetings and predictions are really computed from those posts. The detector never sees which pairs we hid.

**How accurate is it?**
On 20 simulated datasets, it found 114 of 120 hidden pairs and reported 0 false pairs. This shows that the method works on our simulation. It says nothing about real people, who are harder to predict.

**What is Modal used for?**
Embeddings only. A T4 GPU on Modal turned each post into 384 numbers. We saved the result, so the demo does not need Modal. The rest of the maths runs on a laptop.

## Do not say

- That we run parallel branches on Modal. Modal does embeddings only.
- That it is accurate for real people. We never tested that.
- That we used Cognition, unless a team member really used Windsurf or Devin.
- That we are connected to 1soul. The card is designed for a 1soul-style chat, and sending is simulated.
