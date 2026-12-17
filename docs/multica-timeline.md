# Why a 55,602-byte Multica timeline allocated 15 MB

[Multica #12975](https://github.com/multica-ai/multica/pull/12975)

I doubled the output of every agent run on an issue. The timeline came back byte for byte identical. The median Go allocation per request went up by 13.75 MB.

That was the useful part of this experiment. I could make a refresh more expensive by changing text that nobody reading the timeline would ever see.

## Before the fix

Multica has two good reasons to keep a run result. The issue timeline shows an inline reply. When I open the execution history, I want the rest of the output too. Both views used the same query.

The [old timeline code](https://github.com/multica-ai/multica/blob/40a2a40fa6cfe563e5a706a6e98a4b107d4cb1cd/server/internal/handler/daemon.go#L7399-L7446) looks economical. It clears the handoff note, keeps a string called `comment` and drops the rest of `result`. I had to follow the call back to [taskToResponse](https://github.com/multica-ai/multica/blob/40a2a40fa6cfe563e5a706a6e98a4b107d4cb1cd/server/internal/handler/agent.go#L945-L963) to see when the filtering happened. By then PostgreSQL had sent the entire result, the Go driver had read it and the JSON decoder had built a map from it.

![Go allocated 1.27 MB for empty output and 29.22 MB for 128 KiB per run. All four responses were 55,602 bytes.](figures/multica-timeline-before-760x410.svg)

*Figure 1. I kept the same 100 replies. Changing only the output from 64 to 128 KiB took the median allocation from 15.47 to 29.22 MB.*

## How I reproduced it

I created 100 completed runs on one issue, each with its own timestamp. I set the reply to the five letters `reply` and filled the output with copies of `x`. This is the expression I used to make the results, with the issue ID in `$1` and the output length in `$2`.

```sql
UPDATE agent_task_queue
SET result = jsonb_build_object(
    'comment', 'reply',
    'output', repeat('x', $2::int)
)
WHERE issue_id = $1
```

I called the Go handler for `GET /api/issues/{id}/task-runs?view=timeline` in process. For each size I compared the entire response body against the first one, counted all 100 replies, then opened full history and checked that the output was still there. A handler that quietly lost the output in both views would have looked very fast.

## After the fix

In [#12975](https://github.com/multica-ai/multica/pull/12975) I gave the timeline its own [query](https://github.com/teavamc/multica/blob/ba05dfa44728a8d12ffee48c8b1679f4f89460aa/server/pkg/db/queries/agent.sql#L3017-L3054). The part that handles a result fits in three lines.

```sql
CASE WHEN jsonb_typeof(atq.result->'comment') = 'string'
     THEN jsonb_build_object('comment', atq.result->'comment')
END::jsonb AS result
```

Why check the type? The old Go code kept an empty string. It discarded a boolean. Extracting text directly with `->>` would turn `false` into the perfectly printable reply `"false"`. The check keeps those two cases apart. Full history still uses its original query.

![With the reply selected in PostgreSQL, Go allocated 1.21 MB at every tested size. The response stayed at 55,602 bytes.](figures/multica-timeline-after-760x410.svg)

*Figure 2. Same runs, same scale. At the precision shown, Go allocated the same amount at all four sizes.*

| Output per run | Handler before | Handler after | Go allocation before | After |
| --- | ---: | ---: | ---: | ---: |
| Empty | 2.75 ms | 3.99 ms | 1.27 MB | 1.21 MB |
| 8 KiB | 16.41 ms | 5.32 ms | 3.19 MB | 1.21 MB |
| 64 KiB | 107.15 ms | 13.65 ms | 15.47 MB | 1.21 MB |
| 128 KiB | 183.31 ms | 34.42 ms | 29.22 MB | 1.21 MB |

The first row gives me pause. With empty output the new path took **1.24 ms longer**. And although the allocation column went flat, the time column kept climbing. PostgreSQL still has to extract the reply from the stored JSON. I didn't measure how much of the remaining time that took.

## The test that caught my first attempt

My first pass at mapping the narrower rows back to tasks dropped fields including the runtime ID and retry counts. Counting replies couldn't catch that. Comparing each timeline entry with what the existing Go code would keep from a full history entry did.

I now check two things in [the regression test](https://github.com/teavamc/multica/blob/ba05dfa44728a8d12ffee48c8b1679f4f89460aa/server/internal/handler/issue_timeline_projection_test.go). One compares the entries by task ID. The other looks at the raw result column in the database driver, before decoding, for a marker I put only in the provider output. The original handler passed the response comparison and brought that marker back in all four cases. I tried one issue and its subtree, each with and without the active filter.

## Verification and limits

I compared [40a2a40](https://github.com/multica-ai/multica/tree/40a2a40fa6cfe563e5a706a6e98a4b107d4cb1cd) with [ba05dfa](https://github.com/teavamc/multica/commit/ba05dfa44728a8d12ffee48c8b1679f4f89460aa) on local PostgreSQL 17. After a warmup I alternated the order of the two handlers and took medians over seven pairs. The allocation figures are deltas in Go's process-wide `TotalAlloc` counter. They measure bytes allocated during a call. They tell me neither peak memory nor how long a browser waits. Repeated characters compress well, and real output varies.

The timing harness was a local experiment. The patch includes the regression test, which passed alongside 144 other focused tests. [CI passed](https://github.com/multica-ai/multica/actions/runs/49994145011).

The most useful assertion in this whole exercise was the one I couldn't make from an HTTP client. **Did the output ever reach Go?** I needed a similar check one step earlier in [two PostgreSQL queries](https://github.com/teavamc/engineering-notes/wiki/multica-cursor-and-unread) from the [same investigation](https://github.com/multica-ai/multica/issues/12978).
