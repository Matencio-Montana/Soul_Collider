# Recording the 2-minute demo

Total: 120 seconds. Speak slowly. The words in the table are enough, do not add more.

The demo is one page with five steps. **Right arrow** goes to the next step, **Left arrow** goes back. You can also click **Next**, or a step name at the top right. **Space** plays or pauses in steps 2 and 4.

## Script

| Time | Step | Do | Say |
|---|---|---|---|
| 0:00 to 0:15 (15s) | **1. Idea** | Nothing for 12 seconds. Then click **Start** | "Matchmakers pair people by who they are today. But people change. Soul Collider pairs people by where they are going. All the people here are simulated." |
| 0:15 to 0:35 (20s) | **2. Paths** | Nothing. It plays by itself for about 12 seconds | "This is Goran, and this is Sami. The space between their names is the distance between their interests. Six months ago, they shared none. Now both are moving towards theatre and singing. The dashed line is our prediction." |
| 0:35 to 0:55 (20s) | **3. Meet** | Press **Right arrow**. Point at "Meet before 21 January", then at the first sentence of the intro | "The maths finds who and when. Claude explains why. It has three tools: find pairs, read the posts, send the intro. If it did not read the posts first, our code refuses the intro. Here, sending is simulated." |
| 0:55 to 1:35 (40s) | **4. What if** | Press **Right arrow**. Let the first run finish: the names move apart. Then click **What if Quinn swapped AI ethics for astronomy?** and let it play | "Some people just miss each other. Here are Vera and Quinn. On their current paths, they never get close enough to be a match. So we ask: what if? What if Quinn swapped AI ethics for astronomy? One small change, and now they meet, around January 25th. This is calculated, not a story. It gives us a second kind of reason to introduce two people." |
| 1:35 to 2:00 (25s) | **5. Proof** | Press **Right arrow**. Stay here until the end | "Does it work? We hid 120 pairs in simulated data. It found 114, with no false pairs. We have not tested it on real people. Modal turns posts into vectors on a cloud GPU. The maths finds who and when. Claude explains why. Soul Collider: meet before your paths split." |

## Before recording

- [ ] You are on `main` with the latest version: `git switch main`, then `git pull`.
- [ ] The data is valid: `uv run --locked python -m pipeline.check_data` prints `OK`.
- [ ] The page is new: `uv run --locked python viz/page.py`, then open `viz/out/demo.html`.
- [ ] You went through all five steps once. Step 3 shows Claude's intro, and the button in step 4 works.
- [ ] The browser is full screen. Notifications are off. No `.env` file or key is on screen.
- [ ] You read the script aloud once with a timer.
- [ ] Last thing: reload the page with **F5**, so it starts again at step 1.

## If something fails

| Problem | Do this |
|---|---|
| The animation is slow | Close other programs, then reload with **F5** |
| The animation does not move | In step 2 or 4, press **Space**. If that does not help, reload with **F5** |
| You are on the wrong step or pair | Click the step name at the top right, or the pair button in step 2 |
| Claude's intro is missing | You have old data. See the warning about `git restore` below, then build the page again |
| Claude or the internet is down | Nothing to do. The intros are saved and the page works offline |
| The page does not work | Use the backup view: `uv run --locked python -m pipeline.preview` |
| You pass 2 minutes | Shorten step 4, not the start |

### If step 4 does not work

Skip it, and show a clip of the agent in the terminal instead. Record the clip **before** the main video. Writing all 6 intros took about 25 seconds.

```bash
uv run --locked python -m pipeline.agent --intros 6
```

Say: "Here is the agent at work. First, it finds pairs. Then it reads the posts of both people. Only then can it send an intro."

**Warning:** this command calls Claude, replaces the saved intros and removes the "what if". Put the committed data back straight after, then build the page again:

```bash
git restore data/data.json
```

`git restore` also deletes any other change to that file that is not committed. Check `git status` before you start.

## Questions judges may ask

**Is the data real?**
No. The people and their posting history are simulated, and Claude wrote the 384 posts they share. The embeddings, paths, meetings and predictions are really computed from those posts. The detector never sees which pairs we hid.

**How accurate is it?**
On 20 simulated datasets, it found 114 of 120 hidden pairs and reported 0 false pairs. On other random datasets it can report a few extra pairs. This shows that the method works on our simulation. It says nothing about real people, who are harder to predict.

**What does the space between the names mean?**
It is the distance between the two people's interests in the 3D view. The closer the names, the closer the interests.

**What does your code check in an intro?**
Two things: Claude read that pair's posts first, and the text is two sentences. It does not check that the text is true. That is why **Full intro and posts** in step 3 shows the posts behind each intro.

**What is Modal used for?**
Embeddings only. A T4 GPU on Modal turned each post into 384 numbers. We saved the result, so the demo does not need Modal. The rest of the maths runs on a laptop.

## Do not say

- That we run parallel branches on Modal. Modal does embeddings only.
- That it is accurate for real people. We never tested that.
- That our code checks that an intro is true. It checks only the two things above.
- That we used Cognition, unless a team member really used Windsurf or Devin.
- That we are connected to 1soul, or that messages are really sent. Sending is simulated.
