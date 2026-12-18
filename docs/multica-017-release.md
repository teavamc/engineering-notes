# Multica shipped 20 changes with my name on them. I had counted 19.

Open source milestones · 18 December 2026 · [Multica v0.17.0](https://github.com/multica-ai/multica/releases/tag/v0.17.0)

I could account for nineteen merge commits. Then I searched the release notes for my GitHub handle and found a twentieth line. It was a fix for an agent settings form. I remembered that one quite clearly because my pull request was closed.

Of all the numbers I collected while working on Multica, the one I want to remember from this release is **zero**. That's how many writes a form should make for a field I never touched. I ran the same edit fifteen times without once checking the untouched field.

## Fifteen runs of the same edit

A conversation starter has a title and a prompt. I filled in both, closed settings and reopened them. Sometimes the starter was gone. The editor waited 650 ms before saving. Closing it cancelled the timer.

For [#13040](https://github.com/multica-ai/multica/pull/13040), I moved the clock around the deadline with fake timers. I made the same complete edit three times at each delay and counted outgoing updates in the [raw trial log](https://github.com/teavamc/multica/blob/7aa321283bb21b4cc1c1501b229058ed4d018251/trials.csv).

| Time from edit to exit | Original | My proposed fix |
| --- | ---: | ---: |
| 0, 300 and 649 ms | 0 of 9 | 9 of 9 |
| 651 and 1,000 ms | 6 of 6 | 6 of 6 |

I also reloaded the page and checked the saved starter in PostgreSQL. That gave me a good answer to “Did my edit survive?” Every row in the table started with me changing the starter.

The [upstream reply](https://github.com/multica-ai/multica/pull/13040#issuecomment-7831722170) supplied the missing row. Leave the starter list alone. Close settings. A save on every unmount can write back a stale copy of that list. A user can lose an edit precisely because I was trying so hard to save one.

The team took the complete and incomplete starter cases into [#13068](https://github.com/multica-ai/multica/pull/13068). The General form tracks pending edits field by field. It also has to remember what the server held before an optimistic update, since the cache can already show the value still in flight. The table above measures my proposal. The [commit that shipped](https://github.com/multica-ai/multica/commit/156c46e1ee51ebb69afb99310d0fe4faf6e3387f) credits me as a co-author.

I was delighted to see my name there. I was even happier that somebody had taken the time to explain the one case I had left out.

## I already knew how to test doing nothing

On the scheduler I had started with exactly that question. What does it cost to run a poll when **nothing is due**?

I put 5,000 enabled Autopilot triggers in the future and gave each one eight execution records. On PostgreSQL 17 I warmed up once, then measured seven calls to `RunOnce`. These are the [measurements I submitted with #12988](https://github.com/multica-ai/multica/pull/12988).

| One idle poll | Before | After |
| --- | ---: | ---: |
| SQL calls | 5,003 | 4 |
| Median elapsed time | 801.45 ms | 44.08 ms |

I love seeing a number like 5,003. You can almost read the loop off the counter. Add one idle trigger and the scheduler asks for one more execution history. Batching those reads removed 4,999 SQL calls in this fixture. PostgreSQL still had work to do for each trigger.

The detail I care about in the [merged code](https://github.com/multica-ai/multica/pull/12988/files) is the read we kept. A batch result is useful for skipping idle triggers. By the time a worker gets to a possible claim, another worker may have changed the execution history. We read it again before acting. Four calls describes the idle path. It would make a terrible budget for a poll with real work to do.

I had been careful about what an old snapshot entitled a scheduler to do. Then I opened an editor and forgot to ask the same question about the form.

## One more row in my next experiment

I now want to see three cases side by side in an autosave PR. Edit a field and leave. Leave without touching it. Edit it, undo the change and leave. For each case I want the request body and the value after a fresh read. A screenshot of the right text after reload cannot tell me whether I sent an unnecessary write.

The third case has its own [builder regression in this release](https://github.com/multica-ai/multica/pull/13036). I like that I can point to two separate fixes when I explain why a single green “saves on exit” test leaves me uneasy.

## How I counted the release

I matched the full commit hashes in the [release notes](https://github.com/multica-ai/multica/releases/tag/v0.17.0) against my merged PRs. Nineteen matched. The remaining entry was #13068. I counted it once and left the closed #13040 out of the total. The release groups the twenty entries evenly between performance work and fixes.

| Performance | Fixes |
| --- | --- |
| [Latest Autopilot status (#12994)](https://github.com/multica-ai/multica/pull/12994) | [Reverted builder edits (#13036)](https://github.com/multica-ai/multica/pull/13036) |
| [Comment thread hashing (#12961)](https://github.com/multica-ai/multica/pull/12961) | [Pending settings edits (co-author) (#13068)](https://github.com/multica-ai/multica/pull/13068) |
| [Coalesced claim comments (#12967)](https://github.com/multica-ai/multica/pull/12967) | [Concurrent schedule edits (#13008)](https://github.com/multica-ai/multica/pull/13008) |
| [MCP thread summaries (#12964)](https://github.com/multica-ai/multica/pull/12964) | [Project archive and resume (#13021)](https://github.com/multica-ai/multica/pull/13021) |
| [MCP log pagination (#12998)](https://github.com/multica-ai/multica/pull/12998) | [Runbook autosave (#13032)](https://github.com/multica-ai/multica/pull/13032) |
| [Idle scheduler polling (#12988)](https://github.com/multica-ai/multica/pull/12988) | [Generated chat titles (#13012)](https://github.com/multica-ai/multica/pull/13012) |
| [Project lookup batches (#12962)](https://github.com/multica-ai/multica/pull/12962) | [Edits during reply submission (#13034)](https://github.com/multica-ai/multica/pull/13034) |
| [Chat history cursors (#12976)](https://github.com/multica-ai/multica/pull/12976) | [Local Gantt dates (#13030)](https://github.com/multica-ai/multica/pull/13030) |
| [Manual unread markers (#12977)](https://github.com/multica-ai/multica/pull/12977) | [UTF-8 error truncation (#13029)](https://github.com/multica-ai/multica/pull/13029) |
| [Issue timeline output (#12975)](https://github.com/multica-ai/multica/pull/12975) | [Schedule edits and past runs (#13019)](https://github.com/multica-ai/multica/pull/13019) |
