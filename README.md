# Engineering Notes

[Research Notes](https://github.com/teavamc/engineering-notes/wiki/Research-Notes) · [Personal site](https://teavamc.github.io/notes/)

## Open Source Contributions

How the bug showed up, what changed, and how I checked the fix.

[Read the GitHub Wiki](https://github.com/teavamc/engineering-notes/wiki)

## [DeerFlow](https://github.com/teavamc/engineering-notes/wiki/deer-flow)

A multi-agent harness with goal tracking, background workers and persistent batches.

[Upstream repository](https://github.com/bytedance/deer-flow)

- 2026-12-15 · [#9353 — Why a paused batch could wait forever after a partial result](https://github.com/teavamc/engineering-notes/wiki/deer-flow-PR-9353)
- 2026-12-15 · [#9348 — Why a completed batch ran the status tool twice](https://github.com/teavamc/engineering-notes/wiki/deer-flow-PR-9348)
- 2026-12-15 · [#9346 — A worker poll decided which subagents a manual retry restarted · Merged](https://github.com/teavamc/engineering-notes/wiki/deer-flow-PR-9342)
- 2026-12-15 · [#9345 — An old assistant reply kept a goal loop running · Merged](https://github.com/teavamc/engineering-notes/wiki/deer-flow-PR-9341)

## [Apache Dubbo](https://github.com/teavamc/engineering-notes/wiki/dubbo)

An RPC framework for building and running Java microservices.

[Upstream repository](https://github.com/apache/dubbo)

- 2026-12-17 · [#16752 — Two order IDs reached Dubbo but disappeared from the MCP reply](https://github.com/teavamc/engineering-notes/wiki/dubbo-PR-16752)
- 2026-12-17 · [#16750 — Twenty completed tool calls lost their HTTP/2 replies](https://github.com/teavamc/engineering-notes/wiki/dubbo-PR-16750)
- 2026-12-17 · [#16748 — A 43-byte acknowledgement blocked Java MCP initialization](https://github.com/teavamc/engineering-notes/wiki/dubbo-PR-16748)
- 2026-12-17 · [#16747 — Adding a second Dubbo tool hid an inherited lookup](https://github.com/teavamc/engineering-notes/wiki/dubbo-PR-16747)
- 2026-12-16 · [#16735 — Why the xDS retry fixture timed out before its first update](https://github.com/teavamc/engineering-notes/wiki/dubbo-PR-16735)
- 2026-12-16 · [#16733 — Three metadata writes and a wait that stopped after one](https://github.com/teavamc/engineering-notes/wiki/dubbo-PR-16733)
- 2026-12-16 · [#16731 — Why an empty xDS directory was too early to read the error](https://github.com/teavamc/engineering-notes/wiki/dubbo-PR-16731)
- 2026-12-16 · [#16730 — Where a Dubbo MCP array lost its element type](https://github.com/teavamc/engineering-notes/wiki/dubbo-PR-16730)
- 2026-12-16 · [#16729 — A tool name outlived its Dubbo service](https://github.com/teavamc/engineering-notes/wiki/dubbo-PR-16729)
- 2026-12-15 · [#16721 — When a successful Triple request lost its trace](https://github.com/teavamc/engineering-notes/wiki/dubbo-PR-16721)
- 2026-12-15 · [#16716 — When one failed registry export breaks another registry's listener](https://github.com/teavamc/engineering-notes/wiki/dubbo-PR-16716)

## [Hermes Agent](https://github.com/teavamc/engineering-notes/wiki/hermes-agent)

An agent runtime with persistent sessions, scheduled work and reusable skills.

[Upstream repository](https://github.com/NousResearch/hermes-agent)

- 2026-12-16 · [#170916 — A rolled-back skill edit still counted as activity](https://github.com/teavamc/engineering-notes/wiki/hermes-agent-PR-170916)
- 2026-12-16 · [#170877 — When user text became a skill removal notice](https://github.com/teavamc/engineering-notes/wiki/hermes-agent-PR-170877)
- 2026-12-16 · [#170864 — An identical save reset the Curator activity clock](https://github.com/teavamc/engineering-notes/wiki/hermes-agent-PR-170864)
- 2026-12-16 · [#170848 — A skill description changed without reaching the next turn](https://github.com/teavamc/engineering-notes/wiki/hermes-agent-PR-170848)
- 2026-12-16 · [#170836 — How a due loop consumed a parked goal’s wakeup](https://github.com/teavamc/engineering-notes/wiki/hermes-agent-PR-170836)

## [Hermes Agent Self-Evolution](https://github.com/teavamc/engineering-notes/wiki/hermes-agent-self-evolution)

An evaluation and optimization toolkit for improving Hermes skills across runs.

[Upstream repository](https://github.com/NousResearch/hermes-agent-self-evolution)

- 2026-12-16 · [#354 — A winning skill left the next probe without an anchor](https://github.com/teavamc/engineering-notes/wiki/hermes-agent-self-evolution-PR-354)

## [Multica](https://github.com/teavamc/engineering-notes/wiki/multica)

A platform for coordinating work across issues, conversations and agent runs.

[Upstream repository](https://github.com/multica-ai/multica)

- 2026-12-17 · [#13000 — One MCP comment lookup touched 11,368 buffers](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13000)
- 2026-12-17 · [#12998 — Loading 50 older MCP calls rebuilt the client dropdown](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12998)
- 2026-12-17 · [#12997 — A null webhook field cost 49 MiB per run-list request](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12997)
- 2026-12-17 · [#12994 — Fifty latest statuses took 250,000 run reads](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12994)
- 2026-12-17 · [#12988 — An idle scheduler made 5,003 SQL calls in one tick · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12988)
- 2026-12-17 · [#12987 — A five-minute lease expired before the worker claimed the job](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12987)
- 2026-12-17 · [#12977 — Manual unread markers scanned 50,000 comments for empty links · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12977)
- 2026-12-17 · [#12976 — Reading 10,000 messages discarded 995,000 rows · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12976)
- 2026-12-17 · [#12975 — A 55,602-byte timeline allocated 15.47 MB in Go · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12975)
- 2026-12-17 · [#12968 — A batch preview walked the same parent path 100 times](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12968)
- 2026-12-17 · [#12967 — Preparing 100 replies for an agent took 300 queries · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12967)
- 2026-12-17 · [#12964 — A 51-thread page kept fetching 2,000 summaries · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12964)
- 2026-12-17 · [#12962 — One private project triggered 500 search sync lookups · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12962)
- 2026-12-17 · [#12961 — Older replies slowed down the newest page of a thread · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12961)

## [OpenSandbox](https://github.com/teavamc/engineering-notes/wiki/opensandbox)

A runtime for running AI agent code in isolated environments.

[Upstream repository](https://github.com/opensandbox-group/OpenSandbox)

- 2026-12-15 · [#3758 — Graceful shutdown could leave a sandbox running after shrink](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3758)
- 2026-12-15 · [#3753 — A cancelled cleanup left an empty pool and a live record](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3753)
- 2026-12-15 · [#3752 — A sandbox state the CLI could display but could not filter](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3752)
- 2026-12-15 · [#3751 — A metrics warning broke JSON lines and quietly changed a YAML sample](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3751)
- 2026-12-15 · [#3730 — Why the snapshot repository only imported in a warm interpreter · Merged](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3730)
- 2026-12-15 · [#3729 — A third request after the wake deadline · Merged](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3729)
- 2026-12-15 · [#3728 — A committed snapshot that stayed in Creating · Merged](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3728)
- 2026-12-15 · [#3726 — When a database lock turns a ready snapshot into a failed one · Merged](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3726)

## [Spring AI](https://github.com/teavamc/engineering-notes/wiki/spring-ai)

A Java framework for building applications with AI models and tools.

[Upstream repository](https://github.com/spring-projects/spring-ai)

- 2026-12-15 · [#7628 — Two subscribers saw the right chunks and the wrong final answers](https://github.com/teavamc/engineering-notes/wiki/spring-ai-PR-7628)
- 2026-12-15 · [#7627 — A denied booking used up the weather lookup budget](https://github.com/teavamc/engineering-notes/wiki/spring-ai-PR-7627)
- 2026-12-15 · [#7626 — A paused tool call lost its payload on the way to memory](https://github.com/teavamc/engineering-notes/wiki/spring-ai-PR-7626)
- 2026-12-15 · [#7625 — Why the model never saw a tool call limit error](https://github.com/teavamc/engineering-notes/wiki/spring-ai-PR-7625)
- 2026-12-15 · [#7624 — How adding a request tag erased a tool error flag and its image](https://github.com/teavamc/engineering-notes/wiki/spring-ai-PR-7624)

## Publishing

I keep one [Markdown report](reports/) per pull request. See [the publishing guide](PUBLISHING.md) for the template and Wiki publishing steps.
