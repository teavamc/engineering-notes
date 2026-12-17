# Why PostgreSQL filtered 995,000 rows to read 10,000 Multica messages

[Multica #12976](https://github.com/multica-ai/multica/pull/12976) · [Multica #12977](https://github.com/multica-ai/multica/pull/12977)

The number that convinced me was 995,000. I could account for every row with a pencil.

I read a chat session in pages of 50, newest first. On page one there was nothing to skip. On page two PostgreSQL threw away 50 messages I'd already read. On page three it threw away 100. By the time I asked for the last 50 messages, it had to get past the other 9,950.

```text
Page     1     2      3             200
Skipped  0    50    100    ...    9,950

50 × (0 + 1 + ... + 199) = 995,000
```

That was the exact sum of `Rows Removed by Filter` on the chat message scans. The query used a cursor. It even used an index.

## Before the fix

I found a second query in the unread sidebar where I could predict the number of discarded rows too. A run can leave a comment, so Multica looks up the latest live comment for that run and uses it as a link. If I mark an issue unread by hand, there is no run. What would the database look for?

On 100 manually marked issues with 500 comments each, the answer was all 50,000 comments. Every one of the 100 links came back empty, exactly as it should.

![The chat scan filtered 995,000 rows to return 10,000 ordered IDs. The unread query ran the comment scan 100 times for 100 manual markers.](figures/multica-scans-before-760x432.svg)

*Figure 1. The top bar counts rejected chat rows across 200 pages. The bottom bar counts how many times PostgreSQL started the comment scan. Each start examined 500 comments in this fixture.*

## How I reproduced it

I used the SQL that Multica generates with sqlc on local PostgreSQL 17, starting at [40a2a40](https://github.com/multica-ai/multica/tree/40a2a40fa6cfe563e5a706a6e98a4b107d4cb1cd). The detail that matters for chat is **keeping the same connection**.

I loaded 10,000 messages in one session and another 100,000 across other sessions. Groups of messages shared a timestamp, so the ID had to break ties. I prepared the statement, ran it six times with the default plan selection and checked `pg_prepared_statements` to see which plan PostgreSQL actually reused.

```sql
SELECT name, generic_plans, custom_plans
FROM pg_prepared_statements
```

A custom plan can use the cursor value to simplify the [original condition](https://github.com/multica-ai/multica/blob/40a2a40fa6cfe563e5a706a6e98a4b107d4cb1cd/server/pkg/db/queries/chat.sql#L1134-L1139). A generic plan has to work for both the first page and later ones. If you paste a real timestamp into the query and run it once, you can miss the problem completely.

Here are the two lines I look for in the old plan, shortened to the cursor terms.

```text
Index Cond: (chat_session_id = $1)
Filter: ($3 IS NULL OR (created_at, id) < ($3, $4))
```

The index found the session. The filter decided when the page began. The later the page, the more messages that filter had to reject.

## After the fix

For [chat and channel history](https://github.com/multica-ai/multica/pull/12976) I gave the first page an upper bound beyond every finite message timestamp. In the chat query that leaves one comparison for all pages.

```sql
AND (message.created_at, message.id) < (
    COALESCE($3::timestamptz, 'infinity'::timestamptz),
    $4::uuid
)
```

PostgreSQL can now use the timestamp in the index condition even with a generic plan. I compared every returned ID in order against a separate sorted query. I also ran the channel reader, where only 5,000 of those messages qualified.

For [the unread sidebar](https://github.com/multica-ai/multica/pull/12977) I added one condition. The important choice was where to put it.

```sql
LEFT JOIN LATERAL (
    SELECT c.id
    FROM comment c
    WHERE u.task_id IS NOT NULL
      AND c.issue_id = u.issue_id
      AND c.source_task_id = u.task_id
      AND c.deleted_at IS NULL
    ORDER BY c.created_at DESC, c.id DESC
    LIMIT 1
) run_comment ON true
```

Put `u.task_id IS NOT NULL` in the outer `WHERE` and the manual marker disappears from the sidebar. Inside the lookup, the check lets PostgreSQL skip the scan. The left join still returns the unread issue.

![The chat scan filtered 397 rows. The comment scan ran zero times. The same 10,000 ordered IDs and 100 unread issues came back.](figures/multica-scans-after-760x432.svg)

*Figure 2. Same scales and inputs. The chat bar is less than one pixel wide at this size. Only the comment scan actually reached zero.*

| Local workload | Before | After | Median SQL time |
| --- | ---: | ---: | ---: |
| Chat, 200 pages | 995,000 rows filtered | 397 | 200.8 → 19.7 ms |
| Channel, 100 pages | 494,872 rows filtered | 169 | 94.4 → 11.9 ms |
| 100 manual markers | 100 comment scans | 0 | 10.417 → 0.109 ms |

The most revealing control was a failed run that posted nothing. Its link was just as empty as the manual marker's. But it had a task ID, so the query still ran all 100 lookups. The median went from 10.838 to 10.434 ms. I wouldn't expect this change to help that case. I also checked runs with a recent match and an older one. Both still found the same comments.

## Verification and limits

I used `EXPLAIN (ANALYZE, BUFFERS, TIMING OFF)` and recorded execution time. For chat I took the median of three complete traversals per version. Each query requested 52 rows and I advanced by 50. For unread I took the median of seven executions per case, with another 10,000 issues holding three comments apiece. These are local SQL measurements. The synthetic workloads and timings live outside the patches.

The [chat regression at 7f68d7a](https://github.com/teavamc/multica/blob/7f68d7a59ec587a049523ae59f197fb3df4fb314/server/internal/handler/chat_page_seek_test.go) checks whether both generic plans can use the timestamp in the index condition. It discourages sequential and bitmap scans in a test transaction so a tiny fixture can exercise that question. The [unread regression at 029c6ff](https://github.com/teavamc/multica/blob/029c6ff8221a26f7f904c4bbfe8c9a22808b4a74/server/internal/handler/issue_unread_lookup_test.go) reads actual scan loops, then replaces the manual marker with a completed run and checks that its comment comes back.

Both tests failed on the original queries. The focused suites passed 73 tests for chat and 83 for unread. [Chat CI](https://github.com/multica-ai/multica/actions/runs/49994159623) and [unread CI](https://github.com/multica-ai/multica/actions/runs/49994179057) passed.

For the [timeline](https://github.com/teavamc/engineering-notes/wiki/multica-timeline) I had to look at the bytes reaching Go. Here I needed to look inside PostgreSQL. My favorite check from [all three fixes](https://github.com/multica-ai/multica/issues/12978) is still the simplest one. **On page 200, where does the index scan start?**
