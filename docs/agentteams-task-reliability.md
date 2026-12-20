# Keeping task decisions, reports and Matrix delivery consistent in AgentTeams

I gave a Worker 50 unsent Matrix read receipts. The Controller returned a pending item immediately. Each receipt PUT failed after 100 ms. The Worker kept that new item waiting behind all 50 attempts.

After I changed the wait, the first run returned in **50.86 ms instead of 5,010.48 ms**. The receipts still took about five seconds. The difference was which caller had to wait.

As of December 20, 2026, I have submitted [18 pull requests](https://github.com/agentscope-ai/AgentTeams/pulls?q=is%3Apr+author%3Ateavamc) as teavamc. **Seventeen fixes reached main**. Maintainers confirmed 14 in the v1.3.0 hotfix images and merged three more directly. The remaining PR, [#1955](https://github.com/agentscope-ai/AgentTeams/pull/1955), is a draft.

## Where the fixes sit

For ordinary single-team work, the Leader creates a main task with `start_task`. Workers acknowledge execution tasks and submit results. The Leader reviews them and sends a report back along the original request route. A Project requires an explicit request. Completing one of its main tasks leaves the rest of the Project independent.

![Main task and explicit project records alongside Matrix intake](figures/agentteams-ownership-en-960x844.svg)

I worked on 11 changes to task coordination and recovery and seven to Matrix. I tested three outcomes separately. Did a notification arrive? Could the Worker act on it? Did the accepted result survive a retry?

## Who can actually start work?

In [#1937](https://github.com/agentscope-ai/AgentTeams/pull/1937) I reassigned a task from Alice to Bob and failed the first project write with HTTP 503. Bob got the message. In a fresh workspace, a retry found the delivery receipt and returned success. An independent read still showed Alice in the plan.

![Recheck the receipt and repair the plan without notifying Bob again](figures/agentteams-assignment-en-960x772.svg)

I saved the original plan fields with the receipt. A retry checks the receipt and the current plan before repairing just the assignment. Bob got one message per trial. Ten separate cancellations during repair all survived. Older receipts lack the evidence needed for automatic repair.

| PR | What went wrong | Change and local comparison |
| --- | --- | --- |
| [#1943](https://github.com/agentscope-ai/AgentTeams/pull/1943) | A parent waited for a child that depended on it. The room existed but nobody could start. | Include parent waits in cycle detection before creating a room. Accepted invalid plans fell from 14/14 to 0/14. All six valid orders still dispatched. |
| [#1937](https://github.com/agentscope-ai/AgentTeams/pull/1937) | A successful delivery hid a failed plan write. | Recheck the assignment and reuse the receipt. The plan matched Bob in 0/10 retries before and 10/10 after. |
| [#1948](https://github.com/agentscope-ai/AgentTeams/pull/1948) | A plan marked a child assigned while the Worker could not acknowledge it. | Persist the child first. After storage recovered, successful acknowledgements went from 0/2 to 2/2 across start and advance. |
| [#1938](https://github.com/agentscope-ai/AgentTeams/pull/1938) | Two successful progress updates left only one note. | Append to the version used for the conditional write. Reload and check ownership on conflict. Lost updates fell from 20/20 to 0/20 at each of two race points. |

There is a practical distinction between the two assignment fixes. In [#1937](https://github.com/agentscope-ai/AgentTeams/pull/1937) a saved receipt lets me skip the send. Retrying [#1948](https://github.com/agentscope-ai/AgentTeams/pull/1948) may call the transport twice with one transaction ID. Deduplication depends on the transport.

## When cancellation wins

I first changed the Worker submission path in [#1936](https://github.com/agentscope-ai/AgentTeams/pull/1936). When it sees a project cancellation before or after the task write, it suppresses the completion signal. That left a separate path to examine. The Leader can be reviewing the very same submission.

The Controller records cancellation in the project first, then updates the task. A Leader holding the old project version gets HTTP 409 on its conditional write. The old retry fetched the new ETag and sent the cached completion again. The operator saw a successful cancellation and the Leader saw a successful acceptance.

![A late acceptance stops after reading the cancellation on conflict](figures/agentteams-cancellation-en-960x782.svg)

In [#1955](https://github.com/agentscope-ai/AgentTeams/pull/1955) I check the decision on the latest node before retrying. When cancellation has won, the Leader stops, restores local state and avoids publishing an acceptance. That preserved decision also lets the operator finish a cancellation after a partial write.

| Local Controller replay | Base bc66b6bd | My patch 1f425ae0 |
| --- | --- | --- |
| No cancellation | 10/10 accepted | 10/10 accepted |
| Cancel between version read and first PUT | 10/10 false accepts. Project completed and task cancelled. | 0/10 false accepts. Both stayed cancelled. |
| Fail the task write once after project cancellation, then cancel again | 10/10 returned 409 | 10/10 returned 200. Both ended cancelled. |

I ran six schedules ten times on each revision, for [120 observations](https://github.com/teavamc/AgentTeams/tree/d01a0c1765b80883f3ae8c6042f86b637a7294b8/evidence). I used the Go Controller handlers over loopback HTTP and local MinIO. The harness injected identities and timing, simulated Kubernetes lookups and used the MinIO SDK for file sync. These are controlled outcomes. They cannot estimate incident rates in production.

[Maintainer shiyiyue1102](https://github.com/agentscope-ai/AgentTeams/pull/1955#pullrequestreview-6430376455) reproduced a second race. Accepting A could erase the cancellation of B when a retry replaced the entire plan. Their [follow-up commit](https://github.com/agentscope-ai/AgentTeams/commit/120e40d79fb09a23223a5399f97201679816adf8) reapplies only A’s decision to the latest plan and derives readiness from the committed state. All six additional DAG and loop cases went from failing to passing. The table covers my earlier patch only.

### Does the file match the conversation?

I paused one Leader after it read a task version. Another Leader finished report B and notified the requester. When A resumed, it uploaded an older file before its metadata write was rejected. Even a failed call could change what the requester downloaded. I moved the decision about report content ahead of the upload.

| PR | Failure | What I checked |
| --- | --- | --- |
| [#1936](https://github.com/agentscope-ai/AgentTeams/pull/1936) | A Worker announced completion after cancellation. | Check the project on both sides of the task write. False completions fell from 40/40 to 0/40 across four schedules. A later cancellation can still race the final check. |
| [#1955](https://github.com/agentscope-ai/AgentTeams/pull/1955) | A Leader accepted a cancelled task on retry. | Recheck the decision on each version. Same-task false accepts fell from 10/10 to 0/10. Draft. |
| [#1944](https://github.com/agentscope-ai/AgentTeams/pull/1944) | A main task used stale child files after a revision request. | Verify acceptance and submission identity again at the artifact read. Stale completions fell from 42/42 to 0/42. |
| [#1949](https://github.com/agentscope-ai/AgentTeams/pull/1949) | The losing writer overwrote the winning main report. | Reserve the summary before upload. File mismatches fell from 10/10 to 0/10. |
| [#1942](https://github.com/agentscope-ai/AgentTeams/pull/1942) | A changed project report reused the first delivery receipt. | Check a digest. All ten changed retries were rejected, preserving report A. Matching retries still worked. |
| [#1945](https://github.com/agentscope-ai/AgentTeams/pull/1945) | Report delivery concealed a failed project update. | Return a retryable result and repair only the project. False successes fell from ten to zero in ten failed writes, with one notification. |

## What should a new message wait for?

In [#1951](https://github.com/agentscope-ai/AgentTeams/pull/1951) I kept enqueueing synchronous and shared a receipt drain per process and SQLite path. A new drain gets a short wait of about 50 ms. Unconfirmed rows survive for another pass.

![Ingest returns in 51 ms while receipts still take five seconds](figures/agentteams-receipt-wait-en-960x678.svg)

I used real SQLite, an immediate Controller response and simulated Matrix PUTs. The two `WorkerMatrix.ingest` calls dropped from 5,010.48 and 5,014.30 ms to 50.86 and 51.09 ms. Recovery reused all 50 transaction paths. The next scan sent no PUTs. These timings end when ingest returns, before model generation.

### Four pages can hide two stalled rooms

In [#1941](https://github.com/agentscope-ai/AgentTeams/pull/1941) each of four rooms needed a history page. A six-second fetch fits the eight-second page limit. The next room gets only four seconds of a ten-second round. Skipping that interrupted room at the next start left rooms 1 and 3 stuck.

![Four rooms advance in four rounds after the scheduling fix](figures/agentteams-room-fairness-en-960x570.svg)

I gave the interrupted room first turn next round. Four rounds still committed four pages, but every room advanced. At one second per page, both versions committed four pages per room.

| PR | Change | Local observation |
| --- | --- | --- |
| [#1951](https://github.com/agentscope-ai/AgentTeams/pull/1951) | Let pending work return while receipts drain. | With 50 receipts, return time fell from about five seconds to 51 ms. All failed rows survived. |
| [#1941](https://github.com/agentscope-ai/AgentTeams/pull/1941) | Start with the room whose turn was cut short. | Committed pages per room changed from 2, 0, 2, 0 to 1, 1, 1, 1. |
| [#1940](https://github.com/agentscope-ai/AgentTeams/pull/1940) | Limit raw and async page fetches to the remaining round budget. | With six- and nine-second delays, the first round fell from 14.02–14.06 s to 10.00–10.03 s. |
| [#1952](https://github.com/agentscope-ai/AgentTeams/pull/1952) | Check the deadline while preparing history inputs. | Five batches of ten messages at 2.6 s per batch. GETs fell from five to four and median poll time from 13.0224 s to 10.0030 s. |
| [#1946](https://github.com/agentscope-ai/AgentTeams/pull/1946) | Reuse verified state after timeout, retaining one identity check. | With three-second reads, raw median poll time fell from 16.006 to 13.010 s and QwenPaw from 16.022 to 13.022 s. |
| [#1947](https://github.com/agentscope-ai/AgentTeams/pull/1947) | Keep the history gap when every visible event is quarantined. | Earlier valid input reached the backfill request in 0/6 cases before and 6/6 after. Delivery was outside this test. |
| [#1950](https://github.com/agentscope-ai/AgentTeams/pull/1950) | Encode compact UTF-8 and split between rooms, advancing the cursor last. | For 60 Chinese messages in six rooms, the body shrank from 1,094,386 to 553,076 bytes. All 60 fit under 1 MiB, up from zero. |

These measurements come from separate experiments and cannot be added. A ten-second recovery budget still allows a final state check or an in-flight commit to extend the poll. Splitting between rooms also leaves a single oversized room pending.

### The cost of scanning unchanged tasks

The Controller scans tasks to recover notifications. In [#1939](https://github.com/agentscope-ai/AgentTeams/pull/1939) I deleted 4,096 settled tasks. Their cache entries still occupied every slot, forcing repeated downloads of all 256 replacements at 32 KiB each.

I built a bounded snapshot during the scan and published it only when the scan finished without being superseded. In five trials with in-memory OSS, first reads remained at 256 GETs. Each unchanged scan fell from **256 GETs to zero, saving 8 MiB**. Pending tasks still receive checks.

## What reached users

| Route | Original PRs | Evidence |
| --- | --- | --- |
| v1.3.0 hotfix · 5 | [#1936](https://github.com/agentscope-ai/AgentTeams/pull/1936)–[#1940](https://github.com/agentscope-ai/AgentTeams/pull/1940) | [Consolidation #1935](https://github.com/agentscope-ai/AgentTeams/pull/1935) · [8dbfe3b](https://github.com/agentscope-ai/AgentTeams/commit/8dbfe3b122478e4366db1fadc77ebbdf59e5cfac) · [Image confirmation](https://github.com/agentscope-ai/AgentTeams/pull/1936#issuecomment-7884536547) |
| v1.3.0 hotfix · 9 | [#1941](https://github.com/agentscope-ai/AgentTeams/pull/1941)–[#1945](https://github.com/agentscope-ai/AgentTeams/pull/1945) and [#1947](https://github.com/agentscope-ai/AgentTeams/pull/1947)–[#1950](https://github.com/agentscope-ai/AgentTeams/pull/1950) | [Consolidation #1953](https://github.com/agentscope-ai/AgentTeams/pull/1953) · [bc66b6b](https://github.com/agentscope-ai/AgentTeams/commit/bc66b6bd51d12fccb839a95b40fd00f4023bdef5) · [Image confirmation](https://github.com/agentscope-ai/AgentTeams/pull/1950#issuecomment-7884548198) |
| Direct merges to main · 3 | [#1946](https://github.com/agentscope-ai/AgentTeams/pull/1946), [#1951](https://github.com/agentscope-ai/AgentTeams/pull/1951), [#1952](https://github.com/agentscope-ai/AgentTeams/pull/1952) | [5b68d79](https://github.com/agentscope-ai/AgentTeams/commit/5b68d7954087e89e45d164dd403e7abc0a4892fd) · [1d1335b](https://github.com/agentscope-ai/AgentTeams/commit/1d1335b0ce99394ba9a21e4195956fe6a8923b5c) · [27eeb43](https://github.com/agentscope-ai/AgentTeams/commit/27eeb43ed19849e1ce1d344f85a7ab3e5019b721) |
| Draft · 1 | [#1955](https://github.com/agentscope-ai/AgentTeams/pull/1955) | [My original change](https://github.com/agentscope-ai/AgentTeams/commit/1f425ae0240aedfeb425479dec2cf3092da015d9) · [Maintainer follow-up](https://github.com/agentscope-ai/AgentTeams/commit/120e40d79fb09a23223a5399f97201679816adf8) |

The first 14 original PRs were closed as covered. Both consolidation commits retained my co-authorship. I count the originals once, and count hotfix coverage only where maintainers confirmed the published images.

The most useful check across these changes was to **open a fresh workspace and read what the user would see**. Can Bob acknowledge the assignment? Is the cancellation still in the plan? Does the downloaded report match the message? Each question exposed something a successful return could hide.

[Task coordination](https://github.com/agentscope-ai/AgentTeams/blob/27eeb43ed19849e1ce1d344f85a7ab3e5019b721/docs/design/task-api-coordination.md) · [Matrix recovery](https://github.com/agentscope-ai/AgentTeams/blob/27eeb43ed19849e1ce1d344f85a7ab3e5019b721/docs/design/matrix-history-recovery.md) · [All pull requests](https://github.com/agentscope-ai/AgentTeams/pulls?q=is%3Apr+author%3Ateavamc)
