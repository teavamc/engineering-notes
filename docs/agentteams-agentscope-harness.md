# Who wakes the next worker? Choosing between AgentTeams and AgentScope

One assertion in AgentTeams stopped me. Worker A had finished and its dependent C had an assignment. The test required A’s `task_review` to be empty. A recorded Leader review would actually fail the test.

I looked for the same handoff in AgentScope and found two answers. With `TeamPipeline`, A’s final reply becomes a tool result for the leader. With the agent service’s `TeamSay`, A can message C directly. All three paths move work forward. Each leaves different evidence.

**If the process making decisions exits now, what can its replacement rely on?** I would start with AgentTeams for a handoff recorded against a task graph. I would start with AgentScope to change the reasoning loop, assemble context or run tools in a cloud workspace. Both can form teams. I wanted to find the last step each system guarantees.

I pinned [AgentTeams 192d1b82](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/README.md) and [Python AgentScope d1ad690f](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README.md), which identifies itself as [2.0.14dev](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/_version.py). I also checked [the AgentTeams v1.3.0 bootstrap](https://github.com/agentscope-ai/AgentTeams/blob/v1.3.0/agentteams-controller/internal/app/app.go) and [the AgentScope v2.0.13 A2A type](https://github.com/agentscope-ai/agentscope/blob/v2.0.13/src/agentscope/agent/_a2a_agent.py). Those two boundaries appear in the release tags too. The experiments use the pinned commits and cover the open source implementations in these two repositories.

## Where the two architectures put control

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

## Three ways to finish a handoff

![After A finishes, AgentTeams can dispatch C, TeamPipeline returns a result to the leader, and TeamSay addresses a session inbox.](figures/agentteams-agentscope-handoff-960x658.svg)

Figure 2. The black boxes mark evidence at each boundary. I used [the existing A and C fixture in AgentTeams](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff_test.go#L125-L170) for the first path and traced the other two in their own implementations. These are separate contract checks with no shared model workload.

### 01　A handoff can skip a round trip to the leader

Ordinary work within one team uses [a main task and execution tasks](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/task-api-coordination.md#L1-L14). The main task owns the request and plan. The `depends_on` edges order the work. C’s assignment in the fixture is to verify A independently. Verification only starts after A delivers. Recording a Leader review now would preempt the very question C was asked to answer.

The [handoff guard](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff.go#L43-L87) checks membership in an active plan. Legacy tasks and explicit human approval gates marked `r1` keep their review path. On an eligible successful submission, [SubmitTask](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_submit.go#L183-L211) freezes the submission, sets the node to `completed`, records `task_handoff`, and projects the result into the main task to dispatch ready nodes.

The Go test I ran also checks that C’s assignment notice names A’s worker as sender, that the main task records the same `submission_id`, and that two notification recovery passes leave C’s `notifyTxn` unchanged. This covers dispatch records and replay. It cannot establish receipt by a live Matrix client or a successful verification by C.

Where a review is required, the [review handler](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_review.go#L135-L159) checks the exact `submissionId`. The leader completes the main task. Node handoff, a decision on a submission and delivery of the entire request are distinct. A single success rate can obscure the failing step.

### 02　TeamPipeline treats delegation as a tool call

In [TeamPipeline](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_team_pipeline.py#L113-L150) the leader calls `TeamAssign`. A member runs in its own context. Its final reply returns to the leader while its intermediate tool trace stays with the member. For C to check A, the leader must include A’s conclusion or a readable artifact reference in the next assignment. This pipeline has no direct member-to-member handoff.

The [scheduler](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_team_pipeline.py#L303-L432) groups calls by member. Different members can run concurrently in one round, calls to one member run in sequence, and results enter the leader’s context in call order. Dispatch dependent A and C together and C can run first even if their outputs look neatly ordered. **Result order does not enforce a dependency.**

One default changes follow-up behavior. With `reset_members=True`, member contexts clear when the leader’s reply ends. The leader can follow up within a reply. If the next reply depends on A’s earlier judgment, save it explicitly. For repeated execution and verification of one goal I would also consider [GoalPipeline](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_goal_pipeline.py#L65-L93).

### 03　The agent service can send directly

[TeamSay](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_team_say.py#L221-L302) resolves a member name to an agent and session, then delivers a `HintBlock` to the inbox with a wakeup. A targeted message goes to one member. A broadcast excludes the sender. [InboxMiddleware](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/middleware/_inbox_middleware.py#L1-L60) drains hints into the recipient’s context before reasoning. The sender gets a recipient count.

I would use this for findings and progress questions. For a handoff requiring acceptance, I would also persist a task ID, artifact version and explicit decision. A delivery count of one is consistent both with a recipient who has yet to reason and one who has read the message and disagrees.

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

During normal teardown [OpenSandbox attempts to pause](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L209-L227). [K8sWorkspace](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_k8s/_k8s_workspace.py#L1-L25) deletes its Pod and retains its PVC by default. Failed initialization has separate [cleanup rules](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/workspace_manager_opensandbox_test.py#L80-L192) for newly created and pre-existing instances. For cost estimates I would separate active compute, paused retention and persistent volumes. Counting online agents misses the last two.

### Can a teammate open the same path?

This is the first thing I would verify before choosing. [AgentCreate](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_agent_create.py#L436-L451) makes a distinct worker session and writes the leader’s workspace ID into it. Sharing a file is easy. Two members may also write to the same path. Counting sessions tells me little about isolation.

[AgentInvite](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_agent_invite.py#L346-L377) looks up the caller’s sessions for the invited agent. In the [same-owner test](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/service_team_tools_test.py#L1479-L1496) a distinct borrowed session retains the invited agent’s workspace. The [cross-owner test](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/service_team_tools_test.py#L1583-L1602) checks that the owner’s private workspace is never borrowed. Both members may receive a filename. Whether they can open it depends on the actual binding.

Across harnesses or tenants I would hand over a versioned artifact reference, digest and scoped read access, then verify it under the recipient’s identity. Shared directories suit co-editing. Frozen artifacts suit independent review. If A can overwrite the bytes while C reviews them, which version did C approve?

## Changing harnesses halfway through a task

Running two different workers concurrently and switching a single Worker from Codex to Hermes need separate acceptance tests. The former can rely on agreed handoffs. The latter also needs evidence that the previous process stopped, whether its last side effect happened and who may submit next.

The AgentTeams [recovery contract](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-recovery-boundaries.md#L10-L32) preserves Worker identity and task ID. The target harness reads common configuration, completed steps, remaining work and artifacts. Its private conversation is a conditional cache. [Configuration generation, execution generation and delivery leases](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/member-runtime-config-contract.md#L119-L132) serve separate purposes. Late results, notification retries and configuration refreshes need different checks.

The same recovery document records unfinished work around Matrix receipt evidence and native SDK cursors. Copying one harness’s session files into another cannot establish recovery. AgentScope’s A2A context identifies a remote conversation. It cannot resume a half-executed external command on behalf of the local process.

## How I would choose

| Decision | When I lean toward AgentTeams | When I lean toward AgentScope |
| --- | --- | --- |
| Product entry | Humans request, follow up and receive results in Matrix. | An existing product needs streaming chat, a Web UI or realtime voice. |
| Frequent changes | Membership, roles, dispatch and review policy. | Reasoning, memory, tool scheduling and structured output. |
| Execution boundary | Members need distinct processes, images and native tools. | An app hosts sessions and moves selected tools to remote execution. |
| Dependencies | The next step consumes a precise predecessor submission. | The leader chooses follow-ups or the application owns dependencies. |
| Concurrency | Plan around ready nodes, available workers and resource quotas. | Parallelize across members and budget service, model and tool capacity separately. |
| Files | Hand off immutable versions with verifiable evidence. | New teammates should edit a shared working directory. |
| Recovery | Inspect execution generations, checkpoints, delivery and final reporting. | The application already owns business state and needs session and workspace recovery. |
| Human input | Intervene at approvals, rework and overall acceptance. | Pause before a tool call and resume the right member through events. |
| Operations | Operate a controller, Matrix, object storage and member images. | Embed an SDK first, then add storage, messaging and workspace services. |
| Cloud sandbox | Existing member containers and capacity to validate a separate provider integration. | Use existing OpenSandbox, E2B or similar environments for tool execution. |

The hidden cost here is operational ownership. With AgentTeams I would track [model grants](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/model-grant-enforcement.md#L7-L24), [native approvals](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/runtime-approvals.md) and the image matrix. AgentScope gives me direct control over [the loop and middleware](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README.md#L122-L136) plus optional [session and scheduling services](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README.md#L179-L193). If I need auditable cross-process deliveries, I still have to define submission, acceptance and retry semantics for the application.

### My design for several coding harnesses and a cloud sandbox

Given Codex, Claude Code and cloud sandboxes, I would first choose who owns terminal task state. For long-lived members with distinct identities I would validate both directions in AgentTeams. To embed a capability in an existing business workflow with its own scheduler, I would start with AgentScope tools and workspaces. For one command I would keep the existing scheduler.

**This integration is a design proposal. I have not run it end to end.** AgentTeams would own the graph across members. A managed Worker would call an AgentScope service through an adapter. That service would own reasoning, tools and workspace and return a candidate artifact. The Worker would verify the bytes and submit under the current execution identity. The outer layer would own final acceptance and the reply to the original room.

The adapter needs an identity map. The outer task ID and execution generation identify an attempt. The inner session identifies conversation, the workspace locates files and the artifact version identifies bytes. Side effects need a separate business key stable across retries. On timeout, look up the original operation. Record a confirmed success and stop for reconciliation when the outcome is unknown. A late artifact after cancellation can inform diagnosis without reopening a completed decision.

## What I would test before adoption

I would swap leader and worker roles on the candidate harnesses, following the [upstream cross-runtime criteria](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-integration-guide.md#L217-L234) for simple and dependent work. I would then isolate four failure points. These are proposed deployment checks.

| Interruption | Evidence to read independently after recovery |
| --- | --- |
| A submitted before C received its notice | Check the frozen submission ID, C’s assignment and the notification transaction. Replaying a notice must not duplicate work. |
| The tool wrote a file and lost its reply | Look up the operation key and verify the digest before reusing the result. |
| A Worker switches harnesses and the old process returns late | Inspect the active generation, completed steps and decision for a stale overwrite. |
| The cloud workspace expired but the session survived | Read the versioned file and verify its contents. Distinguish reattachment, reconstruction and data loss. |

I ran [three Go checks](https://github.com/teavamc/engineering-notes/actions/runs/50797171195/job/156761871689) for direct handoff, plugin construction and open source registration. [The other run](https://github.com/teavamc/engineering-notes/actions/runs/50797171195/job/156761871124) covers four AgentTeams protocol verdict tests, 31 AgentScope Python tests and two probes for member types and workspace reuse. The [reproduction workflow](https://github.com/teavamc/engineering-notes/blob/54810177ffeef6d7720d2565a4b6d33104170fdd/.github/workflows/research-harness.yml) pins both source commits and records the commands, assertions and doubles. Transitive packages are not fully locked.

These checks used no live cloud sandbox, model or Matrix cluster. They measure neither latency nor cost nor model task success. The AgentTeams [verdict tests](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/tests/task-protocol/test_protocol_verdict.py#L6-L37) preserve a useful counterexample. A wrong business answer can still satisfy every handoff requirement.

That brings me back to the empty review record. It convinced me to keep delivery and judgment as separate steps. If I could retain only one piece of evidence for the next investigation, I would keep the exact artifact C read, together with who accepted it and on what grounds.
