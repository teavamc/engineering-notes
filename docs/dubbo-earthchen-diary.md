# Five Dubbo approvals in seventeen seconds, and two releases I nearly skipped

Engineering diary · 16 December 2026 · Beijing time (UTC+8)

[Dubbo PR #16735](https://github.com/apache/dubbo/pull/16735) · [Dubbo PR #16733](https://github.com/apache/dubbo/pull/16733) · [Dubbo PR #16729](https://github.com/apache/dubbo/pull/16729) · [Dubbo PR #16730](https://github.com/apache/dubbo/pull/16730) · [Dubbo PR #16721](https://github.com/apache/dubbo/pull/16721)

At 20:02:43, EarthChen approved my fix for a test that kept timing out. At 20:03:00, he approved my tracing fix. Three more approvals landed in between.

I was delighted. Then I opened the first one.

> Approve. I reproduced this. In 10 cold-JVM runs of one `XdsRetryTest` method under CPU contention, base failed 10/10 and this head passed 10/10.

[That review](https://github.com/apache/dubbo/pull/16735#pullrequestreview-6370706370) is the reason I’m writing this down tonight. GitHub can tell me when somebody clicked *Approve*. Seventeen seconds tells me almost nothing about what it took to write those five reviews.

## Earlier today · How did I end up debugging xDS?

I had been working on [registry rollback](https://github.com/apache/dubbo/pull/16716) and [missing traces](https://github.com/apache/dubbo/pull/16721). I was also following a question from my own LocalMCP work. If I can turn a local method into a tool, how much would it take to do the same with a Dubbo service? That got me reading how Dubbo discovers tools and describes their arguments.

Somewhere along the way, I acquired a very specific interest in line 141 of a test I hadn’t touched.

Both tracing tests had passed. The Java 8 job was red. The registry PR had failed on Java 17 at exactly the same line. Each time I had to stop, read through another build, explain why I thought the failure was unrelated, and wait for somebody with permission to run it again.

The question I kept coming back to was simple. What was that test actually waiting for?

![The same xDS assertion blocked two PRs. The fix exposed separate metadata and startup failures in CI.](figures/dubbo-diary-ci-760x414.svg)

*Figure 1. The arrows follow my investigation. Each lower box names the PR I opened in response to a failure on the job above it.*

I [held the metadata worker at the point where the exception had been caught](https://teavamc.github.io/notes/dubbo-xds-line-141/). The directory was already empty, so the wait had returned. The discovery snapshot still showed a null error while the worker was preparing to publish the exception. I opened [#16731](https://github.com/apache/dubbo/pull/16731) to wait for the relevant count to advance.

Three lines changed. Two more jobs went red. I laughed.

On [Java 21](https://github.com/apache/dubbo/actions/runs/49756030314/job/153296405444#step:10:1), Maven had skipped xDS entirely. A metadata test expected three writes and saw two. On [Java 11](https://github.com/apache/dubbo/actions/runs/49756030314/job/153296405428#step:10:1), a test about malformed fault policies failed before it sent a single malformed update. It was still trying to construct its fixture.

Those became [#16733](https://teavamc.github.io/contributions/dubbo-pr-16733/) and [#16735](https://teavamc.github.io/contributions/dubbo-pr-16735/). I wanted a separate answer to each failure. I also wanted to get back to the work I’d started.

## 19:00–19:20 · What actually happened in Actions

Four notifications showed up in my inbox. EarthChen had brought the latest `3.3` into four of my branches, including his [fix for shared models left behind by an HTTP/3 test](https://github.com/apache/dubbo/pull/16734). I checked the merge diffs. Each brought in the same test file. My patches were intact.

The fresh runs, including [the one for #16735](https://github.com/apache/dubbo/actions/runs/49783531384), initially showed `action_required`. The second attempts listed AlbumenJ as the triggering actor. I’d been wondering whether I had to wait for him personally. I learned that a maintainer with write access can approve a fork workflow. That approval lets the jobs run. The code review was still ahead of me.

I even tried to submit #16735 twice. GitHub said a pull request already existed for my branch. For once, a red banner was good news.

## 20:02:43 · How much time was I buying?

I’m wary of my own patches that make a timeout longer. Give a broken test fifteen seconds and I might just have made everybody wait ten seconds longer to learn the same thing.

So earlier I’d tried something slightly odd. [I let a failed test carry on.](https://teavamc.github.io/notes/dubbo-xds-fixture/)

With Codex helping me run the experiments, I put two cold JVMs on one logical CPU. When the original five seconds expired, I kept the assertion, delayed cleanup and continued polling. I didn’t change the routes or restart either provider. I wanted to know whether the two invokers would ever become available on their own.

![Two local processes became ready at 10.585 and 9.274 seconds. EarthChen separately recorded ten failures before and ten passes after.](figures/dubbo-diary-cold-760x450.svg)

*Figure 2. The dark segments show time after the original deadline. Each mark below represents one of EarthChen’s runs. We used different tests that share the same fixture.*

In both of my runs, the connection refusals I’d been so interested in appeared **after cleanup began**. I deliberately gave Green the wrong port in another experiment. Blue answered its metadata request. The late connection error named Blue.

That last bit still bothers me. With only the line above the Surefire failure in front of me, I could have spent an afternoon investigating the healthy port.

EarthChen’s failures showed two endpoints and zero instances. He saw startup take about eight seconds under load. His ten runs gave me a second way to reproduce the failure. We still don’t know exactly where the original runner spent its five seconds.

We kept fifteen seconds for startup only. Both invokers still have to become available. The later waits stay at five seconds. If startup keeps getting slower, I want to measure where that time goes.

## 20:02:45 · My favorite caveat

In [the metadata review](https://github.com/apache/dubbo/pull/16733#pullrequestreview-6370706808), EarthChen wrote that he couldn’t reproduce the flake naturally. Twelve runs on the base and twelve on the patch, all green.

I’m glad he included that.

I had held the third write and watched the test read two entries. He put a 300 ms delay in the provider store and caught it reading **one**. We had made the same mistake visible at different moments.

The executor runs three tasks one at a time. The first completed task satisfies the old wait. The test then counts whatever happens to be in the store. One, two and three are all possible by the time it looks.

EarthChen also mentioned the tempting shortcut of counting three completed tasks. That would make the test depend on how the implementation divides up the work. We kept the condition I actually cared about.

```java
await().untilAsserted(() -> assertEquals(3, abstractMetadataReport.store.size()));
```

All 36 module tests passed in his run. I left the code alone and [thanked him for recording the difference](https://github.com/apache/dubbo/pull/16733#issuecomment-7770468442) between a race he could force and one he’d seen happen by itself.

## 20:02:47 and 20:02:49 · Back to the tools

Two seconds apart, the next reviews took me back to the question that had got me reading Dubbo MCP.

A Java developer sees `List<Integer>[]`. A tool client saw strings inside the lists. On the old code, [EarthChen got all seven new schema tests to fail](https://github.com/apache/dubbo/pull/16730#pullrequestreview-6370707361). With the patch the module passed 96 tests. He also pointed out that one of my own assertions was hard to read.

Fair. I’d spent all this time trying to preserve the meaning of a nested type and then made the next reader count calls to `getItems()`.

At 20:12 I [named the intermediate schema](https://github.com/apache/dubbo/commit/7b6b052ae1bacab77908be4ec39f78e8e72fe681) in the map-value test. For `Map<String, List<Boolean>[]>`, the array item is a list. Calling it `flagList` gives the last assertion a subject.

```java
TypeSchemaUtils.TypeSchemaInfo flagList =
        resolveField("flags").getAdditionalProperties().getItems();
assertEquals("boolean", flagList.getItems().getType());
```

[The other review](https://github.com/apache/dubbo/pull/16729#pullrequestreview-6370707807) answered the question I’d worry about when deleting a map. Would the registry and the listener agree on the key? EarthChen traced both paths to `buildServiceKey`. He also reproduced the missing removal of a tool discovered at startup. All 90 MCP tests passed on that branch.

I updated the description to say exactly which log line disappeared. The registry still reports the service name and the number of tools it removed. I found no separate issue for either problem and recorded that on both PRs. [One reply](https://github.com/apache/dubbo/pull/16729#issuecomment-7770459281) covered ownership and logging. [The other](https://github.com/apache/dubbo/pull/16730#issuecomment-7770463498) covered the test and the schema.

## 20:03 · The two versions between us

The last review opened with [“Approve. This is a real bug.”](https://github.com/apache/dubbo/pull/16721#pullrequestreview-6370710545)

A Triple request could succeed and leave no server span. Both filters used an internal Micrometer class, `NoopObservationRegistry`, as the condition for activating them. My patch checked the public `ObservationRegistry` interface they already used.

I’d written “Micrometer 1.16.” EarthChen had found the internal class in 1.16.2 and found it missing in 1.16.5. He suggested narrowing the description to 1.16.5+.

It sounded like a one-sentence edit. But there were two releases sitting between those numbers.

![The internal class disappears between 1.16.2 and 1.16.3. Only the original filters fail the activation tests.](figures/dubbo-diary-gap-760x354.svg)

*Figure 3. I checked the published JARs, then ran both real SPI activation tests on JDK 17. Each column covers the provider and the consumer.*

I pulled 1.16.3 and 1.16.4 from Maven Central. The class was already gone in both. I ran the original filters and the patched filters against five releases, including 1.15.12, which EarthChen hadn’t had available offline. Both versions of the filters passed on 1.15.12 and 1.16.2. From 1.16.3 through 1.16.5, both original filters failed to activate and both patched filters worked.

I changed the opening paragraph to **1.16.3 in the 1.16 line**. I [removed a date from the test Javadoc](https://github.com/apache/dubbo/commit/9aed97cd03b2a8261c2d7cebe9c20f2ef691ccd3). The tracing module passed all 23 tests.

The date took two deleted lines. The sentence took ten test runs. I’m particularly happy about the sentence. Somebody on 1.16.4 could have read “1.16.5+” and ruled out exactly the problem they had.

## 20:14 · One last way to lose the evidence

I went back to the first review. EarthChen had left a non-blocking question about `close()`. What if cleanup itself throws?

I’d just spent all that effort trying to recover the state from before teardown. My new error message carefully saved that state. Then I called `close()` in a `finally` block, where a second exception could prevent anyone from seeing it.

![The follow-up preserves the readiness snapshot and attaches the cleanup error to the original assertion.](figures/dubbo-diary-close-760x420.svg)

*Figure 4. I forced both failures in a scratch copy. The right side shows the exception chain I verified.*

I [attached the cleanup failure to the original assertion](https://github.com/apache/dubbo/commit/b9641ac42db19407202b3fd5b8f1eeae331c28e5) with `addSuppressed`. Then I broke Green again and made cleanup throw an `IOException`. This time the first line still told me I had two endpoints, one instance and one invoker. The cleanup failure was right there underneath.

The first run of the two xDS classes finished 15/16. Of course it did.

A separate pushback test expected two attempts and saw one. It had got through startup and was testing a 420 ms deadline. I ran both classes again on their own. All 16 passed. I left that deadline untouched. One passing rerun gives me very little to say about why the first run failed.

## 20:22 · All done and followed

I asked why we were editing the PR descriptions when we could just reply to EarthChen. By the end of the evening I wanted both. Someone looking up a missing span deserves the right version in the first paragraph. The person who spotted the gap deserves to hear [what I found when I went back](https://github.com/apache/dubbo/pull/16721#issuecomment-7770453223).

I used Codex to help trace the failures, run the experiments and prepare the changes. I edited the descriptions on GitHub and posted the five replies myself. [The last one](https://github.com/apache/dubbo/pull/16735#issuecomment-7770473246) went out at 20:22:40. All five PRs were still open when I checked.

Then I followed EarthChen.

I typed “all done and followed” and ended up asking how to say that in English. Apparently I’d done two different things. I’d *followed up* on five reviews. And I’d *followed* the person who wrote them.

I want to remember one thing the next time I’m on the other side of a review. If I take the trouble to run somebody’s patch, I’ll tell them what happened on the base, what I changed to make the failure appear, and what I couldn’t reproduce. I know exactly how much I got out of reading those three things tonight.

**Contribution reports** · [#16735](https://teavamc.github.io/contributions/dubbo-pr-16735/) · [#16733](https://teavamc.github.io/contributions/dubbo-pr-16733/) · [#16729](https://teavamc.github.io/contributions/dubbo-pr-16729/) · [#16730](https://teavamc.github.io/contributions/dubbo-pr-16730/) · [#16721](https://teavamc.github.io/contributions/dubbo-pr-16721/)
