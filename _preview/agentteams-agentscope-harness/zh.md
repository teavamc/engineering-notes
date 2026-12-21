# AgentTeams 与 AgentScope 的架构与选型

[AgentScope 2.0 的官方全景图](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/assets/images/agentscope.png)把 AgentTeams 和 QwenPaw 放在框架上方的应用区。选型时，先看你需要管理什么。是一次推理里的模型和工具调用，还是一组能独立运行、互相交付成果的成员？

两者都能组织多个 Agent 协作。AgentScope 允许应用定义推理循环，也可以用服务层托管多个会话。AgentTeams 在成员运行时（harness）之外维护团队、成员生命周期和任务依赖。全景图说明了两者在生态中的位置，具体成员用哪个运行时，还要看部署配置。

如果已有 CI 系统按提交版本管理评审和测试，我会保留这套规则，用 AgentScope 组织模型调用和工具执行。如果多个独立运行的成员需要按任务依赖分工、返工、重新指派，我会优先评估 AgentTeams。

## 架构对比

下面两张图按职责分层。第一张拆解一套可部署的平台，第二张拆解一个可嵌入应用的 Python 包。两图的计数单位不同，层的顺序也不代表调用顺序。

### AgentTeams 的平台架构

[官方架构说明](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/zh-cn/design/architecture.md)把控制器及配套服务、Manager 和 Worker 分开部署。对照其中的逻辑图和部署图，我把协作入口、资源管理、成员执行和共享服务拆成 **4 层、11 个逻辑组件**。例如，运行在成员容器中的命令行工具属于接入层，管理这个容器的后端属于控制层。

![AgentTeams 的接入、控制、运行和基础设施四层及其 11 个逻辑组件。](../../docs/figures/agentteams-architecture-960x809.svg)

图 1　AgentTeams 的职责分布。本地模式将多项基础服务放在同一个容器里，Kubernetes 模式可以将它们分别部署。两种部署共用这张职责图。

以创建成员为例，[控制器内部](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal)共有 32 个一级包。其中 `server` 接收请求，`controller` 协调期望状态与实际状态，`backend` 管理容器或 Pod。要接入另一种容器平台，先查后端接口。要改成员如何调用工具，先查运行时和 TeamHarness 的集成方式。

[控制器](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/architecture.md#L7-L15)维护用户、团队、管理者和执行成员（Worker）等资源。用户通过 Matrix 提出需求，Manager 可以把需求转给团队负责人（Leader）。Leader 制定计划，Worker 执行分配给自己的节点。每个 Worker 的 `spec.runtime` 指定它使用的运行时。

[三类记录](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/state-and-storage-layers.md#L9-L50)分别回答不同的问题。控制器记录成员配置和运行状态，Matrix 记录房间消息，对象存储保存任务、交付文件和通知记录。要判断测试能否开始，调度器需要核对计划中的依赖及其提交记录。房间里一条“复核完成”的消息提供不了这些信息。

### AgentScope 的 Python 包结构

先看官方全景图中蓝色的框架区，按外框可以读出七个部分。顶层的 Agent Service 管会话、后台任务和工作区池。中间的 Agent Engine 组织推理、权限检查和工具执行，Event System 对外传递事件，Workspace 提供文件和执行环境。下方的 Model 接入模型，Context Management 压缩或卸载上下文，Agent Middleware 允许应用介入推理和执行。

这些职责和源码目录并非一一对应。例如，图中的引擎横跨 `agent`、`permission` 和 `tool`。我统计了 [Python 2.0.14dev 源码目录](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope)下直接包含 `__init__.py` 的一级子目录，共 **27 个子包**，按主要职责归为 **5 层**。其中包括私有工具包 `_utils`。根目录的单文件模块和更深的子包不重复计入。

![AgentScope 的 27 个一级子包分为接入、编排、执行、能力和基础五层。](../../docs/figures/agentscope-architecture-960x1212.svg)

图 2　AgentScope 的包结构。应用可以直接使用执行层的 Agent，按需接入模型、工具和工作区。只有需要框架托管 HTTP 服务时，才需要图中的服务入口。

[官网 2.0.13 的服务架构图](https://github.com/agentscope-ai/docs/blob/aa454589c0ec2e378ce1ba0c3ad7ff1810cb8ff7/zh/versions/2.0.13/deploy/agent-service.mdx#资源模型)进一步展开了 `app` 里的资源关系。用户标识划定租户边界。边界内，凭证、智能体、会话、工作区、消息和调度是六类持久化资源，加上消息总线共七类。一个智能体可以有多个会话，每个会话保存自己的消息并绑定工作区。要决定两个会话能否看到同一份文件，还要看工作区的分配策略。

应用构造 [Agent](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/agent/_agent.py#L137-L253) 时可以指定模型、工具集和中间件。一次 `reply_stream` 调用以事件形式返回推理、工具调用和回复。工具执行前的确认、上下文压缩和模型选择都可以在应用中调整。在 AgentTeams 中，这类改动取决于成员所用运行时开放的接口。

部署为服务时，[应用入口](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_app.py#L119-L140)分别接收三个组件。Storage 保存 Agent 和会话，MessageBus 传递跨会话消息，WorkspaceManager 分配工具的执行环境。把会话存入 [SQL 或 Redis](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/storage/__init__.py) 之后，多进程部署仍需选择能跨进程通信的[消息总线](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/message_bus/__init__.py)。

## 复核与返工

一个开发任务需要经过实现、独立复核和回归测试。复核发现问题后，开发者提交了修订版。此时，测试人员需要拿到修订后的代码和针对该版本的复核结论。只检查“代码已提交”和“复核已通过”，仍可能把新代码和旧结论配在一起。

我用这条流程比较 AgentTeams 和 Python 版 AgentScope。**两者的关键差异是由谁记录任务之间的依赖。** AgentTeams 的控制器维护跨成员的任务图，可以把修订和复核分别登记为测试的前置任务。AgentScope 提供多种协作方式，其中标准作业流程（SOP）在步骤内记录每次验收，下一步读取上一步提交的内容。

| 协作方式 | 下游收到什么 | 需要额外确认什么 |
| --- | --- | --- |
| AgentTeams 任务图 | 由计划关联的上游提交和产物引用 | 下游是否读取了对应版本并完成验证 |
| AgentScope SOP | 上一步提交的交接内容 | 内容是否包含复核结论及对应的代码版本 |
| TeamPipeline | 成员的最终回复返回给 Leader | Leader 是否按依赖顺序发起下一次调用 |
| TeamSay | 目标会话收件箱中的消息 | 接收方是否处理消息并记录决定 |

### AgentTeams 如何更新测试任务的依赖

在[上游返工测试](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff_test.go#L204-L304)中，原计划依次执行实现、复核和测试。Leader 驳回复核节点的这次提交，在同一个主任务下增加修正和再次复核两个节点。修正提交后，测试仍在等待。新的复核提交后，测试才获得指派。此时测试的 `depends_on` 同时包含修正和再次复核两个节点的 ID。

原实现保留完成状态，原复核保留提交 ID 并标记为需要修订。因此，追查测试依据时可以沿依赖关系找到新提交，也能查到上一版为何被退回。

这里需要区分节点完成和整体验收。符合[直接交接条件](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff.go#L43-L87)的普通节点提交成功后，控制器可以直接指派已满足依赖的下游节点。显式人工审批节点仍需单独审批，最终结果由 Leader 验收。[旧版操作说明](https://github.com/agentscope-ai/AgentTeams/blob/bdc4f640828d8ca3eb8db2cee53eebd875d827f5/manager/agent/team-leader-agent/skills/task-management/references/dag-tasks.md#L34-L70)要求 Leader 逐项核对结果，不能据此推断当前所有节点都需要 Leader 逐项验收。

### AgentScope SOP 如何保存验收结果

Python 版的[实验性 SOP 引擎](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README_zh.md#L75-L79)把流程定义为有序步骤，每一步可以配置执行者和复核者。[驳回测试](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/app_sop_service_test.py#L312-L346)中，复核意见进入下一次执行的输入，修正通过后，同一步留下两条验收记录。如果[复核中途暂停](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/sop_engine_test.py#L479-L502)，恢复时只需要继续复核。测试中执行者被调用一次，复核者被调用两次。

把前面的开发流程放进 SOP，可以将实现和复核配置在同一步，测试作为下一步。[引擎传给测试的内容](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/sop/_engine.py#L109-L184)来自前一步的提交。为保证版本一致，我会在提交中写明代码版本和产物摘要，并让测试步骤核对该版本的验收记录。流程状态可以[序列化后恢复](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/sop_engine_test.py#L524-L564)，执行者自己的会话仍需[单独保存](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/sop/_state.py#L108-L128)。

### 临时委派与会话消息

[TeamPipeline](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_team_pipeline.py#L113-L150) 适合由 Leader 根据成员回复决定下一步。[调度器](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_team_pipeline.py#L303-L432)可以并行调用不同成员，再按调用顺序返回结果。若复核依赖实现，Leader 应等实现返回后再委派复核。默认的 `reset_members=True` 会在本轮 Leader 回复结束后清空成员上下文，跨轮使用的结果需要另存。

[TeamSay](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_team_say.py#L280-L307) 用于跨会话传递消息。它先写收件箱，再根据接收会话是否已有消费者决定是否发出唤醒请求。发送成功只表示发送端完成了投递流程。需要复核结论时，仍要由接收方记录验收结果。

![AgentTeams 扫描后补齐主任务记录。AgentScope 中断唤醒后，整条重发和只补唤醒留下不同的收件数。](../../docs/figures/agentteams-agentscope-handoff-960x658.svg)

图 3　上图按时间展示主任务写入失败后的恢复过程。下图比较两种重试方式。队列中的条目数只能说明写入了多少条消息，无法推断模型执行了几次。

我在两条路径上分别中断了写入后的下一步。AgentTeams 恢复扫描可以利用已保存的提交继续分派。AgentScope 在消息写入后、唤醒前报错，重发会在收件箱里留下两条消息。两项实验分别测量任务恢复与消息投递，不能据此比较两个框架的总体可靠性。

## 异构运行时协作

**Codex 和 Claude Code 可以分别承担实现和复核，但接入方式决定了谁负责提交和恢复。** 更换模型只改变推理所用的模型。更换运行时还会改变工具调用方式、会话格式和中断恢复机制。

| 接入方式 | 任务归属 | 适用条件 |
| --- | --- | --- |
| 独立 Worker | 各成员分别接收任务、提交结果 | 需要独立身份、权限、通知和恢复记录 |
| 命令行工具 | 调用工具的成员负责提交 | 只需调用一次编码工具或读取执行结果 |
| 远端 Agent | 远端执行任务，本地应用维护两端的任务关联 | 已有独立服务，需要异步续接或取消 |

### AgentTeams 的公共任务协议

[运行时配置](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/interface.go#L35-L80)识别 QwenPaw、CoPaw、OpenClaw、Hermes、OpenHuman、DeepSeek Harness、Codex、Claude Code、OpenCode 和 Qoder。实际部署还要检查[镜像配置](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/helm/agentteams/values.yaml#L335-L365)和角色支持。当前文档将 [OpenCode](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/development/opencode-harness.md#L1-L10) 列为候选、[Qoder](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/qoder-harness.md#L1-L11) 列为实验性。Pi 和 CFuse 未出现在该版本的内置名单中。

独立成员通过[任务适配器](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-integration-guide.md#L148-L175)调用 `begin` 接受任务，在分配的工作区内执行，再通过 `submit` 登记结果。下游获得[任务 ID、提交 ID、结论和文件引用](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-integration-guide.md#L285-L300)。成员各自保留原生会话，复核者按引用读取文件。若仅通过[命令行委托](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/manager/agent/worker-skills/coding-cli/SKILL.md#L1-L23)调用其他工具，接单和提交仍由原成员负责。

两个适配器的测试说明了这种分工。[Hermes](https://github.com/agentteams-group/agentteams-harness-hermes/blob/ac50686c89c630f11f8f135d7e7c7e22501e3930/src/hermes_matrix/public_tasks.py#L153-L211) 将任务输出目录绑定到原生终端，结束后恢复原目录。[它的上下文测试](https://github.com/agentteams-group/agentteams-harness-hermes/blob/ac50686c89c630f11f8f135d7e7c7e22501e3930/tests/test_public_tasks.py#L69-L112)验证模型收到文件路径，提示中不包含完整预览。[DeepSeek Harness](https://github.com/agentteams-group/agentteams-harness-deepseek/blob/3db5fc6de3a841062856e123fecef27be3c658ee/scripts/matrix_bridge.py#L815-L847) 恢复时若发现结果已保存、通知尚未发出，会先补发通知。对应的[恢复用例](https://github.com/agentteams-group/agentteams-harness-deepseek/blob/3db5fc6de3a841062856e123fecef27be3c658ee/tests/test_task_recovery.py#L129-L189)中，模型执行入口调用次数为零。

### AgentScope 的本地成员与远端调用

Python SDK 提供本地 Agent、用于实时语音的 RealtimeAgent 和调用远端服务的 A2AAgent。它们的接口不同。当前版本的 TeamPipeline 要求成员是本地 Agent。我用同一个成员校验器检查两种实例，本地 Agent 通过，A2AAgent 未通过。

要接入已有的远端服务，我会让本地成员通过工具调用 [A2A 客户端](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/agent/_a2a_agent.py#L200-L216)，保存 `context_id` 和 `task_id`，并在应用中处理取消与文件回传。[远端任务续接测试](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/a2a_agent_test.py#L706-L765)覆盖等待输入后继续执行的情况。任意编码 CLI 是否支持这套协议，需要逐个确认。

## 云沙箱与文件隔离

AgentTeams 的部署单元是运行原生工具的 Worker。AgentScope 的 Workspace 接口决定哪些工具在远端执行。两种方案都可以用容器，关键区别在于容器里运行的是整个成员进程，还是某些工具调用。

![AgentTeams 的开源启动入口没有登记 sandbox 后端。AgentScope 先检查 workspace_id 对应的实例能否复用，再查找或创建远端沙箱。](../../docs/figures/agentteams-agentscope-sandbox-960x660.svg)

图 4　上图虚线框表示已实现但未在所测开源入口注册的后端。下图展示 AgentScope 如何为工作区选择、恢复或创建沙箱。

### AgentTeams 的后端注册

在所测版本中，嵌入模式注册 Docker 后端。集群内未显式配置时，默认由 [Kubernetes 后端](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/kubernetes.go#L222-L408)为 Worker 创建 Pod。仓库中也有[构造沙箱请求的代码](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/sandbox.go#L221-L248)，因此我分别验证了后端本身和启动入口。

| 验证入口 | 观察结果 |
| --- | --- |
| 直接构造 SandboxBackend，使用模拟插件 | 插件收到了带有镜像和卷配置的 SandboxClaim。 |
| 在集群模式下指定 sandbox 后端 | 开源启动入口提示不支持，注册的后端数量为零。 |

[插件测试](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/sandbox_test.go#L410-L447)通过只能证明请求可以生成。根据[启动代码](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/app/app.go#L1034-L1063)，若部署要求为每个任务分配独立云沙箱，还需另行确认提供方接入、资源分配和回收策略。

### AgentScope 的工作区与沙箱实例

[工作区后端](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/__init__.py)包括本地目录、Docker、Bubblewrap、Apple Container、Kubernetes、E2B、Daytona 和 OpenSandbox。以 OpenSandbox 为例，应用运行模型循环，通过[远程命令接口](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_backend.py#L94-L154)执行接入该工作区的命令。应用注册的普通 Python 函数不会自动转移到沙箱。

[工作区管理器](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/workspace_manager/_opensandbox_workspace_manager.py#L53-L81)默认按 Agent 分配工作区，显式绑定可以改变这一关系。[创建新成员](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_agent_create.py#L436-L451)时，新会话可以沿用 Leader 的工作区。[邀请已有成员](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_agent_invite.py#L346-L377)则会检查会话归属。测试中，同一所有者可以沿用被邀请者的工作区，跨所有者邀请没有复用被邀请者的私有工作区。

工作区 ID 也不能唯一确定远端实例。本地缓存失效后，框架在匹配该 ID 的运行中或已暂停实例里[选择最新创建的一台](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L320-L400)。当两个实例同时匹配时，我观察到框架恢复了较新的暂停实例，即使旧实例还在运行。

这会影响独立复核。我会在提交时保存文件版本和内容摘要，在复核和测试开始时分别核对。工作区相同只能说明两名成员可能访问同一路径，无法证明他们读取了相同的内容。

## 运行时切换与任务恢复

把不同任务分给两种运行时，需要分别确认成员身份、任务权限和交付协议。把同一个任务从一种运行时转交给另一种，还需要确定原进程是否仍有权提交、已经完成了哪些操作，以及哪些结果尚未通知下游。

AgentTeams 的[恢复协议](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-recovery-boundaries.md#L10-L32)保留 Worker 身份和任务 ID。新运行时读取公共配置、已完成步骤、剩余工作和产物。执行代次标识当前这一次执行。[提交校验](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_submit.go#L77-L118)还会核对进程与实例身份。原生会话只有在运行时、检查点、摘要和有效期均匹配时才能复用。

外部工具可能已经写入文件或完成发布，却没有返回响应。遇到这种情况，我会先用原操作标识查询执行结果。若目标系统既不支持查询，也不能保证重复提交只生效一次，就应暂停并人工核对。恢复会话本身无法判断外部操作是否成功。

## 技术选型

我会先确定哪个系统拥有最终验收权，再选择协作方式。下表针对前面的开发流程，列出各项需求对应的实现路径。

| 需求 | 优先评估 | 理由 |
| --- | --- | --- |
| 多个独立成员并行开发，测试需等待指定版本及复核结果 | AgentTeams 任务图 | 依赖关系和返工记录可以独立查询。 |
| 步骤固定，复核不通过时在当前步骤重做 | AgentScope SOP | 保留各次判定，支持人工复核和暂停续接。 |
| 由 Leader 根据上一步结果临时选择成员 | AgentScope TeamPipeline | 成员以工具调用形式返回结果。 |
| 已有 CI 管理合并与发布，只需增加模型和远端工具 | AgentScope SDK 与工作区 | 应用可以独立配置模型、工具和执行环境。 |
| 需要统一管理成员镜像、团队身份和房间权限 | AgentTeams 控制器 | 成员作为独立资源运行，需要维护控制器、Matrix 和对象存储。 |

### 已有 CI 和云沙箱时的集成建议

以 Codex 实现、Claude Code 复核、云沙箱执行回归测试为例。若 CI 已能关联提交、审批和测试结果，我会让 CI 继续决定是否允许合并。两种编码工具可以分别由应用调用，调用方保存退出状态、代码版本和测试报告。

若还需要把开发和复核作为独立成员管理，可以由 AgentTeams 维护任务图，Worker 调用 AgentScope 服务执行工具并返回产物。Worker 核对产物版本后提交结果，CI 只接受与当前提交匹配的评审和测试记录。这是集成建议，尚未完成两套运行时的端到端联调。

## 实验方法与适用范围

我使用 [AgentTeams 192d1b82](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/README.md) 和 [Python AgentScope d1ad690f](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README.md)，后者的[版本号](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/_version.py)为 2.0.14dev。以下实验验证特定代码路径，未接入真实云沙箱、模型或 Matrix 集群，也未比较吞吐量、费用或模型任务成功率。

### 主任务写入失败

在[控制器测试](https://github.com/teavamc/engineering-notes/blob/748d259e9925738008bdf17f2d4fdfca2c37e6cf/_preview/agentteams-agentscope-harness/lab/projection_test.go)中，我使用内存对象存储，只阻断主任务记录提交 ID 的条件写入。实现节点已完成，复核节点仍为 `planned`。提交接口此时可以[返回 HTTP 200](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff.go#L58-L87)，同时将 `mainProjection` 和 `dispatchStatus` 标记为 `pending`。

恢复写入权限后，复核节点的状态未立即改变。第一次[恢复扫描](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_notifications.go#L222-L244)把原提交 ID 写回主任务，[重新检查依赖](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_plan_dispatch.go#L131-L191)后，复核节点变为 `assigned`。第二次扫描保留了相同的通知事务 ID。该字段在等待时就可能非空，因此不能单凭它判断是否完成指派。

### 消息入队后唤醒失败

[消息实验](https://github.com/teavamc/engineering-notes/blob/748d259e9925738008bdf17f2d4fdfca2c37e6cf/_preview/agentteams-agentscope-harness/lab/note_trace.py)使用独立的 Redis 进程，关闭磁盘持久化，每个用例使用独立数据库。实验期间没有后台进程消费消息。生产者在[同一把锁内](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_bus_ops.py#L1770-L1811)写收件箱并检查消费者登记。若没有消费者，它会释放锁再调用 `enqueue_run_trigger`。我在这个调用入口注入异常。

| 测试条件 | 收件箱 A | 收件箱 B | 唤醒队列总数 |
| --- | --- | --- | --- |
| 空闲会话正常发送 | 1 | 0 | 1 |
| 已登记消费者，正常发送 | 1 | 0 | 0 |
| 空闲会话，唤醒失败 | 1 | 0 | 0 |
| 失败后重发整条消息 | 2 | 0 | 1 |
| 失败后只补发唤醒请求 | 1 | 0 | 1 |
| 广播时第二次唤醒失败 | 1 | 1 | 1 |
| 重新广播 | 2 | 2 | 3 |

正常发送和唤醒失败都可能留下“一条收件、零条唤醒”。排查时还要检查消费者登记和会话状态。只补发唤醒请求是实验对照，线上存在并发消费和租约变化，不能直接照搬。

我还验证了[消费者退出检查](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_bus_ops.py#L1814-L1865)。该检查会取出消息再写回，消息内容保持不变，Redis Stream 条目 ID 却发生变化。对发布等有外部影响的操作，应使用跨重试保持不变的业务请求 ID 去重。

### 工作区复用与续租

我固定用户和 Agent，替换远端构造函数，保留[工作区缓存逻辑](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/workspace_manager/_opensandbox_workspace_manager.py#L247-L330)。两个会话绑定同一个工作区时可以复用同一个本地对象。复用检查失败后，即使会话和工作区都没变，管理器也会重建对象。这个结果无法说明远端文件是否保留。

[远端实例测试](https://github.com/teavamc/engineering-notes/blob/748d259e9925738008bdf17f2d4fdfca2c37e6cf/_preview/agentteams-agentscope-harness/lab/workspace_trace.py)使用模拟的 SDK 响应。找不到匹配实例时，框架创建新实例。连接成功后续租返回 404 时，本次初始化中止。返回 503 时，[续租逻辑](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L244-L291)保留当前实例引用并提前安排重试。

### 复现资料

[实验记录](https://github.com/teavamc/engineering-notes/actions/runs/50818237007)包括三轮控制器恢复、三轮 Redis 和 OpenSandbox 测试，以及 8 个适配器测试和 38 个 SOP 测试。[复现脚本](https://github.com/teavamc/engineering-notes/blob/bbe9af5fd6276e256a8d9340c273b156b9f013a9/.github/workflows/trace-stage-boundaries.yml)列出版本和测试命令。[基础测试](https://github.com/teavamc/engineering-notes/blob/54810177ffeef6d7720d2565a4b6d33104170fdd/.github/workflows/research-harness.yml)另行覆盖成员类型、直接交接和后端注册。间接依赖没有全部锁定版本。
