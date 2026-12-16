# Recording the 2-minute demo

Total: 120 seconds. Speak slowly. The words in the table are enough, do not add more.

The demo is two pages. **Part 1** (`demo.html`) shows how it works. **Part 2** (`match.html`) shows the product for a user. The button **Try it yourself** on the Proof step opens part 2.

In part 1, use **Right arrow**, **Next**, or a step name at the top right. We skip "What if" in the video, because Find my match shows the same idea.

## Script

| Time | Screen | Do | Say |
|---|---|---|---|
| 0:00 to 0:10 (10s) | **Idea** | At the end, click **Start** | "Matchmakers pair people by who they are today. Soul Collider pairs them by where they are going. All our people are simulated." |
| 0:10 to 0:28 (18s) | **Paths** | Nothing. It plays for about 12 seconds | "This is Goran, and this is Sami. The space between their names is the distance between their interests. Six months ago, they shared none. Now both are moving towards theatre and singing." |
| 0:28 to 0:44 (16s) | **Meet** | Press **Right arrow** | "The maths finds who and when. Claude explains why. It must read their posts before it can write the intro. Sending is simulated." |
| 0:44 to 1:00 (16s) | **Proof** | Click **Proof** at the top right. At the end, click **Try it yourself** | "In simulated data, we found 114 of 120 hidden pairs, with no false pairs. A Modal GPU embedded the posts. Now, what does a user see?" |
| 1:00 to 1:10 (10s) | **All matches** | Nothing. If the chat is hidden, press **F11** | "Here are all the people who are about to meet, and why." |
| 1:10 to 1:25 (15s) | **Create my profile** | Click the tab, then **Connect Gmail (simulated)**. It takes about 4 seconds | "This is Maya. Claude reads a simulated inbox and works out what Maya is into. The dot appears, but there is no match yet." |
| 1:25 to 2:00 (35s) | **Find my match** | Click the tab, keep **Zeke** and **Ben**, then click **Find my match**. It plays for about 20 seconds | "So what if you already like someone? Zeke likes Ben, but their paths don't meet. Claude suggests changes, and Modal tests them in parallel. Most fail. Then one works: less hiking, more woodworking, and they meet around January 12th. Claude writes a plan and a first message. This is a replay of a real run. Soul Collider: meet before your paths split." |

## Before recording

- [ ] You are on `main` with the latest version: `git switch main`, then `git pull`.
- [ ] The data is valid: `uv run --locked python -m pipeline.check_data` prints `OK`.
- [ ] Both pages are new: `uv run --locked python viz/page.py`, then `uv run --locked python viz/match.py`. Open `viz/out/demo.html`.
- [ ] You went through both pages once. On the second page, you can see the chat on the right.
- [ ] The browser is full screen. Notifications are off. No `.env` file or key is on screen.
- [ ] You read the script aloud once with a timer.
- [ ] Last thing: open `viz/out/demo.html` again, so it starts at step 1.

## If something fails

| Problem | Do this |
|---|---|
| The animation is slow | Close other programs, then reload with **F5** |
| The animation does not move | In step 2 or 4, press **Space**. If that does not help, reload with **F5** |
| You are on the wrong step or pair | Click the step name at the top right, or the pair button in step 2 |
| Claude's intro is missing | You have old data. Run `git pull`, then build both pages again |
| Claude or the internet is down | Nothing to do. The intros are saved and the page works offline |
| The page does not work | Use the backup view: `uv run --locked python -m pipeline.preview` |
| The chat is hidden on the second page | Press **F11** once or twice. Changing the window size brings it back. F5 does not help |
| "No saved run for this pair" | Choose **Zeke** and **Ben**, or **Priya** and **Jonas**. Only names with ✓ have a saved run |
| The second page does not work | Skip it, and show **What if** on the first page |
| You pass 2 minutes | Skip Create my profile |

**Never run a Claude agent before or during the demo.** It replaces the saved text.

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
Two things. A T4 GPU turned each post into 384 numbers. For Find my match, CPU containers embed Claude's test posts, one container per possible future, in parallel. We saved the results, so the demo does not need Modal. The maths runs on a laptop.

**Is Find my match live?**
No. The page replays saved runs of the agent. Zeke and Ben took 7 tested futures in 2 rounds, and 1 worked.

**Does it read my Gmail?**
No. The inbox is simulated. Claude chose which emails to open and which topics fit.

## Do not say

- That the futures run on a GPU. They run in CPU containers.
- That we are connected to Gmail, or that the agent runs live on the page.
- That it is accurate for real people. We never tested that.
- That our code checks that an intro is true. It checks only the two things above.
- That we used Cognition, unless a team member really used Windsurf or Devin.
- That we are connected to 1soul, or that messages are really sent. Sending is simulated.
