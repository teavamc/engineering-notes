# Who wakes the next worker? Choosing between AgentTeams and AgentScope

I sent a message to an idle worker in AgentScope and raised an exception after the Redis write, just before the wake-up. The tool reported an error. I sent the same words again and found two inbox entries and one wake-up.

I interrupted a handoff in AgentTeams too. A submitted an implementation for C to verify. I blocked the update that would record A’s submission in the parent plan. A finished and C waited. After restoring writes, I ran one controller scan. C got an assignment without another attempt by A.

**How does a system know which work it can skip on retry?** I asked that question of both architectures. AgentTeams can recover a submission from its task graph. AgentScope lets me express collaboration through tool calls, session messages or a workflow I already run. Each choice determines what evidence survives and what I have to record myself.

I pinned [AgentTeams 192d1b82](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/README.md) and [Python AgentScope d1ad690f](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README.md), which identifies itself as [2.0.14dev](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/_version.py). I also checked [the AgentTeams v1.3.0 bootstrap](https://github.com/agentscope-ai/AgentTeams/blob/v1.3.0/agentteams-controller/internal/app/app.go) and [the AgentScope v2.0.13 A2A type](https://github.com/agentscope-ai/agentscope/blob/v2.0.13/src/agentscope/agent/_a2a_agent.py). Those two boundaries appear in the release tags too. The experiments use the pinned commits and cover the open source implementations and their pinned harness adapters.

## Where the two architectures put control

An [architecture essay](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/blog/zh-cn/agentteams-k8s-native-multi-agent-collaboration.zh-CN.md#L11-L30) in the AgentTeams repository, still using the HiClaw name, separates two questions. Who keeps a worker alive? Who decides whose work it can take? I would add a third. Who can declare this particular job complete?

![The Controller manages Workers and keeps task state separate from Matrix history. The agent service manages sessions, messages and workspaces.](figures/agentteams-agentscope-control-960x694.svg)

Figure 1. Arrows show selected calls and writes. Return paths are omitted. The dark boxes show a separately running Worker above and an Agent inside the application below. The lower view shows the full service. A Python caller can run an Agent without it.

### Three identities behind one AgentTeams member

I started with what outlives a turn. The [Go Controller](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/architecture.md#L7-L15) manages Human, Manager, Team and Worker resources. A human can ask through Matrix, a manager can hand off to a leader, and the leader plans work for workers. Leader is a responsibility in this workflow. A model change alone does not replace the Worker resource or its task record.

Next I looked at the process. A Worker is a managed member. Its `spec.runtime` selects the harness that runs it. Here a harness owns the model loop, tool registration and native session lifecycle. OpenClaw, Hermes and Codex implement those differently. The [native adapter](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-integration-guide.md#L32-L58) connects those tools, room events and identities to the common task protocol.

Finally I checked who can submit this result. The same Worker can restart in a new process. The [submission path](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_submit.go#L183-L211) derives the submission identity from team, task, execution generation, process, instance and content digest. The [retry branch](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_submit.go#L77-L118) compares the stored submission to the current execution identity. Deduplication by Worker name alone would conflate different executions.

That gives me [three records to inspect](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/state-and-storage-layers.md#L9-L50). Matrix holds the room timeline. Object storage holds task metadata, artifacts and delivery records. The Controller resource layer holds desired configuration and status. Seeing a reply in the room establishes that a reply appeared. To decide whether C should start, I have to read the graph.

### AgentScope starts with a reply

I can construct an [Agent](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/agent/_agent.py#L137-L253) with a model, toolkit, ReAct configuration and middleware. A `reply_stream` call exposes reasoning, actions and replies as events. Confirmation before a tool call, context compaction and model-call policy can live inside that loop. In AgentTeams I would first check the hooks provided by each harness. The Controller does not execute every reasoning turn.

To turn that into a product, [create_app](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_app.py#L119-L140) takes three separate dependencies. Storage holds agent and session records. MessageBus transports cross-session messages. WorkspaceManager places tool execution. The choices include [Redis or SQL storage](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/storage/__init__.py) and [an in-memory or Redis message bus](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/message_bus/__init__.py). Persisting sessions in SQL still leaves cross-process wakeups to solve when adding application replicas.

Kubernetes, storage and messaging show up on both sides. AgentTeams manages a member as a running resource. AgentScope lets me configure session state, message routing and a workspace separately. A file handoff makes the distinction visible.

## Four ways to finish a handoff

![Recovery projects the saved result into the plan. Retrying a whole send and retrying a wake leave different inbox counts.](figures/agentteams-agentscope-handoff-960x658.svg)

Figure 2. Read the top half in time order. The bottom two rows are independent retries from the same failure. Three runs gave the same observations. The top records task state and the bottom counts queue entries. Neither test started a downstream model.

### 01　A handoff can skip a round trip to the leader

An [earlier analysis of coordination](https://github.com/ZY-LI-F/pi-workbench/blob/343df9486cecebe31306c2cfcc620a6e9ad05879/docs/research/hiclaw-channel-manager-worker-audit-2026-07-18.md#L74-L96) says a successful worker report still needs leader acceptance before downstream work can begin. I followed its citation to the [older task rules](https://github.com/agentscope-ai/AgentTeams/blob/bdc4f640828d8ca3eb8db2cee53eebd875d827f5/manager/agent/team-leader-agent/skills/task-management/references/dag-tasks.md#L34-L70). They do ask the leader to fetch the result, check it against the criteria and look up ready nodes. Applying that rule to [the current recovery test](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff_test.go#L306-L330) predicts the wrong result. The test explicitly requires A to have no review record after handoff.

Ordinary work within one team uses [a main task and execution tasks](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/task-api-coordination.md#L1-L14). The main task owns the request and plan. The `depends_on` edges order the work. C’s assignment in the fixture is to verify A independently. Verification only starts after A delivers. Recording a Leader review now would preempt the very question C was asked to answer.

The [handoff guard](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff.go#L43-L87) checks membership in an active plan. Legacy tasks and explicit human approval gates marked `r1` keep their review path. On an eligible successful submission, [SubmitTask](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_submit.go#L183-L211) freezes the submission, sets the node to `completed`, records `task_handoff`, and projects the result into the main task to dispatch ready nodes.

I added [four snapshots to the upstream fixture](https://github.com/teavamc/engineering-notes/blob/748d259e9925738008bdf17f2d4fdfca2c37e6cf/_preview/agentteams-agentscope-harness/lab/projection_test.go). The fault intercepts the conditional write recording a submission on the parent. In the first snapshot A had a `task_handoff` and no `task_review`. The parent lacked that submission and C was `planned`. I restored writes for the second snapshot. None of those observations changed.

Look at [the response to A](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff.go#L58-L87). An HTTP 200 can carry `mainProjection` and `dispatchStatus` both set to `pending`. A client that reads only the status code could display “verification started” when all it knows is “submission saved.”

Before the third read I ran [notification recovery](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_notifications.go#L222-L244). It used the child’s saved handoff to record the submission ID on the parent. Dispatch also [reads the prerequisites back](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_plan_dispatch.go#L131-L191) to check ownership, completion and membership in the plan. C moved to `assigned`. After a second scan, the fourth read showed the same `notifyTxn` for C.

C already had a notification transaction while it was waiting. A nonempty field alone cannot establish acceptance. For dispatch I would inspect the parent’s submission reference, C’s state and the assignment notice together. Evidence that C read the code has to come from the receiver.

**What if the reviewer finds a wrong title?** I ran [the upstream rework test](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff_test.go#L204-L304) with a third role. Implementation leads to review, then testing. The leader requests a revision against a specific review submission. Finishing the fix leaves the tester waiting. Only a fresh independent review releases the tester, whose dependencies now include both the correction and the new review.

The original implementation stays complete. The original review retains its submission ID and moves into revision. Replaying the rejection succeeds. The dependency history lets me distinguish a test of the corrected implementation with its review from a test of the old implementation accompanied by a new approval.

### 02　AgentScope SOP puts verification inside a step

I initially compared group messaging with a task graph and missed the closest counterpart. A [platform team’s module review](https://github.com/RandyChen1985/nanzi-ai-agent-platform/blob/03d6e2984290d50fe98eb3219f3ed9d038e52e17/docs/md/agentscope_2.0.11_module_review.md#L596-L622) compares a ChatBI dependency graph with AgentScope SOP and separately discusses request processing and member delegation. That sent me back to the Python framework’s [experimental procedure engine](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README_zh.md#L75-L79).

The [engine visits steps in order](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/sop/_engine.py#L109-L184). The first gets the original input. Each subsequent step gets the preceding submission. A tester who needs both a patch and a review needs a patch version or reference in that handover. The engine does not follow two dependency edges to fetch both inputs or automatically transfer files and conversation history.

My favorite [rejection case](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/app_sop_service_test.py#L312-L346) is about a leaky boat. The executor submits a hull. The reviewer reports a leak in panel three. That feedback reaches the next attempt. The repaired hull passes, leaving two verdicts on one step. With [a human reviewer](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/app_sop_service_test.py#L421-L466), the run waits until a person records the verdict.

When verification pauses, [the resume test](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/sop_engine_test.py#L479-L502) calls the executor once and the verifier twice. [A separate test](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/sop_engine_test.py#L524-L564) serializes the run to JSON and restores its ID with newly constructed participants. The [persistence boundary](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/sop/_state.py#L108-L128) matters. The procedure remembers its position. A stateful executor still needs its own saved context.

**The AgentTeams example revises downstream dependencies. The SOP example records another verdict on the same step.** For a fixed sequence of intake, review and filing, I would try SOP first. If two teams fix separate components and testing must await both reviewed versions, I would express that join in a task graph.

### 03　TeamPipeline treats delegation as a tool call

In [TeamPipeline](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_team_pipeline.py#L113-L150) the leader calls `TeamAssign`. A member runs in its own context. Its final reply returns to the leader while its intermediate tool trace stays with the member. For C to check A, the leader must include A’s conclusion or a readable artifact reference in the next assignment. This pipeline has no direct member-to-member handoff.

The [scheduler](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_team_pipeline.py#L303-L432) groups calls by member. Different members can run concurrently in one round, calls to one member run in sequence, and results enter the leader’s context in call order. Dispatch dependent A and C together and C can run first even if their outputs look neatly ordered. **Result order does not enforce a dependency.**

One default changes follow-up behavior. With `reset_members=True`, member contexts clear when the leader’s reply ends. The leader can follow up within a reply. If the next reply depends on A’s earlier judgment, save it explicitly. For repeated execution and verification of one goal I would also consider [GoalPipeline](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_goal_pipeline.py#L65-L93).

### 04　The agent service can send directly

The AgentScope service also has a [direct messaging tool](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_team_say.py#L280-L307). It iterates over recipients, returning a count on success or an error if a delivery raises. The receiver’s [inbox middleware](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/middleware/_inbox_middleware.py#L1-L60) adds hints to context before inference. How far could a message travel when the sender gets an error?

I connected [the service fixture](https://github.com/teavamc/engineering-notes/blob/748d259e9925738008bdf17f2d4fdfca2c37e6cf/_preview/agentteams-agentscope-harness/lab/note_trace.py) to a separate Redis process. Each case had its own database. I used [non-destructive reads](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/message_bus/_redis_message_bus.py#L499-L517) and kept background workers off. One send to an idle session left one inbox entry and one wake. With a consumer registered, it left one inbox entry and zero wakes. Registration alone was enough. No model ran.

I took another idle session and raised at the entry to `enqueue_run_trigger`. Again, one inbox entry and zero wakes. Look at [the producer’s lock](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_bus_ops.py#L1770-L1811). It covers the inbox write and the consumer lookup. With a registered consumer, the producer is done. Otherwise it must enqueue a wake after releasing the lock. That was where I interrupted it.

**Why skip a wake at all?** Consider a consumer about to exit. I put [the exit check](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_bus_ops.py#L1814-L1865) after the send. It returned true, asking the current consumer to loop again. Checking first released the registration on an empty inbox. The subsequent producer then added a wake. These two orderings show who takes responsibility for the next step during a clean exit. They do not simulate a process crash.

One detail surprised me. The check drains and reinserts the payload. I compared the Redis Stream entries before and after. Same payload, different entry IDs. A deduplication scheme keyed by stream ID could give one request two identities even when the sender calls the tool just once.

I retried the failed send two ways in isolated cases. Repeating the send left two inbox entries and one wake. Calling only the wake function left one of each. Failing the second wake of a two-person broadcast left one message per inbox and one wake total. Repeating the broadcast produced two per inbox and three wakes in total. **One tool error cannot tell the caller which recipient to retry.**

The wake-only call is an experimental control. In production, consumer leases, session generations and other recovery workers can change concurrently. Two messages also tell us nothing about the number of actual executions. I would send a progress question directly. For a release, I would record the request per recipient first, send a hint and require the executor to check that record before publishing.

## How far can different harnesses cooperate?

**Yes, with different contracts for changing a model, a member or a runtime.** Two agents using different models can share a Python reasoning loop. Two workers running different harnesses may even disagree on session files, tool events and interruption semantics.

| Boundary | AgentTeams | AgentScope 2.x |
| --- | --- | --- |
| Who participates | Human, Manager, Leader and Worker. Remote members have their own role constraints. | Local Agent, realtime voice RealtimeAgent and remote client A2AAgent have different interfaces. |
| Who runs the loop | The member runs its native harness. An adapter exposes shared task tools. | The local Agent runs ReAct with configurable models, tools and middleware. A remote service owns its loop. |
| How to join | Register a Worker and bind team identity, room routing and task tools. | The pipeline takes local Agents. The service creates members or invites existing agents. |
| External capabilities | Members can use MCP tools or delegate to coding CLIs under policy. | Use Toolkit or MCP for tools. An A2A client can bridge remote agents with explicit task mapping. |

I compared the AgentTeams [runtime validator](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/interface.go#L35-L80) with the [image settings](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/helm/agentteams/values.yaml#L335-L365). Core recognizes ten names including QwenPaw, CoPaw, OpenClaw, Hermes, OpenHuman, DeepSeek Harness, Codex, Claude Code, OpenCode and Qoder. This establishes name validation only. [OpenCode](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/development/opencode-harness.md#L1-L10) is a candidate and [Qoder](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/qoder-harness.md#L1-L11) is experimental. The autonomous-check predicate lists only six runtimes.

Codex and Claude Code are therefore candidates for a mixed team. To work as independent members each needs its own implementation of the [native task tool contract](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-integration-guide.md#L148-L175). The leader assigns nodes. A worker uses `begin`, works in the assigned directory and registers a result with `submit`. [Downstream context](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-integration-guide.md#L285-L300) carries task and submission identities, a short conclusion and verifiable file references. The recipient need not parse another vendor’s chat history.

For a single Claude Code invocation, [coding CLI delegation](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/manager/agent/worker-skills/coding-cli/SKILL.md#L1-L23) has a smaller integration surface. The original member remains responsible. I found no built-in entry for Pi or CFuse as managed Workers with their own identity and recovery. A [remote member](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/plugins/teamharness/prompts/agent/remote-member.md) or new adapter warrants a separate check of claiming, file delivery and cancellation.

### What does a harness adapter actually translate?

I checked two submodules pinned by this AgentTeams commit. Look at [how Hermes accepts work](https://github.com/agentteams-group/agentteams-harness-hermes/blob/ac50686c89c630f11f8f135d7e7c7e22501e3930/src/hermes_matrix/public_tasks.py#L153-L211). It binds the output directory in the receipt to the native terminal’s task ID and restores the previous working directory afterwards. It also disables automatic post-turn review for the task, keeping a background review from reusing a lease after submission.

In [the context test](https://github.com/agentteams-group/agentteams-harness-hermes/blob/ac50686c89c630f11f8f135d7e7c7e22501e3930/tests/test_public_tasks.py#L69-L112), an input contains both a path and a full file preview. The prompt retains the path and drops the preview. The original input still contains both. A reviewer who needs to verify a field must read the artifact. Its permissions and version determine what the reviewer can check.

The [DeepSeek Harness recovery path](https://github.com/agentteams-group/agentteams-harness-deepseek/blob/3db5fc6de3a841062856e123fecef27be3c658ee/scripts/matrix_bridge.py#L815-L847) checks execution state, runtime, instance and process. When a saved result is pending delivery it publishes the result and reads the task again. A submitted or completed task skips the model. Only work that still needs reasoning reaches the generation, checkpoint digest and native cache checks.

In [the recovery cases](https://github.com/agentteams-group/agentteams-harness-deepseek/blob/3db5fc6de3a841062856e123fecef27be3c658ee/tests/test_task_recovery.py#L129-L189) I ran, changing the cached runtime to Codex, changing its digest, expiring it or changing the checkpoint each prevented session reuse. With a saved report awaiting delivery, the send interface received that report and the model runner saw zero calls. [The adapter runs](https://github.com/teavamc/engineering-notes/actions/runs/50817405142/job/156830872867) passed four tests each. They exercise adapter contracts separately. I did not run two live models in a shared Matrix room.

### Can a remote agent join the local team directly?

I hit a concrete type boundary in AgentScope. [A2AAgent](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/agent/_a2a_agent.py#L200-L216) can delegate remotely and retain a `context_id` and unfinished `task_id`. But [TeamMember.agent](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_team_pipeline.py#L39-L49) declares a local `Agent`. I bypassed initialization and passed bare instances of each class to the same validator. The local type passed. The remote type failed with `is_instance_of`. No network requests were needed to establish direct member compatibility.

I would give a local Agent a tool that calls the remote adapter and explicitly handle continuation, cancellation and artifacts. The [waiting-for-input test](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/a2a_agent_test.py#L706-L765) checks A2A continuation. It cannot establish A2A support for an arbitrary CLI or bidirectional interoperability between Codex and Claude Code.

## What actually runs inside the cloud sandbox?

![The open source AgentTeams bootstrap skips the sandbox backend. AgentScope checks reuse by workspace ID before looking up or creating a remote sandbox.](figures/agentteams-agentscope-sandbox-960x660.svg)

Figure 3. The stop bar marks the end of registration. The dashed box is an implementation elsewhere in the repository. The lower arrows follow a workspace request. The two paths allocate different units.

### Placing a whole Worker

AgentTeams registers Docker in embedded mode. In a cluster it defaults to Kubernetes when no backend is specified. [K8sBackend.Create](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/kubernetes.go#L222-L408) selects an image and creates a Pod for the member. The scheduling unit carries its native runtime. Running several tools as one Worker does not provision a new sandbox per call.

I also found a substantial [sandbox creation path](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/sandbox.go#L221-L248). It prepares a SandboxSet and passes a SandboxClaim with image update and volume information to a plugin. Reading that alone would put the provider on my shortlist. I tried two ways of reaching it.

| Entry point | Same revision | Observation |
| --- | --- | --- |
| Construct SandboxBackend with a fake plugin | 192d1b82 | The creation test passes and the plugin receives a SandboxClaim. |
| Call buildWorkerBackends with incluster and sandbox | 192d1b82 | The factory warns that this option is unsupported and returns zero backends. |

Both tests passed. [The first](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/sandbox_test.go#L410-L447) asks whether a supplied instance can assemble a claim. [The second](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/app/app.go#L1034-L1063) asks who gives the Controller that instance at startup. I would budget for Docker or Kubernetes when adopting this distribution. Per-task cloud sandboxes require a separate decision about provisioning, integration and reclamation.

The [RepoMesh deployment retrospective](https://github.com/LBP97541135/GOAI-infra-repomesh/blob/d8b76305a6fcd1c1fa1168265bdb1741e976124b/docs/agentteams-worker-failure-review-20260830.md#L236-L263) separates resource health, a manager-to-worker round trip and identity continuity after container recreation. It describes that team’s local images. I would extend their check by submitting a file before recreation and asking the downstream worker to read that exact version afterwards.

### Placing tools and keeping their files

AgentScope offers [workspace implementations](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/__init__.py) for local directories, Docker, Bubblewrap, Apple Container, Kubernetes, E2B, Daytona and OpenSandbox. Isolation depends on the backend and how the tool is wired. With OpenSandbox the application still runs the model loop. Commands routed through this backend execute remotely via [commands.run](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_backend.py#L94-L154). A custom Python function does not move there automatically.

[OpenSandboxWorkspaceManager](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/workspace_manager/_opensandbox_workspace_manager.py#L53-L81) defaults to per-agent allocation. An [isolation policy](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/workspace_manager/_base.py#L121-L186) or an explicit binding supplies the ID. The manager locks by `workspace_id`, checks the cache and verifies reuse. On a miss, [remote discovery](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L320-L403) uses metadata to locate a running or paused sandbox and connects or resumes respectively. An absent sandbox triggers creation.

I held the user and agent fixed and varied the session, workspace and reuse result. I kept the real [cache and eviction logic](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/workspace_manager/_opensandbox_workspace_manager.py#L247-L330) and replaced remote construction with numbered test doubles. The numbers start at zero and identify in-process objects only.

| Session | Workspace | Condition | Object | Build calls |
| --- | --- | --- | --- | --- |
| s1 | w1 | First request | 0 | 1 |
| s2 | w1 | Reuse succeeds | 0 | 1 |
| s2 | w2 | Change workspace only | 1 | 2 |
| s1 | w1 | Reuse fails | 2 | 3 |

Read rows two and four together. A different session received the same object. Returning to the original session and workspace produced a different one. This establishes the manager’s branch choice only. A rebuild can still reattach to the same remote instance. Sandbox identity and file contents are separate checks.

In [a second probe](https://github.com/teavamc/engineering-notes/blob/748d259e9925738008bdf17f2d4fdfca2c37e6cf/_preview/agentteams-agentscope-harness/lab/workspace_trace.py) I bypassed the local cache and held the workspace at `w1`. I kept lookup, attachment and lease logic intact and doubled the provider calls. With only running instance a, the framework connected to a. Adding a newer paused instance b made it resume b. An empty result led to creation.

The [selection rule](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L320-L400) sorts by creation time. Suppose A wrote a file to a and C later attached to b. Both could report the same workspace name. To establish what C read I would record the physical instance ID and file digest. The probe measures selection only. It never writes to a cloud disk.

I then tested [renewal immediately after attachment](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L182-L207) on instance a. A simulated 503 kept the handle and scheduled an earlier retry on use. For a 404, [the renewal code](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L244-L291) marked the lease lost and initialization aborted. I saw no fallback to an empty instance in that call. Finding no candidate and losing one during attachment are separate recovery cases.

During normal teardown [OpenSandbox attempts to pause](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L209-L227). [K8sWorkspace](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_k8s/_k8s_workspace.py#L1-L25) deletes its Pod and retains its PVC by default. Failed initialization has separate [cleanup rules](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/workspace_manager_opensandbox_test.py#L80-L192) for newly created and pre-existing instances. For cost estimates I would separate active compute, paused retention and persistent volumes. Counting online agents misses the last two.

### Can a teammate open the same path?

This is the first thing I would verify before choosing. [AgentCreate](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_agent_create.py#L436-L451) makes a distinct worker session and writes the leader’s workspace ID into it. Sharing a file is easy. Two members may also write to the same path. Counting sessions tells me little about isolation.

[AgentInvite](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_agent_invite.py#L346-L377) looks up the caller’s sessions for the invited agent. In the [same-owner test](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/service_team_tools_test.py#L1479-L1496) a distinct borrowed session retains the invited agent’s workspace. The [cross-owner test](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/service_team_tools_test.py#L1583-L1602) checks that the owner’s private workspace is never borrowed. Both members may receive a filename. Whether they can open it depends on the actual binding.

Across harnesses or tenants I would hand over a versioned artifact reference, digest and scoped read access, then verify it under the recipient’s identity. Shared directories suit co-editing. Frozen artifacts suit independent review. If A can overwrite the bytes while C reviews them, which version did C approve?

## Changing harnesses halfway through a task

Assigning separate tasks to Codex and Hermes requires identities, routing, task permissions and artifact access for both members. Switching one worker from Codex to Hermes mid-task also requires evidence about the old process, its last write and the authority to submit.

The AgentTeams [recovery contract](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-recovery-boundaries.md#L10-L32) preserves Worker identity and task ID. The target harness reads common configuration, completed steps, remaining work and artifacts. Its private conversation is a conditional cache. [Configuration generation, execution generation and delivery leases](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/member-runtime-config-contract.md#L119-L132) serve separate purposes. Late results, notification retries and configuration refreshes need different checks.

The same recovery document records unfinished work around Matrix receipt evidence and native SDK cursors. Copying one harness’s session files into another cannot establish recovery. AgentScope’s A2A context identifies a remote conversation. It cannot resume a half-executed external command on behalf of the local process.

## How I would choose

The [Socratopia migration note](https://github.com/caoronglin/Socratopia-agentscope/blob/1b8449bc51956d6ae446d297b207e8887fcd150b/docs/AGENTSCOPE_ONLY.md#L8-L14) describes a useful split. Each inference gets a fresh agent. Course facts stay in SQLite and Markdown. The model joins the discussion while the application owns grading and archival. A [Nanzi upgrade assessment](https://github.com/RandyChen1985/nanzi-ai-agent-platform/blob/03d6e2984290d50fe98eb3219f3ed9d038e52e17/docs/md/agentscope_2.0.11_upgrade_assessment.md#L191-L207) inventories existing parallel delegation before asking whether a leader needs to plan dynamically. I would start a selection meeting by listing the decisions another system already owns.

| Decision | When I lean toward AgentTeams | When I lean toward AgentScope |
| --- | --- | --- |
| Product entry | Humans request, follow up and receive results in Matrix. | An existing product needs streaming chat, a Web UI or realtime voice. |
| Frequent changes | Membership, roles, dispatch and review policy. | Reasoning, memory, tool scheduling and structured output. |
| Execution boundary | Members need distinct processes, images and native tools. | An app hosts sessions and moves selected tools to remote execution. |
| Dependencies | The next step consumes a precise predecessor submission. | Use SOP for ordered handovers or let the leader choose follow-ups. |
| Concurrency | Plan around ready nodes, available workers and resource quotas. | Parallelize across members and budget service, model and tool capacity separately. |
| Files | Hand off immutable versions with verifiable evidence. | New teammates should edit a shared working directory. |
| Recovery | Inspect execution generations, checkpoints, delivery and final reporting. | Restore the SOP step, executor context and workspace separately. |
| Human input | Intervene at approvals, rework and overall acceptance. | Pause at a tool call or wait for a human verdict on an SOP step. |
| Operations | Operate a controller, Matrix, object storage and member images. | Embed an SDK first, then add storage, messaging and workspace services. |
| Cloud sandbox | Existing member containers and capacity to validate a separate provider integration. | Use existing OpenSandbox, E2B or similar environments for tool execution. |

The hidden cost here is operational ownership. With AgentTeams I would track [model grants](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/model-grant-enforcement.md#L7-L24), [native approvals](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/runtime-approvals.md) and the image matrix. AgentScope gives me direct control over [the loop and middleware](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README.md#L122-L136) plus optional [session and scheduling services](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README.md#L179-L193). If I need auditable cross-process deliveries, I still have to define submission, acceptance and retry semantics for the application.

### My design for several coding harnesses and a cloud sandbox

Consider an API change by Codex, an independent compatibility review by Claude Code and a regression run in a cloud sandbox. Only reviewed code may ship. My first question is who has the authority to mark that change ready for release.

If GitHub and CI already enforce merge requirements, I would leave that decision there. AgentScope can run tools and read test output, with SOP handling a fixed review procedure. Controlled tools can invoke the two coding CLIs and capture exit codes and patch versions. Two commands alone would not justify operating a second team system.

If requests originate in a room, developers and reviewers have durable identities, and parallel branches must rejoin after reassignment or revision, I would first evaluate AgentTeams. I would bind both review and regression results to the exact patch version. A new patch would invalidate the prior approval.

**This integration is a design proposal. I have not run it end to end.** AgentTeams would own the graph across members. A managed Worker would call an AgentScope service through an adapter. That service would own reasoning, tools and workspace and return a candidate artifact. The Worker would verify the bytes and submit under the current execution identity. The outer layer would own final acceptance and the reply to the original room.

I would store one record per requested check, keyed by repository, revision, check and target. A separate execution generation would fence result writes. A replacement could still find the original operation while a late writer could no longer override the replacement’s decision. Session and workspace IDs locate resources. I would also store the digest of the bytes actually read.

If a release call timed out, I would query the destination by the original operation key and record a confirmed success. If it supports neither lookup nor idempotent submission, I would stop for a human check. Repeated delivery cannot recover evidence the destination never kept.

## What I would test before adoption

The [OrgRebase integration notes](https://github.com/bingjiezhu/OrgRebase/blob/ef0785041b68bef13b4f5e0227c0e6d5f969046f/orgrebase/docs/MATRIX-OBSERVATION.md#L1-L17) distinguish visibility in Element from a worker taking a task from a room. A service account publishes a verified snapshot and reads the message back. That checks what an observer can see. I would add the following four exercises to check execution.

I would swap leader and worker roles on the candidate harnesses, following the [upstream cross-runtime criteria](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-integration-guide.md#L217-L234) for simple and dependent work. I would then isolate four failure points. These are proposed deployment checks.

| Interruption | Evidence to read independently after recovery |
| --- | --- |
| A submitted before C received its notice | Check the frozen submission ID, C’s assignment and the notification transaction. Replaying a notice must not duplicate work. |
| The tool wrote a file and lost its reply | Look up the operation key and verify the digest before reusing the result. |
| A Worker switches harnesses and the old process returns late | Inspect the active generation, completed steps and decision for a stale overwrite. |
| The cloud workspace expired but the session survived | Read the versioned file and verify its contents. Distinguish reattachment, reconstruction and data loss. |

[The experiment log](https://github.com/teavamc/engineering-notes/actions/runs/50818237007) covers three rounds of AgentTeams recovery, three rounds of seven Redis cases and three rounds of five OpenSandbox routing cases, plus eight adapter tests and 38 SOP tests. The [reproduction commands](https://github.com/teavamc/engineering-notes/blob/bbe9af5fd6276e256a8d9340c273b156b9f013a9/.github/workflows/trace-stage-boundaries.yml) include source revisions, test names and dependencies. Go uses an in-memory object store. Redis runs with disk persistence disabled. The provider, model and external messaging interfaces are doubled or inactive.

The earlier baseline included [three Go checks](https://github.com/teavamc/engineering-notes/actions/runs/50797171195/job/156761871689) for direct handoff, plugin construction and open source registration. [The other run](https://github.com/teavamc/engineering-notes/actions/runs/50797171195/job/156761871124) covers four AgentTeams protocol verdict tests, 31 AgentScope Python tests and two probes for member types and workspace reuse. The [reproduction workflow](https://github.com/teavamc/engineering-notes/blob/54810177ffeef6d7720d2565a4b6d33104170fdd/.github/workflows/research-harness.yml) pins both source commits and records the commands, assertions and doubles. Transitive packages are not fully locked.

These checks used no live cloud sandbox, model or Matrix cluster. They measure neither latency nor cost nor model task success. The AgentTeams [verdict tests](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/tests/task-protocol/test_protocol_verdict.py#L6-L37) preserve a useful counterexample. A wrong business answer can still satisfy every handoff requirement.

Back to the failed send. Two copies sit in the inbox. How many releases should exist? I want to answer that from the reviewed revision and the release receipt. Before choosing a framework I would ask to see that recovery demonstrated.
