# The joy of getting one Multica comment down to six buffers

Engineering diary · 17 December 2026 · Beijing time (UTC+8)

I think I’ve found my favourite unit of stress relief. It’s the number of PostgreSQL buffers I can stop touching. 😂

Today I got it down from **11,368 to 6** for one MCP comment lookup. Then I ran the whole request again on the same connections and got about 100 ms. Almost exactly where I’d started.

I was delighted with the six. I was also going to have to explain the hundred.

## Just one more query

Earlier in the afternoon I’d been looking at Multica’s Autopilot list. Fifty rows on screen, one little status per row. I gave each Autopilot 5,000 runs and got PostgreSQL to read all 250,000 of them.

There was already an index. It was even in descending order. I loved how close it was. It answered “which run was **created** last?” and the list asked “which run was **triggered** last?”

I gave the second question [its own index](https://github.com/multica-ai/multica/pull/12994). The median handler time went from 209.30 ms to 1.86 ms. Then I took the index out again and got 183.67 ms.

That last number made me almost as happy as the 1.86. I could put the slowness back.

I moved on to the run list. The field that caught my eye was already perfectly slim in the response.

```json
{ "trigger_payload": null }
```

How expensive could a null be?

I made the webhook bodies bigger and left the page at 20 runs. With 240 KiB per run, PostgreSQL serialized 4,804 KiB to produce a 7,514-byte HTTP response. Go decoded the JSON and then threw it away. [Leaving that column out of the list query](https://github.com/multica-ai/multica/pull/12997) brought the median down from 22.37 ms to 1.08 ms. The detail page could still show the whole payload.

I particularly like this kind of bug. I can make the server work harder and harder without changing a single byte the reader gets back.

## The dropdown got me twice

On the MCP logs screen, I asked for 50 older calls. PostgreSQL went looking through the whole visible history for client names. I already had those names. They were right there in the dropdown.

So [Load more now asks to skip that lookup in my patch](https://github.com/multica-ai/multica/pull/12998). On a synthetic workspace with 250,000 calls and five clients, the second page went from 40.39 ms to 0.83 ms. Refresh still picks up new clients.

Then I tried getting to a call from a comment. I knew the workspace. I knew the comment ID. There was exactly one match. How much of that history would PostgreSQL need to visit?

That’s where the 11,368 came from.

## Six buffers, two clocks

I [indexed just the comment targets](https://github.com/multica-ai/multica/pull/13000), with the workspace and target ID first, followed by the two cursor keys. The index took 2.52 MiB for 25,000 comment entries. The personal lookup went from 62.777 ms to 0.019 ms. Six buffer accesses. I could have happily ended the diary right there.

Except I still had that 100 ms request.

I checked the prepared statement counters. On a fresh connection without the index, PostgreSQL used five custom plans and then six generic ones. With the index in place on a fresh connection, all eleven plans were custom. A generic plan has to work even when the comment ID is empty and the request is for *every* kind of call. It can’t rely on an index that contains only comments.

That explained why the old connections gave me no consistent win. On fresh connections, the median for the whole handler went from 101.44 ms to 33.30 ms. The response bodies matched byte for byte.

And what was still running on that first page? My old friend, the client dropdown.

These were local PostgreSQL 17.12 experiments with synthetic data. I counted six buffer accesses, including cache hits. The 0.019 ms covers SQL execution. The 33.30 ms includes the rest of the handler. I want to keep all three numbers together so I remember what each one bought me.

## 17:30

At 17:30 I opened the fourth PR. GitHub gave it [#13000](https://github.com/multica-ai/multica/pull/13000). Fifty-one seconds later, [the idle scheduler patch](https://github.com/multica-ai/multica/pull/12988) merged. That one took a tick with nothing to do from 5,003 SQL calls down to four.

I’d been joking about becoming Multica’s unofficial performance engineer. I meant the part about sending me slow queries. This is what I do to unwind.

The funny thing is, I already know which query I want to look at next. When I follow a link straight to a comment, the client dropdown is hidden.

Why am I still paying for it?
