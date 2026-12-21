# AgentTeams and AgentScope in practice

The [official AgentScope 2.0 overview](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/assets/images/agentscope.png) places AgentTeams and QwenPaw in the application area above the framework. My first design question is what I want the system to manage. Is it the model and tool calls within a reasoning loop, or a group of independently running workers handing off results?

Both systems support multi-agent work. AgentScope lets an application define the reasoning loop and optionally host multiple sessions as a service. AgentTeams manages teams, worker lifecycles and task dependencies outside each agent harness. The diagram shows where the projects fit in the ecosystem. The deployment configuration determines which harness a worker actually runs.

When CI already ties reviews and tests to a revision, I would keep those rules in CI and use AgentScope for model calls and tools. When independently managed workers need to divide, revise and reassign work according to dependencies, I would evaluate AgentTeams first.

## Architecture

The first diagram groups the components of a deployable platform. The second groups packages in a Python library. They count different things. Vertical position indicates responsibility, independent of call order.

### AgentTeams platform architecture

The [official architecture guide](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/zh-cn/design/architecture.md) separates the controller stack from Manager and Worker deployments. Reading the logical and deployment diagrams together, I group the platform into **4 layers and 11 logical components**. The CLI inside a worker container belongs to the access layer. The backend managing the same container belongs to the control layer.

![Eleven AgentTeams components grouped by access, control, agent runtime and infrastructure.](figures/agentteams-architecture-960x809.svg)

Figure 1. AgentTeams responsibilities. Local mode bundles several services in a single container. Kubernetes can deploy them separately. The same logical boundaries apply in both deployments.

Consider worker creation. Among the 32 immediate packages [inside the controller](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal), `server` handles requests, `controller` reconciles desired and actual state, and `backend` manages containers or pods. Adding a container platform starts at the backend interface. Changing tool invocation starts at the integration between the harness and TeamHarness.

The [controller](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/architecture.md#L7-L15) manages human users, teams, managers and workers. A user submits a request through Matrix. The manager can route it to a team leader, who plans the work and assigns nodes to workers. Each worker’s `spec.runtime` selects its harness.

[Three records](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/state-and-storage-layers.md#L9-L50) serve different purposes. The controller tracks member configuration and status. Matrix holds room messages. Object storage holds tasks, artifacts and notification records. To decide whether testing can start, the scheduler checks prerequisites and submissions in the plan. A room message saying that review is complete lacks that information.

### AgentScope Python package structure

The blue framework area in the official overview contains seven major blocks. Agent Service manages sessions, background jobs and a workspace pool. In the middle, Agent Engine coordinates reasoning, permission checks and tool execution. Event System streams events, and Workspace supplies files and execution environments. Below them, Model connects providers, Context Management compresses or offloads context, and Agent Middleware lets applications intervene in reasoning and execution.

One block can span several packages. The engine alone touches `agent`, `permission` and `tool`. I counted the immediate subdirectories of the [Python 2.0.14dev source tree](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope) containing `__init__.py`. The **27 subpackages** fall into **5 layers** by primary responsibility. This includes the private `_utils` package and excludes standalone modules at the root and nested packages.

![The 27 AgentScope subpackages grouped by access, orchestration, execution, capabilities and foundations.](figures/agentscope-architecture-960x1212.svg)

Figure 2. AgentScope packages. An application can use the agent directly with its choice of models, tools and workspaces. The service entry point is optional for embedded use.

The [official 2.0.13 service diagram](https://github.com/agentscope-ai/docs/blob/aa454589c0ec2e378ce1ba0c3ad7ff1810cb8ff7/zh/versions/2.0.13/deploy/agent-service.mdx#资源模型) expands the resource model within `app`. A user ID defines a tenant boundary. Inside it, credentials, agents, sessions, workspaces, messages and schedules are six persistent resources. The message bus is the seventh resource. One agent can have multiple sessions. Each session owns its messages and binds to a workspace. Whether two sessions see the same files depends on workspace allocation.

An application configures an [agent](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/agent/_agent.py#L137-L253) with a model, toolkit and middleware. A call to `reply_stream` exposes reasoning, tool calls and replies as events. The application can customize confirmation before a tool call, context compression and model selection. In AgentTeams, such changes depend on the interfaces each harness exposes.

For a service deployment, the [application factory](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_app.py#L119-L140) accepts three components. Storage persists agents and sessions, MessageBus carries messages across sessions, and WorkspaceManager allocates tool environments. Even with [SQL or Redis storage](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/storage/__init__.py), multiple processes need a [message bus](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/message_bus/__init__.py) that can communicate across process boundaries.

## Review and revision

A development task goes through implementation, independent review and regression testing. After a reviewer requests a change, the developer submits a revision. Testing needs two inputs, the revised code and a review of that revision. Checking only that code was submitted and a review passed can pair new code with an old approval.

I use this workflow to compare AgentTeams with the Python edition of AgentScope. **The key difference is where the system records dependencies.** The AgentTeams controller maintains a task graph across workers. It can record a correction and a fresh review as separate prerequisites for testing. Of the collaboration mechanisms in AgentScope, its standard operating procedure (SOP) engine records verdicts within a step and passes the preceding submission to the next step.

| Mechanism | Input to the next participant | What remains to verify |
| --- | --- | --- |
| AgentTeams task graph | Upstream submissions and artifacts linked by the plan | Whether the downstream worker verified the referenced version |
| AgentScope SOP | The previous step’s submission | Whether it identifies the reviewed revision and verdict |
| TeamPipeline | The member’s final reply goes to the leader | Whether the leader issues the next call in dependency order |
| TeamSay | A message in the target session’s inbox | Whether the recipient processed it and recorded a decision |

### How AgentTeams revises test dependencies

In the [upstream revision test](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff_test.go#L204-L304), the original plan runs implementation, review and testing in order. The leader rejects the review submission and adds a correction and a second review under the same parent task. The tester waits after the correction and receives an assignment only after the second review. Its `depends_on` now includes the IDs of both new nodes.

The original implementation remains complete. The original review retains its submission ID and is marked for revision. The dependency history identifies the new inputs while preserving the reason for the earlier rejection.

Completing a node and accepting the entire request are separate decisions. For nodes eligible for [direct handoff](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff.go#L43-L87), the controller can assign ready successors after submission. Explicit approval gates still require a decision, and the leader accepts the final result. [Earlier instructions](https://github.com/agentscope-ai/AgentTeams/blob/bdc4f640828d8ca3eb8db2cee53eebd875d827f5/manager/agent/team-leader-agent/skills/task-management/references/dag-tasks.md#L34-L70) prescribed per-node leader checks. That rule does not apply to every node in the tested revision.

### How AgentScope SOP records verdicts

The [experimental Python SOP engine](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README_zh.md#L75-L79) defines ordered steps with executors and verifiers. In the [rejection test](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/app_sop_service_test.py#L312-L346), the next attempt receives the reviewer’s feedback. The step retains both verdicts after the correction passes. When [verification pauses](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/sop_engine_test.py#L479-L502), only verification resumes. The executor ran once and the verifier twice.

For the development workflow, I would make implementation and verification one step and testing the next. The [input to the test step](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/sop/_engine.py#L109-L184) comes from the preceding submission. I would include the revision and artifact digest and check the verdict for that revision before testing. The workflow can [resume from serialized state](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/sop_engine_test.py#L524-L564). A stateful executor needs [separate persistence](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/sop/_state.py#L108-L128) for its session.

### Delegation and messaging

With [TeamPipeline](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_team_pipeline.py#L113-L150), a leader decides what to do next from members’ replies. The [scheduler](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_team_pipeline.py#L303-L432) can run different members concurrently and return results in call order. A review that depends on implementation must be delegated after implementation returns. The default `reset_members=True` clears member context when the leader finishes its reply. Results needed in later turns require separate storage.

[TeamSay](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_team_say.py#L280-L307) sends messages across sessions. It writes to the inbox, then checks whether a consumer is already registered before requesting a wake-up. A successful send confirms the producer completed delivery. The reviewer must still record a verdict.

![Recovery projects the saved result into the plan. Retrying a whole send and retrying a wake leave different inbox counts.](figures/agentteams-agentscope-handoff-960x658.svg)

Figure 3. The top panel follows recovery after a failed parent update. The lower panel compares independent retries. Queue counts measure entries, not model executions.

I interrupted each path after its first write. AgentTeams recovered the saved submission and assigned the next task. In AgentScope, a failure between the inbox write and the wake-up left a message that a resend duplicated. These tests cover task recovery and message delivery respectively. They do not rank the reliability of the two frameworks.

## Collaboration across harnesses

**Codex and Claude Code can take different roles in implementation and review. The integration determines who owns submission and recovery.** Changing models affects inference. Changing harnesses can also change tool invocation, session formats and recovery behavior.

| Integration | Task owner | When to use it |
| --- | --- | --- |
| Independent workers | Each worker accepts and submits its own tasks | Separate identities, permissions, notifications and recovery records |
| Command-line tool | The calling worker submits the result | A single coding operation or a command result |
| Remote agent | The remote service executes and the application maps task IDs | An existing service must support continuation or cancellation |

### The AgentTeams task protocol

The [runtime configuration](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/interface.go#L35-L80) recognizes QwenPaw, CoPaw, OpenClaw, Hermes, OpenHuman, DeepSeek Harness, Codex, Claude Code, OpenCode and Qoder. Deployment also depends on [available images](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/helm/agentteams/values.yaml#L335-L365) and role support. The documentation marks [OpenCode](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/development/opencode-harness.md#L1-L10) as a candidate and [Qoder](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/qoder-harness.md#L1-L11) as experimental. Pi and CFuse are absent from the built-in list at this revision.

Independent workers use a [task adapter](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-integration-guide.md#L148-L175) to accept work with `begin`, execute in the assigned workspace and register a result with `submit`. The next worker gets [task and submission IDs, a conclusion and file references](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-integration-guide.md#L285-L300). Each harness keeps its native session. The reviewer reads the referenced files. With [command-line delegation](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/manager/agent/worker-skills/coding-cli/SKILL.md#L1-L23), the original worker retains responsibility for acceptance and submission.

Two adapter tests illustrate the division of work. [The Hermes adapter](https://github.com/agentteams-group/agentteams-harness-hermes/blob/ac50686c89c630f11f8f135d7e7c7e22501e3930/src/hermes_matrix/public_tasks.py#L153-L211) binds the output directory to its terminal and restores the prior directory afterwards. Its [context test](https://github.com/agentteams-group/agentteams-harness-hermes/blob/ac50686c89c630f11f8f135d7e7c7e22501e3930/tests/test_public_tasks.py#L69-L112) retains the path in the prompt and omits the full preview. [The DeepSeek adapter](https://github.com/agentteams-group/agentteams-harness-deepseek/blob/3db5fc6de3a841062856e123fecef27be3c658ee/scripts/matrix_bridge.py#L815-L847) sends a pending notification for an already saved result. In the corresponding [recovery test](https://github.com/agentteams-group/agentteams-harness-deepseek/blob/3db5fc6de3a841062856e123fecef27be3c658ee/tests/test_task_recovery.py#L129-L189), the model runner received zero calls.

### Local members and remote calls in AgentScope

The Python SDK provides a local Agent, RealtimeAgent for live audio and A2AAgent for remote services. Their interfaces differ. TeamPipeline requires a local Agent at this revision. I passed both types through the same member validator. It accepted the local Agent and rejected A2AAgent.

For an existing remote service, I would expose the [A2A client](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/agent/_a2a_agent.py#L200-L216) as a tool to a local member, persist `context_id` and `task_id`, and handle cancellation and artifact retrieval in the application. The [continuation test](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/a2a_agent_test.py#L706-L765) covers a remote task awaiting input. Each CLI needs a separate protocol compatibility check.

## Cloud sandboxes and file isolation

AgentTeams deploys a worker with its native tools. The AgentScope Workspace interface routes selected tools to an execution environment. Both can use containers. What differs is whether the container runs a whole worker or selected tool operations.

![The open source AgentTeams bootstrap skips the sandbox backend. AgentScope checks reuse by workspace ID before looking up or creating a remote sandbox.](figures/agentteams-agentscope-sandbox-960x660.svg)

Figure 4. The dashed box marks a backend implemented in the repository but absent from the tested open source registry. The lower panel shows how AgentScope selects, resumes or creates a sandbox.

### Backend registration in AgentTeams

The tested embedded deployment registers Docker. In a cluster, the default [Kubernetes backend](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/kubernetes.go#L222-L408) creates a Pod for each worker. The repository also contains [sandbox provisioning code](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/sandbox.go#L221-L248), so I tested construction and startup registration separately.

| Entry point | Observed behavior |
| --- | --- |
| Construct SandboxBackend with a test plugin | The plugin received a SandboxClaim with image and volume settings. |
| Select the sandbox backend in cluster mode | The open source factory warned that the option was unsupported and registered zero backends. |

The [plugin test](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/sandbox_test.go#L410-L447) establishes that the backend can construct a request. Given the [startup code](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/app/app.go#L1034-L1063), a deployment requiring a dedicated cloud sandbox per task still needs a verified provider integration and allocation and cleanup policies.

### Workspaces and sandbox instances in AgentScope

[Workspace options](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/__init__.py) include local directories, Docker, Bubblewrap, Apple Container, Kubernetes, E2B, Daytona and OpenSandbox. With OpenSandbox, the application runs the model loop. Commands routed through the workspace use the [remote command interface](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_backend.py#L94-L154). Registering a Python function alone leaves it in the application.

The [workspace manager](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/workspace_manager/_opensandbox_workspace_manager.py#L53-L81) defaults to allocation per agent, subject to explicit bindings. [Creating a member](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_agent_create.py#L436-L451) can give a new session the leader’s workspace. [Inviting a member](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_agent_invite.py#L346-L377) involves an ownership check. In the tests, a same-owner invitation retained the invited agent’s workspace. A cross-owner invitation did not reuse its private workspace.

A workspace ID alone cannot identify the remote instance. On a cache miss the framework [selects the newest matching instance](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L320-L400) among running and paused sandboxes. In the provider simulation, it resumed a newer paused instance even though an older one was still running.

For independent review I would persist the file version and digest at submission and verify them again at the start of review and testing. A shared workspace can give two members access to a common path without guaranteeing that they read the same bytes.

## Switching harnesses during a task

Assigning different tasks to separate harnesses requires member identities, task permissions and a shared handoff protocol. Moving a running task between harnesses also requires determining whether the original process can still submit, which operations completed and which results still need delivery.

The AgentTeams [recovery protocol](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-recovery-boundaries.md#L10-L32) retains the worker identity and task ID. The new harness reads shared configuration, completed steps, remaining work and artifacts. An execution generation identifies the current attempt. [Submission validation](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_submit.go#L77-L118) also checks process and instance identity. Native session reuse depends on compatible runtime, checkpoint, digest and expiry.

An external tool may finish writing a file or publishing a release before its response is lost. I would query the destination using the original operation ID. If the destination offers neither lookup nor idempotent submission, I would pause for manual verification. Restoring a session cannot determine the outcome of an external operation.

## Choosing an architecture

I would first identify the system authorized to accept the result. The table maps the requirements of the development workflow to implementation choices.

| Requirement | First choice to evaluate | Reason |
| --- | --- | --- |
| Independent work streams must converge on reviewed revisions | AgentTeams task graph | Prerequisites and revisions can be inspected separately. |
| A fixed sequence with retries within a step | AgentScope SOP | The step retains verdicts and supports human review and resumption. |
| The leader chooses the next member from prior results | AgentScope TeamPipeline | Delegation returns a tool result to the leader. |
| CI owns releases and needs model calls and remote tools | AgentScope SDK and workspaces | The application can configure models, tools and execution environments separately. |
| Member images, identities and room access need central management | AgentTeams controller | Workers are managed resources. Operations include the controller, Matrix and object storage. |

### Integration with existing CI and cloud sandboxes

Consider Codex implementing a change, Claude Code reviewing it and a cloud sandbox running regression tests. If CI already ties revisions to approvals and test results, I would leave merge decisions there. The application can call each coding tool and record the exit status, revision and test report.

If development and review also need independently managed workers, AgentTeams could own the task graph. A worker could invoke AgentScope for tool execution and verify the returned artifact before submission. CI would accept only reviews and tests matching the current revision. This is a proposed integration. I have not tested the two harnesses together end to end.

## Methods and limits

I used [AgentTeams 192d1b82](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/README.md) and [Python AgentScope d1ad690f](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README.md), which reports [version](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/_version.py) 2.0.14dev. These checks exercise specific code paths without a live cloud sandbox, model or Matrix cluster. They do not compare throughput, cost or model success rates.

### Failed parent update

In the [controller test](https://github.com/teavamc/engineering-notes/blob/748d259e9925738008bdf17f2d4fdfca2c37e6cf/_preview/agentteams-agentscope-harness/lab/projection_test.go) I used an in-memory object store and blocked only the conditional write recording the submission ID on the parent. Implementation had finished while review remained `planned`. The submission endpoint can [return HTTP 200](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff.go#L58-L87) with `mainProjection` and `dispatchStatus` both `pending`.

Restoring writes alone left the reviewer waiting. The first [recovery scan](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_notifications.go#L222-L244) recorded the original submission ID on the parent. After [checking prerequisites](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_plan_dispatch.go#L131-L191), the controller marked review `assigned`. A second scan preserved the transaction ID. That field can already be populated while a task waits, so its presence alone cannot establish assignment.

### Failed wake-up after enqueue

The [messaging tests](https://github.com/teavamc/engineering-notes/blob/748d259e9925738008bdf17f2d4fdfca2c37e6cf/_preview/agentteams-agentscope-harness/lab/note_trace.py) used a real Redis process with disk persistence off and a separate database per case. No background process drained messages. The producer writes to the inbox and checks consumer registration [under one lock](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_bus_ops.py#L1770-L1811). If no consumer is registered, it releases the lock and calls `enqueue_run_trigger`. I raised an exception at that call.

| Test condition | Inbox A | Inbox B | Total wake entries |
| --- | --- | --- | --- |
| Send to an idle session | 1 | 0 | 1 |
| Send with a registered consumer | 1 | 0 | 0 |
| Wake fails on an idle session | 1 | 0 | 0 |
| Repeat the entire send | 2 | 0 | 1 |
| Retry only the wake request | 1 | 0 | 1 |
| Second wake fails during broadcast | 1 | 1 | 1 |
| Repeat the broadcast | 2 | 2 | 3 |

A normal send and a failed wake can both leave one inbox entry and zero wake entries. Diagnosis also requires consumer registration and session state. Retrying only the wake is a control in this experiment. Concurrent consumption and changing leases complicate that choice in production.

I also verified the [consumer exit check](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_bus_ops.py#L1814-L1865). It drains and reinserts messages, preserving the payload but changing the Redis Stream entry ID. For operations such as publishing a release, deduplication needs a business request ID that stays stable across retries.

### Workspace reuse and lease renewal

I kept the user and agent fixed, doubled remote construction and retained the [workspace cache logic](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/workspace_manager/_opensandbox_workspace_manager.py#L247-L330). Two sessions bound to one workspace could reuse a local object. A failed reuse check forced reconstruction even when both IDs were unchanged. This observation says nothing about remote file retention.

The [provider tests](https://github.com/teavamc/engineering-notes/blob/748d259e9925738008bdf17f2d4fdfca2c37e6cf/_preview/agentteams-agentscope-harness/lab/workspace_trace.py) used simulated SDK responses. An empty lookup caused creation. A 404 during renewal after attachment aborted initialization. For a 503, the [renewal logic](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L244-L291) retained the handle and scheduled an earlier retry.

### Reproduction materials

The [run log](https://github.com/teavamc/engineering-notes/actions/runs/50818237007) covers three rounds of controller recovery, Redis and OpenSandbox checks, plus 8 adapter tests and 38 SOP tests. The [workflow](https://github.com/teavamc/engineering-notes/blob/bbe9af5fd6276e256a8d9340c273b156b9f013a9/.github/workflows/trace-stage-boundaries.yml) lists revisions and commands. [Baseline tests](https://github.com/teavamc/engineering-notes/blob/54810177ffeef6d7720d2565a4b6d33104170fdd/.github/workflows/research-harness.yml) cover member types, direct handoff and backend registration. Transitive dependencies are not fully pinned.
