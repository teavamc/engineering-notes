# Engineering Notes

[Research Notes](https://github.com/teavamc/engineering-notes/wiki/Research-Notes) · [Personal site](https://teavamc.github.io/notes/)

## Open Source Contributions

How the bug showed up, what changed, and how I checked the fix.

[Read the GitHub Wiki](https://github.com/teavamc/engineering-notes/wiki)

## [AgentTeams](https://github.com/teavamc/engineering-notes/wiki/agent-teams)

A system for coordinating agent assignments, progress reports and task recovery.

[Upstream repository](https://github.com/agentscope-ai/AgentTeams)

Research note · [Keeping task decisions, reports and Matrix delivery consistent in AgentTeams](docs/agentteams-task-reliability.md)

- 2026-12-18 · [#1955 — A Leader retried past a successful cancellation](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1955)
- 2026-12-18 · [#1952 — A fifth Controller read started after the history deadline](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1952)
- 2026-12-18 · [#1951 — Fifty pending receipts delayed live work by five seconds](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1951)
- 2026-12-18 · [#1950 — Sixty Chinese messages stalled the Matrix device cursor](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1950)
- 2026-12-18 · [#1949 — The losing writer replaced the winning task report](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1949)
- 2026-12-18 · [#1948 — The plan assigned work that the worker could not acknowledge](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1948)
- 2026-12-18 · [#1947 — A quarantined sync window hid an earlier Matrix message](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1947)
- 2026-12-18 · [#1946 — A Matrix timeout paid for the last state read twice](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1946)
- 2026-12-18 · [#1945 — A delivered report left the project in progress](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1945)
- 2026-12-18 · [#1944 — An old child result survived a return to revision](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1944)
- 2026-12-18 · [#1943 — A project room opened with no runnable task](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1943)
- 2026-12-18 · [#1942 — A project retry replaced the report behind an existing receipt](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1942)
- 2026-12-18 · [#1941 — Half the Matrix rooms never got a full turn](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1941)
- 2026-12-18 · [#1940 — A second Matrix room outlasted the history round](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1940)
- 2026-12-18 · [#1939 — Deleted tasks occupied every recovery cache slot](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1939)
- 2026-12-18 · [#1938 — Two successful progress reports left one note in history](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1938)
- 2026-12-18 · [#1937 — A reassignment retry notified Bob but left Alice in the plan](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1937)
- 2026-12-18 · [#1936 — A cancelled assignment still emitted task completion](https://github.com/teavamc/engineering-notes/wiki/agent-teams-PR-1936)

## [AgentScope](https://github.com/teavamc/engineering-notes/wiki/agentscope)

A framework for building agents with tools, sessions and external execution.

[Upstream repository](https://github.com/agentscope-ai/agentscope)

- 2026-12-18 · [#4895 — A 20-session page waited for every indexed Redis record](https://github.com/teavamc/engineering-notes/wiki/agentscope-PR-4895)
- 2026-12-18 · [#4894 — Four ranges decoded the same file four times](https://github.com/teavamc/engineering-notes/wiki/agentscope-PR-4894)
- 2026-12-18 · [#4893 — A late tool result was attached to a different reply](https://github.com/teavamc/engineering-notes/wiki/agentscope-PR-4893)

## [DeerFlow](https://github.com/teavamc/engineering-notes/wiki/deer-flow)

A multi-agent harness with goal tracking, background workers and persistent batches.

[Upstream repository](https://github.com/bytedance/deer-flow)

- 2026-12-20 · [#9543 — A ten-row JSONL export page kept rescanning earlier results](https://github.com/teavamc/engineering-notes/wiki/deer-flow-PR-9543)
- 2026-12-19 · [#9485 — A hundred older runs added a hundred duration queries · Merged](https://github.com/teavamc/engineering-notes/wiki/deer-flow-PR-9485)
- 2026-12-18 · [#9471 — A twenty-batch page needed twenty-one queries · Merged](https://github.com/teavamc/engineering-notes/wiki/deer-flow-PR-9471)
- 2026-12-18 · [#9470 — One PostgreSQL claim locked work meant for another worker](https://github.com/teavamc/engineering-notes/wiki/deer-flow-PR-9470)
- 2026-12-15 · [#9353 — Why a paused batch could wait forever after a partial result](https://github.com/teavamc/engineering-notes/wiki/deer-flow-PR-9353)
- 2026-12-15 · [#9348 — Why a completed batch ran the status tool twice](https://github.com/teavamc/engineering-notes/wiki/deer-flow-PR-9348)
- 2026-12-15 · [#9346 — A worker poll decided which subagents a manual retry restarted · Merged](https://github.com/teavamc/engineering-notes/wiki/deer-flow-PR-9342)
- 2026-12-15 · [#9345 — An old assistant reply kept a goal loop running · Merged](https://github.com/teavamc/engineering-notes/wiki/deer-flow-PR-9341)

## [Apache Dubbo](https://github.com/teavamc/engineering-notes/wiki/dubbo)

An RPC framework for building and running Java microservices.

[Upstream repository](https://github.com/apache/dubbo)

Research note · [My first Apache Dubbo merge fixed a reply that never arrived](docs/dubbo-first-merge.md)

- 2026-12-17 · [#16757 — A forking read spun before the RPC timeout could start](https://github.com/teavamc/engineering-notes/wiki/dubbo-PR-16757)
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

- 2026-12-17 · [#13040 — Closing settings cancelled a complete conversation starter](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13040)
- 2026-12-17 · [#13039 — Escape kept the issue title but lost the latest description](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13039)
- 2026-12-17 · [#13038 — Project creation cleared edits typed after submission](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13038)
- 2026-12-17 · [#13037 — A save response closed the editor over newer instructions](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13037)
- 2026-12-17 · [#13036 — Undoing an instruction edit saved the discarded text · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13036)
- 2026-12-17 · [#13034 — Sending one reply erased the next draft · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13034)
- 2026-12-17 · [#13033 — A quick paste saved blank squad instructions](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13033)
- 2026-12-17 · [#13032 — Saving a pasted runbook stored an empty value · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13032)
- 2026-12-17 · [#13031 — An error message extended the cleanup retry to fifteen minutes](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13031)
- 2026-12-17 · [#13030 — The Gantt marker stayed on yesterday after midnight · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13030)
- 2026-12-17 · [#13029 — A split UTF-8 character left a failed execution running](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13029)
- 2026-12-17 · [#13021 — Restoring a project silently reactivated an autopilot](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13021)
- 2026-12-17 · [#13020 — A postponed trigger still created an issue at the old time](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13020)
- 2026-12-17 · [#13019 — Editing a daily trigger created a run in the past](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13019)
- 2026-12-17 · [#13014 — Crossing out an agent still queued work for it](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13014)
- 2026-12-17 · [#13013 — A default-only temperature broke quick action suggestions](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13013)
- 2026-12-17 · [#13012 — A reasoning block displaced the chat title · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13012)
- 2026-12-17 · [#13008 — A successful rename rolled back a schedule change · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13008)
- 2026-12-17 · [#13000 — One MCP comment lookup touched 11,368 buffers · Closed without merge](https://github.com/teavamc/engineering-notes/wiki/multica-PR-13000)
- 2026-12-17 · [#12998 — Loading 50 older MCP calls rebuilt the client dropdown · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12998)
- 2026-12-17 · [#12997 — A null webhook field cost 49 MiB per run-list request](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12997)
- 2026-12-17 · [#12994 — Fifty latest statuses took 250,000 run reads · Merged](https://github.com/teavamc/engineering-notes/wiki/multica-PR-12994)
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

- 2026-12-18 · [#3928 — A snapshot stayed in Creating after the operation finished](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3928)
- 2026-12-18 · [#3927 — Where an exact Pod annotation disappears in BatchSandbox](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3927)
- 2026-12-18 · [#3926 — Resume finished while the console still disabled Shell](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3926)
- 2026-12-18 · [#3903 — An invalid readiness timeout still sent the resume request](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3903)
- 2026-12-18 · [#3886 — A full update queue gave callers no retry delay](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3886)
- 2026-12-18 · [#3885 — An invalid readiness timeout still sent a resume request](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3885)
- 2026-12-18 · [#3884 — An empty chunked acknowledgement stopped JavaScript resume](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3884)
- 2026-12-18 · [#3883 — A sub-millisecond endpoint lookup waited behind unrelated work](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3883)
- 2026-12-18 · [#3882 — Interrupting a Kotlin drain removed two IDs without a DELETE](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3882)
- 2026-12-18 · [#3881 — Graceful shutdown dropped a reaped sandbox before deletion](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3881)
- 2026-12-18 · [#3880 — A Kotlin retry outlived its wake deadline](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3880)
- 2026-12-18 · [#3879 — A valid Resuming filter failed to compile in Kotlin and Java](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3879)
- 2026-12-15 · [#3758 — Graceful shutdown could leave a sandbox running after shrink](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3758)
- 2026-12-15 · [#3753 — A cancelled cleanup left an empty pool and a live record](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3753)
- 2026-12-15 · [#3752 — A sandbox state the CLI could display but could not filter](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3752)
- 2026-12-15 · [#3751 — A metrics warning broke JSON lines and quietly changed a YAML sample](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3751)
- 2026-12-15 · [#3730 — Why the snapshot repository only imported in a warm interpreter · Merged](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3730)
- 2026-12-15 · [#3729 — A third request after the wake deadline · Merged](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3729)
- 2026-12-15 · [#3728 — A committed snapshot that stayed in Creating · Merged](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3728)
- 2026-12-15 · [#3726 — When a database lock turns a ready snapshot into a failed one · Merged](https://github.com/teavamc/engineering-notes/wiki/opensandbox-PR-3726)

## [Paperclip](https://github.com/teavamc/engineering-notes/wiki/paperclip)

An orchestration platform for agent tasks, dependencies and scheduled work.

[Upstream repository](https://github.com/paperclipai/paperclip)

- 2026-12-17 · [#25839 — Skipping an offered run repeatedly rescanned the queue](https://github.com/teavamc/engineering-notes/wiki/paperclip-PR-25839)
- 2026-12-17 · [#25838 — Checking 100 blockers repeated the same graph traversal](https://github.com/teavamc/engineering-notes/wiki/paperclip-PR-25838)
- 2026-12-17 · [#25837 — An annual cron search formatted half a million minutes](https://github.com/teavamc/engineering-notes/wiki/paperclip-PR-25837)
- 2026-12-17 · [#25823 — An activity chart skipped a UTC day across a clock change](https://github.com/teavamc/engineering-notes/wiki/paperclip-PR-25823)
- 2026-12-17 · [#25822 — A ready successor sent the workflow sorter back through its queue](https://github.com/teavamc/engineering-notes/wiki/paperclip-PR-25822)

## [Spring AI](https://github.com/teavamc/engineering-notes/wiki/spring-ai)

A Java framework for building applications with AI models and tools.

[Upstream repository](https://github.com/spring-projects/spring-ai)

- 2026-12-17 · [#7655 — Keeping provider fields distinct during the OpenAI Java SDK 5 migration](https://github.com/teavamc/engineering-notes/wiki/spring-ai-PR-7655)
- 2026-12-17 · [#7654 — Closing a Google Gen AI stream waited for its blocked reader](https://github.com/teavamc/engineering-notes/wiki/spring-ai-PR-7654)
- 2026-12-17 · [#7653 — One extra character exceeded the Anthropic SDK JSON limit](https://github.com/teavamc/engineering-notes/wiki/spring-ai-PR-7653)
- 2026-12-15 · [#7628 — Two subscribers saw the right chunks and the wrong final answers](https://github.com/teavamc/engineering-notes/wiki/spring-ai-PR-7628)
- 2026-12-15 · [#7627 — A denied booking used up the weather lookup budget](https://github.com/teavamc/engineering-notes/wiki/spring-ai-PR-7627)
- 2026-12-15 · [#7626 — A paused tool call lost its payload on the way to memory](https://github.com/teavamc/engineering-notes/wiki/spring-ai-PR-7626)
- 2026-12-15 · [#7625 — Why the model never saw a tool call limit error](https://github.com/teavamc/engineering-notes/wiki/spring-ai-PR-7625)
- 2026-12-15 · [#7624 — How adding a request tag erased a tool error flag and its image](https://github.com/teavamc/engineering-notes/wiki/spring-ai-PR-7624)

## Publishing

I keep one [Markdown report](reports/) per pull request. See [the publishing guide](PUBLISHING.md) for the template and Wiki publishing steps.
