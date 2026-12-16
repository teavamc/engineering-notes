# Why Dubbo reported a connection failure after both invokers were ready

[Dubbo PR #16735](https://github.com/apache/dubbo/pull/16735) · [Original run on #16731](https://github.com/apache/dubbo/pull/16731) · [Java 11 job](https://github.com/apache/dubbo/actions/runs/49756030314/job/153296405428#step:10:1) · [My earlier investigation at line 141](https://teavamc.github.io/notes/dubbo-xds-line-141/)

I sent a three-line fix for a flaky test. Two more tests went red on the fix itself.

On Java 21, [the build](https://github.com/apache/dubbo/actions/runs/49756030314/job/153296405444#step:10:1) stopped in `AbstractMetadataReportTest.testPublishAll`. The xDS module never ran. I could hold the third write, watch the test read two entries, and release it. In [#16733](https://github.com/apache/dubbo/pull/16733) I changed the wait to observe all three entries. Dropping the third write still failed the test.

Java 11 was harder. The line immediately above the failure said `Failed to connect to server`. I wanted to know which server. By the end of the experiment I was asking **whether the test had already failed when the client tried to connect**.

## The test never sent the malformed update

Two excerpts with matching line numbers describe one failure. I counted it once. The stack, read from the test down, was short.

```text
XdsFaultResourceValidationTest.java:121     new Fixture()
XdsRetryTest.java:676                      constructor delegation
XdsRetryTest.java:720                      wait for two available invokers
XdsRetryTest.java:880                      Condition did not become true
```

[Line 121](https://github.com/apache/dubbo/blob/28953c476b905f175ccd25b633a00b0a0091207c/dubbo-xds/src/test/java/org/apache/dubbo/xds/registry/XdsFaultResourceValidationTest.java#L120-L128) opens a try-with-resources block. The constructor threw before the test could challenge the last good policy. I found the same setup failure in [#16723](https://github.com/apache/dubbo/pull/16723#issuecomment-7756008334) and [#16654](https://github.com/apache/dubbo/pull/16654#issuecomment-7648849466). The stack tells me which condition expired. It leaves several possible explanations open.

[The fixture](https://github.com/apache/dubbo/blob/28953c476b905f175ccd25b633a00b0a0091207c/dubbo-xds/src/test/java/org/apache/dubbo/xds/registry/XdsRetryTest.java#L689-L731) exports Blue, a replacement, and Green. Only Blue and Green appear in the initial endpoint assignments. Blue gets 100% of the initial route weight. Green still has to be ready. A successful RPC to Blue alone would weaken the contract.

![Baseline from endpoint announcement through metadata to two available invokers](figures/dubbo-fixture-chain-760x438.svg)

*Figure 1. Each timestamp records what the probe had seen by that point. The graph can be complete while the directory is still empty.*

The five-second clock starts after subscription and the call to `ads.endpoints`. Export time is outside it. The remaining work includes receiving resources, fetching provider metadata over Triple, publishing instances and bringing up business clients. [The fetcher](https://github.com/apache/dubbo/blob/28953c476b905f175ccd25b633a00b0a0091207c/dubbo-xds/src/main/java/org/apache/dubbo/xds/registry/PointToPointMetadataFetcher.java#L79-L137) destroys its temporary invoker in a finally block. A successful metadata call proves that one client worked at that moment. The business client still has to connect.

## I let a failed test keep running

I used Dubbo 3.3 at `28953c4`, Java 11, JUnit Platform, JaCoCo and two advertised processors per JVM. Both tests passed in the original class run. For the stress experiment I launched two fresh JVMs on the same logical CPU, each selecting only the failing method. This deliberately puts pressure on cold initialization. I have no CPU measurements from the GitHub runner.

In the first pair the unchanged test failed at the exact lines above. Its snapshot showed a ready graph, two endpoints, zero instances and no recorded error. The log then showed an interrupted extension load inside `TripleProtocol.refer` on the metadata worker, followed by connection refusals. The instrumented sibling was still waiting for its graph.

For the next pair I kept the five-second failure, deferred cleanup for up to twenty more seconds and polled the same condition. I rethrew the original assertion even when the clients recovered. I changed no endpoint, route or provider during that extra window.

![The two JVMs recovered after 9.274 and 10.585 seconds](figures/dubbo-fixture-time-760x352.svg)

*Figure 2. The two slow observations came from the same pair. The solo observation used the same probe. These are individual runs, not a latency distribution.*

Both graphs were incomplete at timeout. Close to the deadline A was waiting for cluster discovery (CDS), B for endpoint discovery (EDS). Both later recorded two metadata failures, retried and reached two available invokers. [Discovery schedules retries with backoff and jitter](https://github.com/apache/dubbo/blob/28953c476b905f175ccd25b633a00b0a0091207c/dubbo-xds/src/main/java/org/apache/dubbo/xds/registry/XdsServiceDiscovery.java#L575-L672). The samples cannot assign every millisecond to a particular worker.

Then came the part I would have missed by reading the log backwards. In **both** processes every observed TCP refusal came after the marker at the start of `Fixture.close()`. [Cleanup](https://github.com/apache/dubbo/blob/28953c476b905f175ccd25b633a00b0a0091207c/dubbo-xds/src/test/java/org/apache/dubbo/xds/registry/XdsRetryTest.java#L851-L866) destroys the registry, unexports services and tears down protocols and frameworks. The client can log a failed reconnect while that work proceeds. The remote excerpt retains only one line before the Surefire failure header. It loses the snapshot printed before cleanup.

## I deliberately broke Green

![Green was assigned an unused port but the late connection error named Blue](figures/dubbo-fixture-port-760x376.svg)

*Figure 3. Blue’s metadata handler ran. I held Green’s incorrect mapping beyond the deadline. The final error named Blue’s port after cleanup started.*

I also separated the other ways to reach the same assertion. Each row describes a local observation. I sampled discovery asynchronously, so its counts and the directory can differ briefly.

| Change | Observed result |
| --- | --- |
| Hold Green’s EDS assignment for 2.5 seconds | Ready after 3.687 seconds |
| Hold it for 6.2 seconds | Graph incomplete, zero endpoints at failure |
| Delay every Green metadata reply by 400 ms | Ready after 2.245 seconds |
| Delay every Green reply by 1.4 seconds | Two endpoints, one instance, `StatusRpcException` |
| Delay only the first Green reply by 2 seconds | A second request arrived and readiness took 4.421 seconds |
| Advertise the local interface address directly | Ready after 3.859 seconds |
| Force loopback-only listeners while dialing the interface | Two endpoints, zero instances, `StatusRpcException` |

The ordinary fixture advertises loopback. I observed wildcard listeners and clients dialing the machine’s interface address. [AbstractClient](https://github.com/apache/dubbo/blob/28953c476b905f175ccd25b633a00b0a0091207c/dubbo-remoting/dubbo-remoting-api/src/main/java/org/apache/dubbo/remoting/transport/AbstractClient.java#L186-L188) applies `filterLocalHost`. That combination worked locally. Seeing the runner’s IP in a log is weak evidence for changing the advertised host.

I also forced both sides onto loopback. One run reached two instances with both invokers unavailable and logged `StacklessClosedChannelException`. A repeat with TCP tracing passed. I cannot explain that first channel closure yet. It is a reason to retain the availability check even when the discovery counts look perfect.

## What I would change

The earlier line-141 fix changed **what** the test waited for. Here I want to preserve exactly what it waits for. I tried a [local experiment](../experiments/dubbo/fixture-startup.patch) giving only the constructor 15 seconds. All other waits kept five seconds.

I ran one pair with the trial change and one fresh pair with the original bytecode under the same CPU constraint. Both trial processes passed the entire method. Both original processes failed in the constructor, one with zero endpoints and the other with two endpoints and zero instances. With the trial change and a permanently incorrect Green port, the test still failed with two endpoints and one instance.

The trial value sits above the two observed recoveries. I would want more runs before choosing a permanent default. A longer budget also means waiting longer for a genuinely broken configuration.

To reproduce the pressure on Linux, I picked one CPU allowed by the current process. I started two copies of the following command together, using separate working data and coverage files. `TEST_CP` includes the compiled module, test dependencies and JUnit console launcher. I also supplied the Byte Buddy agent for Mockito.

```bash
taskset -c "$CPU" java -XX:ActiveProcessorCount=2 -Duser.home="$RUN_HOME" \
  -javaagent:"$BYTE_BUDDY_AGENT" \
  -javaagent:"$JACOCO"=destfile="$RUN.exec",includes=org.apache.dubbo.* \
  -cp "$TEST_CP" org.junit.platform.console.ConsoleLauncher execute \
  -m 'org.apache.dubbo.xds.registry.XdsFaultResourceValidationTest#malformedGlobalFaultAndUnknownMandatoryFiltersNackWithoutDiscardingLastGoodRpcPolicy'
```

For the next CI failure I would put the last pre-cleanup snapshot in the assertion itself. I want the pending resource, endpoint and instance counts, metadata failures and the ports of the invokers seen by the original poll. I would avoid calling `isAvailable()` again just to format a message. [That call can initiate a connection](https://github.com/apache/dubbo/blob/28953c476b905f175ccd25b633a00b0a0091207c/dubbo-remoting/dubbo-remoting-netty4/src/main/java/org/apache/dubbo/remoting/transport/netty4/AbstractNettyConnectionClient.java#L370-L388).

I can now reproduce the original stack with slow startup and explain how a healthy port can appear in the last error. I still cannot identify the owner of the port in that GitHub excerpt. The most useful line in the next failure will be the one we capture **before we start dismantling the fixture**.

## Follow-up after review

I submitted the startup-only budget and the pre-cleanup diagnostic in [Dubbo PR #16735](https://github.com/apache/dubbo/pull/16735). After EarthChen’s review I also preserved the original assertion when cleanup throws. [The contribution report](https://teavamc.github.io/contributions/dubbo-pr-16735/) covers the negative control. I wrote about the independent reruns in [Five Dubbo approvals in seventeen seconds, and two releases I nearly skipped](https://teavamc.github.io/notes/dubbo-earthchen-diary/).
