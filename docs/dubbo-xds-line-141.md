# Why two unrelated Dubbo PRs failed at line 141

[Dubbo PR #16731](https://github.com/apache/dubbo/pull/16731) · [Contribution report](https://teavamc.github.io/contributions/dubbo-pr-16731/)

The first time I saw this failure, I went back to my diff. The second time, I went back to the line number.

I was working on [registry rollback in #16716](https://github.com/apache/dubbo/pull/16716) and [Micrometer tracing in #16721](https://github.com/apache/dubbo/pull/16721). One failed on JDK 17, the other on JDK 8. Both landed here.

```text
XdsDualProtocolTest.java:141
expected: <IllegalStateException> but was: <null>
```

The [Java 8 job](https://github.com/apache/dubbo/actions/runs/49492266019/job/152366298601) had passed both of my new tracing tests. I had an approval on the PR. I was still asking someone with the right permissions to run CI again.

That last part got to me. Every time this happened, I had to put down one problem, work out whether I had introduced a second one, explain the evidence in public, and wait for another build. A green rerun would get me through the day. It would leave the next contributor staring at exactly the same line.

So I went looking for the missing exception. **I found it sitting in a worker that had already caught it.**

![The registry and tracing PRs and the upstream checkout all produced null at the same assertion.](figures/dubbo-xds-line-141-760x378.svg)

*Figure 1. I could take both of my changes out of the picture and still get the same failure.*

## How I nearly blamed the tracing patch

My first local comparison looked bad for my PR. On Zulu 8 with JaCoCo, the parent passed all four xDS tests. My branch passed three. Then I ran the failing method alone.

| Run | Parent | Tracing PR |
| --- | --- | --- |
| Whole class | 4 passed | 3 passed, line 141 failed |
| First isolated run | Line 141 failed | Passed |
| Second isolated run | Passed | Passed |

If I had stopped after the first row, I would have spent more time reading Micrometer code. The second row was the useful one. I could reproduce the assertion without my change. I [posted the comparison](https://github.com/apache/dubbo/pull/16721#issuecomment-7738681997) and repeated the investigation on [Dubbo 3.3 at 28953c4](https://github.com/apache/dubbo/tree/28953c476b905f175ccd25b633a00b0a0091207c).

Those runs told me where to look. Three observations per revision tell me very little about how often this happens.

## There are two waits in three lines of Java

The [test](https://github.com/apache/dubbo/blob/28953c476b905f175ccd25b633a00b0a0091207c/dubbo-xds/src/test/java/org/apache/dubbo/xds/registry/XdsDualProtocolTest.java#L133-L150) runs two protocols side by side. It changes the cluster configuration for the binary Dubbo service, checks that its addresses disappear, makes a call through Triple to verify that it still works, then restores the binary service. The assertion in the middle asks why the binary target lost its addresses.

```java
await(() -> f.binaryDirectory.getAllInvokers().isEmpty());
assertEquals(
        "IllegalStateException",
        discovery.inspectTargets().join().get(BINARY_KEY).getLastError());
```

I almost read straight past the `join()`. Surely I had waited for the result?

I had. **Which result?**

The first wait observes the directory. The second waits for [a diagnostic snapshot scheduled on the discovery state thread](https://github.com/apache/dubbo/blob/28953c476b905f175ccd25b633a00b0a0091207c/dubbo-xds/src/main/java/org/apache/dubbo/xds/registry/XdsServiceDiscovery.java#L865-L892). That thread can answer a perfectly good question about the present while a worker is still preparing the answer I want.

![The discovery thread publishes withdrawal, answers an inspection, and only later records the worker result.](figures/dubbo-xds-schedule-760x508.svg)

*Figure 2. One possible ordering, read from top to bottom. The spacing shows order only. A completed inspection can precede the worker’s submission.*

In [update()](https://github.com/apache/dubbo/blob/28953c476b905f175ccd25b633a00b0a0091207c/dubbo-xds/src/main/java/org/apache/dubbo/xds/registry/XdsServiceDiscovery.java#L405-L443), the two calls that matter are adjacent.

```java
publish(binding);
requestDispatch();
```

The directory can lose its old addresses at the first call. The second requests more work. A [metadata worker](https://github.com/apache/dubbo/blob/28953c476b905f175ccd25b633a00b0a0091207c/dubbo-xds/src/main/java/org/apache/dubbo/xds/registry/XdsServiceDiscovery.java#L1083-L1109) catches the exception and stores it in its task result. When the worker exits, it schedules `finished()` on the state thread. For a current task, [complete()](https://github.com/apache/dubbo/blob/28953c476b905f175ccd25b633a00b0a0091207c/dubbo-xds/src/main/java/org/apache/dubbo/xds/registry/XdsServiceDiscovery.java#L531-L587) increments the failure counter and updates `lastError`.

Now I had two possible orders on **one serialized thread**. Process the worker result first and the assertion passes. Answer the inspection first and it can fail. Even perfect visibility of every write leaves that second order intact.

## I held the exception still

In a temporary copy I put a latch immediately after the worker stored the caught exception. The discovery thread remained free to answer inspections. I let the test read the target, released the worker in a `finally` block, waited for the failure count to advance, and inspected the same target again.

```text
PROBE worker failed IllegalStateException
PROBE empty available=0 error=null failuresDelta=0
PROBE after release error=IllegalStateException
```

![While the worker is paused, the target has zero available instances, zero new failures and a null error. Releasing the worker exposes IllegalStateException.](figures/dubbo-xds-hold-760x382.svg)

*Figure 3. The exception already existed at the first inspection. I changed when the worker could hand it back.*

That was the moment I stopped wanting a rerun. I could hold the test in the exact state that had been so hard to catch in CI. I could also let it out.

With the latch removed, I caught an even earlier observation. The directory went empty and the test read `null` **before** the worker logged the exception. Both schedules fit the same explanation. The test had no reason to expect a recorded failure yet.

## Three added lines, including the comment

I wanted the test to tell me if Dubbo reported the wrong exception. Waiting until the string happened to equal `"IllegalStateException"` would turn a useful mismatch into a timeout. Waiting for any nonempty string would accept an old diagnostic as evidence of progress.

I used the binary target’s failure count as a baseline before sending the update. Here is the [patch I submitted in #16731](https://github.com/apache/dubbo/pull/16731/files), with the unchanged setup abbreviated.

```diff
+long failures = discovery.inspectTargets().join().get(BINARY_KEY).getMetadataFailures();
 // Existing cluster override and CDS update
 await(() -> f.binaryDirectory.getAllInvokers().isEmpty());
+// Withdrawal is published before the asynchronous metadata failure is recorded.
+await(() -> discovery.inspectTargets().join().get(BINARY_KEY).getMetadataFailures() > failures);
 assertEquals(
         "IllegalStateException",
         discovery.inspectTargets().join().get(BINARY_KEY).getLastError());
```

![The patch adds a wait for a new failure on the binary target before reading lastError. Both paths retain the same exception assertion.](figures/dubbo-xds-verdict-760x412.svg)

*Figure 4. The wait answers “Has a new failure been recorded?” The assertion answers “Was it the expected failure?”*

There is a subtle detail here. The counter increments a few lines **before** the assignment to `lastError`. Why haven’t I just moved the race?

Both writes happen inside the same `complete()` call on the single state thread. The inspection that observes the increment runs on that thread too. It cannot cut into the middle of that call. The worker handoff was the gap, and I now wait on the far side of it.

A counter still has limits. It establishes progress for this target in this controlled fixture. If several unrelated operations could fail concurrently on the same target, I would want an operation ID or generation before attributing a particular failure to a particular update.

## What I checked

| Local check | Observation |
| --- | --- |
| Unchanged upstream, JDK 8 with JaCoCo | Line 141 failed |
| Worker held after catching the exception | Original assertion read null |
| Candidate with controlled completion, JDK 8 | Passed |
| Candidate, full XdsDualProtocolTest on JDK 8 | 4 of 4 passed |
| Candidate, affected method on JDK 17 | 5 consecutive passes |
| Spotless for dubbo-xds | Passed |

One exploratory run with a different wait timed out during fixture initialization, before the assertion. I kept that separate. These are targeted local results. I did not run the entire Dubbo matrix, and I have no evidence that every red xDS job shares this cause. The [submitted commit](https://github.com/teavamc/incubator-dubbo/commit/1418c60d72ea0b76b8c758781ae2100dfdb33fde) changes one test file. All probes stayed local.

## The question I’m taking back to my agent loops

In [the DeerFlow wake-up case](https://teavamc.github.io/notes/deer-flow-goal-wakeups/), I had a perfectly readable assistant reply. It belonged to the previous turn. In Dubbo, I had a perfectly readable snapshot. The result I needed belonged to a later step.

One observation was too old. The other was too early. Both looked convincing because the read itself had succeeded.

I now like to put a finger on the assertion and ask **which piece of code produces the evidence this line consumes, and what made it finish before I got here?**

At line 141, I could point to the producer. I couldn’t draw the arrow back to the test. That missing arrow cost me two trips through CI and took three lines to put on the page.
