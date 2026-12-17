# I saved the last keystroke. Which Multica draft did it land in?

Engineering diary · 18 December 2026 · Beijing time (UTC+8)

I had a result I was happy to put in a pull request. On six quick closes of Multica’s New Issue dialog, the last edit disappeared four times. With my patch it disappeared zero times.

Then [a review comment on #13039](https://github.com/multica-ai/multica/pull/13039#issuecomment-7812568502) gave me a much better test. Start with an ordinary draft. Open a separate issue from a selection in a document. Type something and close it quickly. Now go back to the ordinary draft.

**My patch could put the words from the document into the issue you were writing earlier.**

I had spent a fair amount of time measuring when a keystroke survived. I had never put a second draft in the experiment.

## The pleasure of making the slow version come back

I got into Multica through PostgreSQL. I like the moment when a query that used to take hundreds of milliseconds finishes before I can properly enjoy waiting for it. I like the next step even more. Take the change out. Can I make it slow again?

For the [Autopilot list](https://github.com/multica-ai/multica/pull/12994), with 50 Autopilots and 5,000 runs each, I measured a median handler time of 209.30 ms, then 1.86 ms with the index, then 183.67 ms after removing it. The existing index sorted by creation time. The page wanted trigger time. Two perfectly reasonable meanings of “latest” had been sitting next to each other.

The [idle scheduler](https://github.com/multica-ai/multica/pull/12988) was even more satisfying. I gave it 5,000 enabled triggers, eight history rows each, and nothing to do. It took 5,003 SQL calls to establish that fact. After batching, it took four. On local PostgreSQL 17, after one warm-up, the median of seven polls fell from 801.45 ms to 44.08 ms.

The part of that change I want to remember is the extra read I **kept**. A batch snapshot can tell the scheduler which triggers look idle. For a candidate that might actually run, it reads the latest execution again before claiming it. Someone else may have changed the history while the loop was busy.

The [lease experiment](https://github.com/multica-ai/multica/pull/12987) made the same point with a clock. I simulated six minutes of work before a claim with a five-minute lease. Using the start of the poll as the start of the lease made the claim a minute overdue on arrival. I could count two calls to the handler. Whether those calls would create two downstream issues was still an open question.

I understood that distinction in SQL. I was slower to recognise it in a text editor.

## A successful save has a precise meaning

In [#13037](https://github.com/multica-ai/multica/pull/13037), I held the agent instructions PUT in Playwright after clicking Save. I typed a second revision into the still-editable field, then let the original request reach the real server.

PostgreSQL contained the first revision. Exactly right. The editor closed and the second revision vanished. Exactly wrong.

The fix let the first save finish and kept the newer text editable. I clicked Save a second time and checked the database again. All three edited trials persisted the second revision. In the control I left the field alone and the editor closed as usual.

The [follow-up on the branch](https://github.com/multica-ai/multica/pull/13037#issuecomment-7812517456) found a harder sequence. Start at A, submit B, then type A again while the request is outstanding. An old list response can also deliver A. Those two copies of A have identical bytes and different histories. One is an old observation. The other is the user’s latest decision. When confirmation of B finally arrives, the editor has to preserve that decision.

Compare that with [Agent Builder](https://github.com/multica-ai/multica/pull/13036). Start at A, type B, undo to A **before B has been sent**. This time the right operation is to cancel the pending B. The debounce timer was already cancelled, but the snapshot reserved for saving on exit still contained B. Even waiting 1.6 seconds, twice the debounce interval, left that snapshot intact.

Two sequences that look like A → B → A need opposite handling. The question I now ask is **has B crossed the request boundary yet?**

## What my 88 rows actually measured

I ran 44 trials against the baseline and 44 with the initial fixes. The [trial log](https://github.com/teavamc/multica/blob/7aa321283bb21b4cc1c1501b229058ed4d018251/trials.csv) includes the controls. These are the deliberately difficult cases.

| Scenario | Before | First patch | What I checked |
|---|---:|---:|---|
| Builder undo, then leave | 6/6 stale writes | 0/6 | Hook output replayed through the API, then SQL |
| Type again during an instructions save | 3/3 edits lost | 0/3 | Browser, second save and SQL |
| Rename a project during creation | 3/3 drafts lost | 0/3 | Created title in SQL and reopened local draft |
| Dismiss New Issue quickly | 4/6 stale descriptions | 0/6 | Reopened local editor |
| Leave before starter autosave | 9/9 missed updates | 0/9 | Inspector with fake timers and a mocked update callback |

I also [checked Builder and conversation starters in Chromium](https://github.com/teavamc/multica/blob/7aa321283bb21b4cc1c1501b229058ed4d018251/browser.txt). The counts describe selected orderings in a synthetic workspace. They say nothing about how often real users hit them. The [188 passing tests](https://github.com/teavamc/multica/blob/7aa321283bb21b4cc1c1501b229058ed4d018251/checks.txt) cover the initial changes together. They predate the review commits.

One row still bothers me in a useful way. I asked Playwright to wait zero milliseconds before Escape. The key event finished after 291 ms and the new description survived. Another zero-delay run finished after 66 ms and lost it. My stopwatch ended when the key event returned. The editor could unmount later. I had measured one end of the race.

## The test I should have written

My New Issue regression test checked that the modal passed a flag to the editor. The editor already had tests proving that the flag flushed pending text on unmount. Both tests could pass while the wrong issue received the text.

The wrapper for an isolated session could restore the ordinary draft before the editor ran its cleanup. In “Create another”, the batch logic could inspect the draft before the final description arrived and reset its status to Todo. The [follow-up commit](https://github.com/multica-ai/multica/commit/e798f1aace7b733edd87e67bcbd07e6830ecf724) moved the read into the manual panel’s layout cleanup, checked the draft session and replaced my flag assertion with tests against the store.

Here is the review checklist I took from that change and the two follow-ups on [project creation](https://github.com/multica-ai/multica/pull/13038#issuecomment-7812588602) and [desktop workspace switching](https://github.com/multica-ai/multica/pull/13038#issuecomment-7812711883).

| Set up the competing state | Release the delayed operation | Check both sides |
|---|---|---|
| Ordinary draft A, isolated draft B | Close B with pending text | A retains its original title and body. Drop the late edit from B. |
| A batch continuation with a non-default status | Close after editing only the description | The description survives and the status stays selected. |
| Create project A, close it, open dialog B | Complete A’s POST | A exists. B stays open with its draft and the route stays put. |
| Leave a desktop dialog open across a workspace switch | Submit the old form | No request goes out and the new workspace’s draft is untouched. |

I used to end a test by finding the text I expected. Now I want a second assertion naming the place where that text must **never** appear.

## Thirty-two PRs also meant thirty-two review decisions

At 17:14 UTC on 17 December 2026, [my Multica submissions](https://github.com/multica-ai/multica/pulls?q=is%3Apr+author%3Ateavamc) stood at ten merged, twenty open and two closed without merging. I’m recording the date because I want to remember what I did while twenty were still open.

I used Codex to trace adjacent code paths, build fixtures, run comparisons and prepare patches. Once a slow request was easy to hold open in one form, I wanted to try every other form. It felt like hunting for treasure. I could go from “what if I press Escape here?” to another branch much faster than someone unfamiliar with my experiment could check the assumptions behind it.

Splitting unrelated fixes made each diff easier to read. It also left the team to discover that several of my diffs shared the same blind spot. I’d change the order next time. I’d send one representative editor fix, keep the other reproducers locally, and use the first review to improve the whole group. I can keep investigating while a reviewer is busy.

The two closed PRs gave me different reasons to slow down.

- In [#12968](https://github.com/multica-ai/multica/pull/12968#issuecomment-7797249570), a batch preview made 1,100 queries in my deep-tree fixture. An approved change already covered cycle detection. Once I subtracted that work, the remaining proposal added a dedicated preview path for an operation the team reported already took under 100 ms. Next time I’ll describe the residual benefit **after** the overlapping change.
- In [#13000](https://github.com/multica-ai/multica/pull/13000#issuecomment-7803812244), I’d already recorded that a generic prepared plan couldn’t use the partial index. I still let the [six-buffer result](https://github.com/teavamc/engineering-notes/wiki/multica-six-buffers) carry the proposal. The team wanted evidence that the lookup was slow in practice before adding another index to the log table. I agree. A limitation that decides whether the fix helps belongs in the opening paragraph.

Then there was [#13014](https://github.com/multica-ai/multica/pull/13014#issuecomment-7808645596). I could show what happened when someone crossed out an agent mention. I couldn’t establish that crossing it out should also suppress the fallback to the assignee. The team put that question through product review. A better first contribution there would have been a short example and a question about the intended routing rule.

## What I’ll put in the next PR

I’m keeping three questions at the top of my scratchpad.

1. **What would make me drop this patch?** An existing fix, a different product decision, or a representative workload where the benefit disappears.
2. **Who owns the result when it arrives?** Name the user, workspace, draft session and submitted revision that may still consume it. Change one while the request is outstanding.
3. **What did I actually verify?** Give the reviewer a failing case, a control and the exact revision tested. Separate a mocked callback from a database read, and my results from any follow-up work on the branch.

I still get a kick out of turning 5,003 queries into four. But the line I want to keep from this batch is one the Multica team added to [the regression test](https://github.com/multica-ai/multica/commit/e798f1aace7b733edd87e67bcbd07e6830ecf724).

```ts
expect(draftState().draft.manual.description).toBe("Ordinary body");
```

That’s the issue the user had left alone. It deserved a test too.
