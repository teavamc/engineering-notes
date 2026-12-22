# My first Apache Dubbo merge fixed a reply that never arrived

Engineering diary · 22 December 2026 · Beijing time (UTC+8) · [Apache Dubbo #16750](https://github.com/apache/dubbo/pull/16750)

I think I’ll remember this particular test order ID for a long time. `h2-731`.

I looked it up exactly once. My Dubbo provider returned `found-h2-731`. For the very same request, curl printed this.

```text
curl: (92) Invalid HTTP header field was received:
frame type: 1, stream: 1,
name: [Content-Type], value: [text/event-stream]
```

Suppose I were writing the retry logic for an agent and those three lines were all I could see. Would I send the request again?

For this read-only lookup I could. What if the tool had just created the order?

![The provider completed one lookup. curl rejected the HTTP/2 response headers before reading the result.](figures/dubbo-first-merge-lookup-en-660x347.svg)

*Figure 1. Follow the arrows. The lookup finished. The HTTP/2 client rejected the response headers before it could read the result.*

At 08:52:03 this morning, the fix landed on Apache Dubbo’s `3.3` branch. I opened [commit 4b6531d](https://github.com/apache/dubbo/commit/4b6531d8ad355ed79d48fed8423953e39ff8b8c1) and checked the author field. **teavamc**.

I had a reason for checking. I’d received another email saying *Merged* the night before.

## 17 December · Getting the call as far as the provider

I came to Dubbo MCP through my own work on LocalMCP. I could already use a function call to invoke a local method. What if the bean in the Spring container happened to be a Dubbo consumer proxy? How much of the RPC code we’d written over the years could we put to work for an agent with very little change?

While looking into [empty 202 acknowledgements during initialization](https://github.com/apache/dubbo/pull/16748), we ran into another problem. Over HTTP/2, even `initialize` failed.

I wanted to know what happened after the tool ran. With that setup I couldn’t get the tool to run at all.

We split the session across two protocols on the same local Triple server. We initialized over HTTP/1.1, kept the session ID, then used curl with `--http2-prior-knowledge` to send `tools/call` over cleartext HTTP/2. One POST per order ID, a fresh ID every time, retries off. At the provider we counted completed lookups. At the client we counted results we could read.

That’s where `h2-731` came from. Now we could match both records to one request.

## The second zero surprised me

The provider finished twenty lookups. The client got zero results. The error named `Content-Type`, so we lowercased every response header name and ran the experiment again.

**Still zero.**

![Each row has ten calls per JDK. Dots mark completions or received results. Crosses mark missing replies. The client received zero, zero and twenty.](figures/dubbo-first-merge-delivery-en-660x390.svg)

*Figure 2. Each position represents one call. We ran ten on JDK 17 and ten on JDK 21 per configuration. The provider completed all sixty lookups.*

This time the client rejected `connection: keep-alive`. Clearing the first error let us see the second. Spelling `Connection` with a lowercase c did nothing to change what the field meant.

[RFC 9113 §8.2.1](https://www.rfc-editor.org/rfc/rfc9113.html#section-8.2.1) requires lowercase HTTP/2 field names. [§8.2.2](https://www.rfc-editor.org/rfc/rfc9113.html#section-8.2.2) also forbids connection-specific fields such as `Connection`. We had to rename some fields and remove one altogether.

We used `HttpHeaderNames` for the initialization and SSE responses, lowercased the CORS field name and left HTTP/1.1 connection handling to the codec. **All twenty results arrived.** HTTP/1.1 still reused connections. A Node.js HTTP/2 client completed `initialize`, `tools/list` and `tools/call` too.

We observed a lost reply after a completed read. Retries were off. We never created two orders. Duplicate writes were the risk I wanted to flag. Even with this protocol fix, an agent that can write data still needs a way to check the outcome or retry idempotently.

At 14:23 I opened [PR #16750](https://github.com/apache/dubbo/pull/16750). Five minutes later I filed [issue #16751](https://github.com/apache/dubbo/issues/16751) with the reproduction and that second zero. I wanted the next person who saw `curl (92)` to have a way to find out how much work the provider had already done.

## 21 December · The other merge notification

I’d been telling Codex how long this was taking.

> Dubbo 战线真长。 *This Dubbo work has been quite a long haul.*

At 21:42 a merge notification came in. I opened it. It was [Raman-Katiyar’s #16714](https://github.com/apache/dubbo/pull/16714).

I knew that one well. We’d supplied a two-registry reproduction. A registered, B failed, the outer rollback unregistered A, yet the local exporter stayed alive. Later we isolated two interleavings on JDK 8 and ran each three times per revision. [Raman acted on our findings](https://github.com/apache/dubbo/pull/16714#issuecomment-7707028139) and we [retested his changes](https://github.com/apache/dubbo/pull/16714#issuecomment-7743765026). A separate race stayed with [#16716](https://github.com/apache/dubbo/pull/16716).

I was glad we’d helped. I also wanted to know when one of my own PRs would make it in.

That night Codex and I went through the GitHub history. Between 20:39 and 21:47 kimmking merged five of Raman’s PRs, [#16742](https://github.com/apache/dubbo/pull/16742), [#16804](https://github.com/apache/dubbo/pull/16804), [#16711](https://github.com/apache/dubbo/pull/16711), [#16714](https://github.com/apache/dubbo/pull/16714) and [#16808](https://github.com/apache/dubbo/pull/16808). All five linked an issue, passed all 32 checks and had been reviewed by kimmking himself.

I laid out my twelve open PRs. Eight had received an approval. Six had green CI. When I matched each review’s commit ID to the current head, only three had both green CI and an approval on that exact revision.

![Eight had approvals, six had green CI, four had approvals on the current head. Only 16729, 16747 and 16750 met the last two conditions.](figures/dubbo-first-merge-reviews-en-660x465.svg)

*Figure 3. Late on 21 December. Open circles indicate an unmet condition. An earlier approval still matters. I wanted to know which revision the reviewer had actually seen.*

I kept coming back to [#16808](https://github.com/apache/dubbo/pull/16808#pullrequestreview-6438072524). Every group could fail and the caller could still get a perfectly ordinary-looking `null`. In #16750 the provider finished the work and the caller saw a failure. I had the same question about both. **What evidence does the caller have for its next decision?**

[lihanyu had already reviewed the patch](https://github.com/apache/dubbo/pull/16750#pullrequestreview-6423368394) on 19 December. All 32 checks had passed. I wanted someone who had just worked through a similar question to see those twenty calls.

## 22 December, 07:30:54 · Asking for a review

I asked Codex to help me put the request into English. I [posted the comment](https://github.com/apache/dubbo/pull/16750#issuecomment-7930328083) myself.

> Hi @kimmking, would you mind taking a look at this fix for Dubbo MCP when you have a moment?

I led with the part that worried me. The server had done the work. The client had only a protocol error to go on. A retry could repeat a write.

I included all three counts. `0/20`, `0/20`, `20/20`. I mentioned that retries were off, HTTP/1.1 still worked, and the patch was confined to response headers. Then I asked EarthChen to look at [#16735](https://github.com/apache/dubbo/pull/16735#issuecomment-7930340540) and [#16731](https://github.com/apache/dubbo/pull/16731#issuecomment-7930347854).

## 08:51:53 · The sentence I wanted to keep

> **Real production bug, minimal RFC-compliant fix, strong verification.**

All three parts of that sentence mattered to me. He’d checked the impact, the scope of the change and the evidence for it.

That was how [kimmking opened his review](https://github.com/apache/dubbo/pull/16750#issuecomment-7932217077). He’d run the three tests on the base. All three failed. On the patch, all three passed. He even included the assertion output.

```text
expected: <content-type> but was: <Content-Type>
```

A little further down was my favorite part.

> **Tests: good design.**

![Both spellings return text/event-stream. Enumerating header names catches the uppercase C and T in the original.](figures/dubbo-first-merge-header-case-en-660x334.svg)

*Figure 4. A Netty lookup can retrieve the same value under either spelling. Iterating over the stored names makes the defect visible to the test.*

I loved that he’d noticed the easiest mistake to make in those tests. If I’d only asserted that `response.header("content-type")` returned `text/event-stream`, the old code would have passed. Netty ignores case on lookup. A real HTTP/2 client can reject the entire header block.

So [`assertHttp2Headers`](https://github.com/apache/dubbo/blob/4b6531d8ad355ed79d48fed8423953e39ff8b8c1/dubbo-plugin/dubbo-mcp/src/test/java/org/apache/dubbo/mcp/transport/DubboMcpHttp2ResponseTest.java) walks the actual field names, checks each is already lowercase and rules out `connection`. In the tool test we checked both `calls.get() == 1` and the observer’s receipt of `call-1`. The separate curl and Node.js runs checked delivery over a real connection.

The three regressions cover initialization, listing tools and calling a tool. Our MCP suite went from 89/92 to 92/92 on each JDK. And now someone else had gone back to the base and run the comparison himself. I wrote about how much I valued that in [my diary about EarthChen](https://teavamc.github.io/notes/dubbo-earthchen-diary/). It happened again this morning.

## 08:52:03 · Ten seconds later

![The request went out at 07:30:54. Review at 08:51:53, merge at 08:52:03, issue closed two seconds later.](figures/dubbo-first-merge-timeline-en-660x370.svg)

*Figure 5. One hour, 21 minutes and nine seconds from the invitation to the merge. Ten seconds from the posted review to the merge. Events are in order, with spacing independent of elapsed time.*

The last line of the review was `LGTM.` Ten seconds later kimmking merged [#16750](https://github.com/apache/dubbo/pull/16750) into `3.3`. Two seconds after that, [#16751](https://github.com/apache/dubbo/issues/16751) closed.

Those ten seconds are the gap between two timestamps on GitHub. I don’t know when he opened the code or checked out the base to run the tests. I don’t know if it would have merged today without my comment either.

Last night I could find my name in the discussion. This morning I could find it in the commit history of `3.3` too.

What I actually typed back was short.

> yeah 开心

Yeah, I’m happy. Still am.

Next time I give an agent a tool that can change business data, I’ll remember that lookup for `h2-731`. Once I’ve counted how many times the provider ran, I’ll go over to the caller and check what it actually received.

**teavamc · My first Apache Dubbo merge · [`4b6531d`](https://github.com/apache/dubbo/commit/4b6531d8ad355ed79d48fed8423953e39ff8b8c1)**

---

*Experiment record* · [3.3.8-SNAPSHOT `c65865be`](https://github.com/apache/dubbo/commit/c65865be) · MCP Java SDK 0.11.2 · Debian 13 · JDK 17 / 21 · curl 8.14.1 · Node.js 24.22.3. This entry records the branch merge. A release is a separate milestone. [Reproduction](https://github.com/apache/dubbo/issues/16751) · [Diff](https://github.com/apache/dubbo/pull/16750/files) · [Review](https://github.com/apache/dubbo/pull/16750#issuecomment-7932217077)
