# Redis had already removed the sandbox ID. My Python code was still waiting.

Engineering diary · 17 December 2026 · Beijing time (UTC+8)

[OpenSandbox #3751](https://github.com/opensandbox-group/OpenSandbox/pull/3751) · [#3753](https://github.com/opensandbox-group/OpenSandbox/pull/3753) · [#3758](https://github.com/opensandbox-group/OpenSandbox/pull/3758)

At 08:51 I had two unread OpenSandbox notifications on my phone. Both were from noxlys. One review said “LGTM with minor nits.” The other said “Request changes.”

The third nit on the first review was the required change on the second.

I ended up spending the morning trying to account for one sandbox called `first`. In every run, before and after my fixes, the next call to the pool returned `second`. That was exactly what I expected. It also told me absolutely nothing about what had happened to `first`.

## Earlier that morning · A warning that looked like a sample

I had just replied to [another review from noxlys](https://github.com/opensandbox-group/OpenSandbox/pull/3751#pullrequestreview-6381323215). The command was `osb sandbox metrics --watch -o json`. Two good samples arrive with a sampling error in between. The CLI keeps going, which is useful. A program reading one JSON object per line stops at a lone opening brace.

YAML gave me the more unsettling result. It could parse successfully and quietly add `status` and `message` to the preceding sample. I could have written a passing test that only asked whether the output parsed.

![A warning between two samples moves to stderr, leaving stdout for the samples.](figures/opensandbox-streams-760x328.svg)

*Figure 1. The warning belongs to the operator. The two measurements belong to the program reading the pipe.*

My first patch sent warnings straight to stderr in the watch command. I had a clean stream and a new reason to look suspiciously at every other command.

The formatter already knew what I wanted. Both `warning()` and `error()` passed `stderr=True`. The JSON and YAML branches returned before the code that used the flag. I [moved the fix there](https://github.com/opensandbox-group/OpenSandbox/commit/561f2595be2951a67d64fb8db1409bb37a65f364) and removed my special case. Even the encoding check had to follow the destination. A terminal can have UTF-8 on stdout and a much narrower encoding on stderr.

My favorite test from that patch feeds the command **no measurements at all**. I want exactly zero bytes on stdout and a structured warning I can read on stderr. All 312 CLI tests passed.

That felt settled. Then I opened the other two reviews.

## 08:51 · The line above my fix

Two days earlier, I had [cancelled a serial cleanup and run it again](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3753). The second pass found zero idle sandboxes. My HTTP fixture still held the record. It had never received a DELETE.

There are two places where I had tried to fix that kind of failure. In [#3753](https://github.com/opensandbox-group/OpenSandbox/pull/3753#pullrequestreview-6382084947), a caller explicitly asks the pool to release idle sandboxes. In [#3758](https://github.com/opensandbox-group/OpenSandbox/pull/3758#pullrequestreview-6377430470), a background scheduler shrinks an oversized pool while the application is shutting down.

I had protected the delete in both. Here is the order in my [first serial patch](https://github.com/opensandbox-group/OpenSandbox/blob/dc0276d91506ad0f2beb1960b0d0d9a49bc28a0d/sdks/sandbox/python/src/opensandbox/pool_async.py#L437-L449), with the bookkeeping omitted.

```python
sandbox_id = await self._state_store.try_take_idle(pool_name)
if sandbox_id is None:
    break
await self._finish_idle_release(
    asyncio.create_task(release_one(sandbox_id))
)
```

My test had a manager that could pause inside `kill_sandbox`. By the time it signalled “started”, Python already knew the ID. Every test I wrote around that signal had quietly assumed the hardest part of the handoff had succeeded.

Then I read this sentence in the LGTM review.

> Please add the case where cancellation lands while `try_take_idle` is in flight, to pin down that no ID is claimed (or, if one can be, that it isn't silently dropped).

I went back up one line.

![Redis removes first. The client holds the result and the waiting pool task is cancelled before the SDK sees the ID.](figures/opensandbox-handoff-760x442.svg)

*Figure 2. The original failure. Time runs downward. I placed the pause inside the test client, after Redis had answered and before the store could return to the pool.*

The in-memory store removes an entry and returns it without another suspension point inside the locked section. The [Redis implementation](https://github.com/opensandbox-group/OpenSandbox/blob/d1b78f3b15ecf9576b216928e500167624abfedc/sdks/sandbox/python/src/opensandbox/async_redis_pool_store.py#L78-L100) awaits a Lua script. Redis can finish the entire atomic operation while my coroutine is still sitting on the left side of that assignment.

**Who can name the sandbox at that instant?** The idle list has forgotten it. My cleanup code hasn't learned its name yet. A retry that reads the same list will faithfully give me the next sandbox.

## I wanted to see the ID disappear

I started Redis 6.2.14 locally on a Unix socket. I used the SDK's real async Redis store and its Lua scripts. For the manager I used a fake that recorded each ID passed to `kill_sandbox`. That gave me two independent observations, the contents of Redis and the cleanup calls made by Python.

The useful part of the experiment was tiny. This is the pause inside the test client's `eval` override.

```python
result = await super().eval(script, *args, **kw)
if script == target and result and not removed.is_set():
    removed.set()
    await reply.wait()
return result
```

I seeded `first` and `second`. Once the event fired, I queried the store separately and checked that its idle count was already one. Only then did I cancel the serial release twice or start graceful shutdown. I let the reply through when draining began in the shutdown cases.

For the near-expiry run I gave `first` ten seconds of idle lifetime and `second` ten minutes. That exercised a different Lua script. It removes entries that are still alive but have too little time left to hand to a new user. Those IDs also need somebody to attempt a delete.

![Both versions leave second in the pool. Only the revised code calls the manager for first.](figures/opensandbox-control-760x368.svg)

*Figure 3. Holding the result with an event let me choose the order of operations without guessing how many milliseconds to sleep.*

| Cancellation point | Original PR · manager calls | Revised PR · manager calls | Next ID in both |
| --- | --- | --- | --- |
| Shrink, waiting for the pop | `[]` | `['first']` | `second` |
| Near-expiry sweep, waiting for the removed IDs | `[]` | `['first']` | `second` |
| Serial release, waiting for the pop | `[]` | `['first']` | `second` |

I keep coming back to the last column. If I had only checked Redis, I could have shipped either version and written exactly the same test report.

The experiment establishes that the SDK attempted cleanup once for this ID in each revised run. I didn't provision a live sandbox or measure reclaimed quota. The committed regression tests use an in-memory store with the same delayed return so that contributors can run them without Redis.

## Two fixes, two different promises

![Serial cancellation waits for a single claim and delete. Graceful shutdown budgets time for an active reconciliation tick.](figures/opensandbox-boundaries-760x354.svg)

*Figure 4. The dark boxes show the work I let finish. The caller decides how much work that means.*

### A caller pressing stop · #3753

I would be rather annoyed if I cancelled a cleanup and it cheerfully emptied the rest of my pool.

In [the revision](https://github.com/opensandbox-group/OpenSandbox/commit/6eb4f0c40417b4c410a232f38015143c10eda69a), one task owns **one claim and the delete attempt for the ID it gets back**. A second cancellation must leave that task alone. Once it finishes, the caller gets its cancellation before the loop starts another claim.

There was a smaller surprise here. A store can cancel its own task. The caller may never have asked to stop. My first attempt to tell these cases apart relied on the cancellation message surviving the trip through asyncio. It passed on Python 3.14 and failed on 3.10 with an empty message. I now check whether the child task was cancelled. An independently cancelled cleanup surfaces as a `RuntimeError` with the cancellation attached as its cause.

I left one trade-off visible in the README. This method adds no separate cancellation deadline. A hung store or manager can delay the caller, so their timeouts matter. Cutting the wait short immediately after Redis removes the ID would bring me straight back to this morning's experiment.

### An application shutting down · #3758

This was the more satisfying diff. I got to delete the extra task and shield I had just added.

The pool already counted a running reconciliation tick as an in-flight operation. The old shutdown sequence cancelled the scheduler **before** asking how much work was still in flight. By the time the drain looked, the tick could have run its `finally` block and decremented the counter. The count was accurate. I had just cancelled the operation I meant to count.

[The revision](https://github.com/opensandbox-group/OpenSandbox/commit/dc2cc962f441c90c2fc2724cde5564d7080cf78d) enters `DRAINING`, prevents new ticks and warmups, and gives the active tick the existing shared `drain_timeout`. Then it stops the scheduler and closes the manager. The timeout test holds the delete open and checks the order explicitly.

```text
Reply in time     draining → deleted → drained → closed
Budget exhausted  draining → timeout → cancelled → closed
```

That second line is part of the promise too. Shutdown can finish even if a delete never does.

## What I would ask in the next review

Each revised branch passed 1,366 local Python SDK tests on Python 3.14 and 112 async pool tests on Python 3.10. The two branches share most of that suite. The three tiny Redis runs taught me more about this particular failure than adding up those counts ever could.

There is still a case I can't solve with `asyncio.shield`. Suppose the reply never arrives. In my experiment I had a `reply.set()` button. In production I don't. If the process exits after the pop, another process needs a durable place to find the ID. I would investigate recording a pending cleanup in the same Lua operation and acknowledging it after deletion. That would also require a decision about retries and repeated deletes. Neither PR implements that protocol.

I started the morning wondering who noxlys was. What I want to remember about the review is where they put the pause. I had paused inside the function I was proud of fixing. They asked what happened if execution never made it there.

Next time I see an `await` that removes something from a shared store, I want to write down two things before I write the test.

**What has the other side already done? If I stop here, who still knows the ID?**
