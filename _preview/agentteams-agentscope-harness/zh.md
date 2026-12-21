# Worker 交卷后，谁叫醒下一个？AgentTeams 与 AgentScope 的架构取舍

我在 AgentTeams 里读到一条看起来很奇怪的断言。Worker A 已经完成，依赖它的 C 也接到了指派，测试却要求 A 的 `task_review` 必须为空。要是 Leader 留下了评审记录，测试反而会失败。

我去 AgentScope 里找同一个交接点，找到了两个答案。用 `TeamPipeline`，A 的最终回复变成 Leader 的工具结果。用 Agent Service 的 `TeamSay`，A 可以直接给 C 发消息。三条路径都能让工作继续，留下来的证据完全不同。

**我会先问，负责做决定的进程现在退出，接班的人凭什么继续？** 如果答案是任务图里已经登记的交付物，我会优先看 AgentTeams。如果我要改推理循环、组织上下文，或者把工具放到云端执行，我会先看 AgentScope。两者都能组队。这篇文章追的是两边各自承诺到哪一步。

我固定了 [AgentTeams 192d1b82](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/README.md) 和 [Python AgentScope d1ad690f](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README.md)，后者标为 [2.0.14dev](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/_version.py)。另查了 [AgentTeams v1.3.0 的启动代码](https://github.com/agentscope-ai/AgentTeams/blob/v1.3.0/agentteams-controller/internal/app/app.go) 和 [AgentScope v2.0.13 的 A2A 类型](https://github.com/agentscope-ai/agentscope/blob/v2.0.13/src/agentscope/agent/_a2a_agent.py)，这两个关键边界在对应发布标签也能看到。下文的实验跑在固定提交上，范围限于这两个仓库的开源实现。

## 先把两套架构放在同一张纸上

![上图的 Controller 管理 Worker，任务状态与 Matrix 历史分开保存。下图的 Agent 服务管理会话、消息和工具工作区。](../../docs/figures/agentteams-agentscope-control-960x694.svg)

图 1　箭头标出关键调用和写入，省略返回路径。上半张图的深色块是独立运行的 Worker，下半张是应用里的 Agent。下半张画的是完整服务，直接在 Python 里调用一个 Agent 可以省掉服务层。

### AgentTeams 把一个成员拆成三种身份

先看谁长期存在。[Go Controller](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/architecture.md#L7-L15) 维护 Human、Manager、Team、Worker 等资源。Human 经 Matrix 提出需求，Manager 可以把需求交给 Leader，Leader 规划节点，Worker 接单执行。这里的 Leader 是任务里的职责。把它换成另一个模型，既不会自动换掉 Worker 的资源身份，也不会替换任务记录。

再看谁在运行。Worker 是受管成员，`spec.runtime` 选择运行它的 harness。这里说的 harness 包括模型调用循环、工具注册、会话保存和恢复。OpenClaw、Hermes 或 Codex 可以用不同办法完成这些事。[原生适配层](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-integration-guide.md#L32-L58) 负责把各自的工具、房间事件和身份接到公共任务协议上。

最后看谁有权提交这次结果。同一 Worker 重启后可能换了进程。[提交代码](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_submit.go#L183-L211) 把团队、任务、执行代次、进程、实例和内容摘要一起用于生成提交标识。[重试分支](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_submit.go#L77-L118) 还会核对已有提交与当前执行身份。只拿一个 Worker 名字去重，会把前后两次执行混在一起。

这解释了为什么排障要分开读[三份记录](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/state-and-storage-layers.md#L9-L50)。Matrix 保存房间时间线。对象存储里有任务元数据、产物和投递记录。Controller 的资源层保存期望配置与状态。房间里能看到回复，只能证明这条回复出现过。要回答“C 到底该不该开工”，我得读任务图。

### AgentScope 从一次回复往外长

我可以直接构造 [Agent](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/agent/_agent.py#L137-L253)，传入模型、Toolkit、ReAct 配置和中间件。一次 `reply_stream` 把推理、行动和回复暴露为事件。要在调用工具前加确认、控制上下文压缩或改变模型调用策略，改动可以落在这次循环里。把同样的需求放到 AgentTeams，我得先确认具体 harness 提供哪个钩子，Controller 并不替它执行每一轮推理。

如果要把它做成产品，[create_app](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_app.py#L119-L140) 显式接收三个独立依赖。Storage 读写 Agent 和会话，MessageBus 负责跨会话送信，WorkspaceManager 决定工具在哪儿运行。可以用 [Redis 或 SQL 存储](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/storage/__init__.py)，搭配[进程内或 Redis 消息总线](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/message_bus/__init__.py)。把会话存进 SQL 后再横向扩容，仍要单独解决不同进程怎样唤醒对方。

因此，两边都出现了 Kubernetes、存储和消息系统，落点却不同。AgentTeams 把成员当作要持续管理的运行实体。AgentScope 允许我把一个会话、一条消息和一个工作区拆开配置。这个区别到了文件交接时最明显。

## 一次交接，三种完成条件

![A 完成后，AgentTeams 可以派发 C，TeamPipeline 把结果交还 Leader，TeamSay 把提示送入指定会话。](../../docs/figures/agentteams-agentscope-handoff-960x658.svg)

图 2　黑框标出这一跳可以查到的事实。我用 [AgentTeams 测试里现成的 A 和 C](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff_test.go#L125-L170) 追第一条路径，另外两条按各自的实现对照。三者没有跑同一个模型负载。

### 01　AgentTeams 支持跳过一次 Leader 往返

普通单团队需求用[主任务和执行任务](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/task-api-coordination.md#L1-L14)表达。主任务保存原始请求和计划，`depends_on` 控制执行顺序。测试给 C 的要求是独立验证 A。A 交完实现，C 的验证才刚开始。如果系统在这里替 Leader 写一个“已验收”，就提前回答了本来要交给 C 的问题。

[准入判断](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff.go#L43-L87) 先查任务是否属于仍在执行的计划。旧任务和需要显式人工审批的 `r1` 节点不走直交。符合条件且提交成功时，[SubmitTask](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_submit.go#L183-L211) 固定这一次提交，把节点标为 `completed`，写入 `task_handoff`，再把结果投影回主任务并触发就绪节点的派发。

我跑的 Go 测试又检查了三件事。C 的指派通知以 A 的 Worker 身份发出。主任务记下的是同一个 `submission_id`。恢复通知连续执行两次，C 的 `notifyTxn` 没变。这些断言覆盖了派发记录和重放，无法证明远端 Matrix 客户端已经收到消息，更不能证明 C 验证通过。

需要人工或 Leader 作决定时，[评审接口](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_review.go#L135-L159) 要核对具体的 `submissionId`。最后由 Leader 完成主任务。这里要区分节点交付、某次提交的评审和整个请求的最终交付。把三者汇总成一个成功率，会掩盖最值得排查的那一段。

### 02　TeamPipeline 把委派当成一次工具调用

在 [TeamPipeline](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_team_pipeline.py#L113-L150) 中，Leader 调用 `TeamAssign`，成员在自己的上下文里运行。Leader 收到最终回复，成员的中间工具轨迹留在成员侧。若想让 C 接着核查 A，Leader 要把 A 的结论或可读的产物位置带进下一次指派。这个 Pipeline 没有成员间的直接交接通道。

[调度器](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_team_pipeline.py#L303-L432) 按成员分组。不同成员同轮可并发，同一成员的多次调用依次执行，结果按调用顺序回填。把相互依赖的 A 和 C 一次性发给两个成员，即使输出排得整整齐齐，C 也可能先跑。**结果顺序不能充当执行依赖。**

还有一个容易漏掉的默认值。`reset_members=True` 在 Leader 这次回复结束后清空成员上下文。同一轮可以追问，下一轮若要引用 A 的上一次判断，就要主动保存它。需要的是反复执行和验证同一目标时，也可以直接看 [GoalPipeline](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_goal_pipeline.py#L65-L93)。

### 03　Agent Service 允许直接送信

[TeamSay](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_team_say.py#L221-L302) 先把成员名解析成 Agent 和会话，再把 `HintBlock` 写入收件箱并发出唤醒。定向发送只找目标，广播排除自己。[InboxMiddleware](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/middleware/_inbox_middleware.py#L1-L60) 在推理开始前取出提示，放进接收方的上下文。发送方拿到的是收件人数。

我会用它交换线索、询问进度。要把它用于必须验收的交付，我还会保存任务 ID、产物版本和接收方的明确决定。否则“已送达一人”既可能意味着对方还没开始推理，也可能意味着对方已经看过但不同意。

## 异构 harness 能协作到哪一步？

**能，但先分清换模型、换成员、换运行时三件事。** 两个 Agent 使用不同模型，仍可能共享同一套 Python 推理循环。两个 Worker 使用不同 harness，就连会话文件、工具事件和中断方式都可能不同。

| 选择层次 | AgentTeams | AgentScope 2.x |
| --- | --- | --- |
| 谁在协作 | Human、Manager、Leader、Worker。外部成员也有单独的角色约束。 | 本地 Agent、实时语音 RealtimeAgent、远端客户端 A2AAgent。三者接口能力不同。 |
| 谁执行循环 | 为受管成员选原生 harness，适配器接公共任务工具。 | 本地 Agent 执行 ReAct，应用可定制模型、工具和中间件。远端循环由对方服务负责。 |
| 怎么加入团队 | 注册 Worker，绑定团队身份、房间路由和任务工具。 | Pipeline 接受本地 Agent。服务可以创建成员或邀请已有 Agent。 |
| 怎么调用外部能力 | 成员可以调用 MCP 工具，也可以按策略委托编码 CLI。 | 工具用 Toolkit 或 MCP 接入。远程 Agent 可经 A2A 适配，仍要定义任务映射。 |

我把 AgentTeams 的[运行时校验](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/interface.go#L35-L80)和[镜像配置](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/helm/agentteams/values.yaml#L335-L365)放在一起看。Core 识别 QwenPaw、CoPaw、OpenClaw、Hermes、OpenHuman、DeepSeek Harness、Codex、Claude Code、OpenCode 和 Qoder 十个名字。这个集合只说明配置能通过名字检查。[OpenCode](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/development/opencode-harness.md#L1-L10) 标为候选，[Qoder](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/qoder-harness.md#L1-L11) 标为实验性。自主巡检函数也只列出其中六种。

因此，Codex 和 Claude Code 可以作为异构组合的候选。要让它们以独立成员协作，双方要分别实现[原生任务工具契约](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-integration-guide.md#L148-L175)。Leader 按节点委派，Worker 用 `begin` 接单，在指定工作区交付，再用 `submit` 登记结果。[下游拿到](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-integration-guide.md#L285-L300)的是任务与提交标识、简短结论、可验证的文件引用。它不需要解析上一家的完整对话。

只要调用一次 Claude Code，还有成本更低的[编码 CLI 委托](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/manager/agent/worker-skills/coding-cli/SKILL.md#L1-L23)。这种模式下任务责任仍在原成员。要把 Pi 或 CFuse 变成有独立身份、能领任务和恢复的 Worker，我在这个版本的内置名单里没找到对应项。可以评估[外部成员](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/plugins/teamharness/prompts/agent/remote-member.md)或新适配器，但要单独验证接单、文件交付和取消。

AgentScope 还有一道我实际碰到的类型边界。[A2AAgent](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/agent/_a2a_agent.py#L200-L216) 能调用远端，保存 `context_id` 和待续的 `task_id`。但 [TeamMember.agent](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_team_pipeline.py#L39-L49) 声明的是本地 `Agent`。我跳过构造函数，分别把两种类型的空实例交给同一个校验器。本地类型通过，远端类型报 `is_instance_of`。这一步没有发网络请求，验证的只是能否直接放进成员槽位。

我会让本地 Agent 用工具调用远端适配器，自己处理任务续接、取消和产物回传。[远程任务等待输入的测试](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/a2a_agent_test.py#L706-L765) 能验证 A2A 会话继续。它无法替我证明一个任意 CLI 已经支持 A2A，也没有验证 Codex 和 Claude Code 双向跑通。

## Cloud Sandbox 到底包住了什么？

![AgentTeams 的开源启动入口没有登记 sandbox 后端。AgentScope 先检查 workspace_id 对应的实例能否复用，再查找或创建远端沙箱。](../../docs/figures/agentteams-agentscope-sandbox-960x660.svg)

图 3　上面的竖杠表示注册到此为止，虚线框是仓库里另有实现的能力。下面的箭头表示一次工作区请求。两条路径里的 sandbox 连资源单位都不相同。

### 把一整个 Worker 放在哪里

AgentTeams 的开源入口在 embedded 模式下登记 Docker。集群内没有显式配置时，默认走 Kubernetes。[K8sBackend.Create](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/kubernetes.go#L222-L408) 为成员准备镜像并创建 Pod。此时被调度的是带着原生运行时的成员。一个 Worker 执行多次工具调用，不等于每次调用都会拿到一台新沙箱。

仓库里还有一条很完整的[沙箱创建路径](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/sandbox.go#L221-L248)。它准备 SandboxSet，把镜像和动态卷信息放进 SandboxClaim，再交给插件。只读到这里，我会把它列进可选后端。于是我用两种方式拿这个后端。

| 入口 | 保持不变的代码版本 | 观察结果 |
| --- | --- | --- |
| 直接构造 SandboxBackend，接入 fake 插件 | 192d1b82 | 创建路径通过，插件收到 SandboxClaim。 |
| 调用 buildWorkerBackends，指定 incluster 和 sandbox | 192d1b82 | 打印不支持的警告，注册后端数为 0。 |

两个测试同时通过。[第一个](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend/sandbox_test.go#L410-L447)回答给定一个实例，它能否组织出 claim。[第二个](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/app/app.go#L1034-L1063)回答用这份开源程序启动时，谁会把实例交给 Controller。因此我会按 Docker 或 Kubernetes 的部署方式估算 AgentTeams 成本。需要按任务分配云沙箱，必须另外核验提供方、接线方式和回收策略。

### 把工具放在哪里，文件又跟着谁走

AgentScope 提供的 [Workspace 实现](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/__init__.py) 包括本地目录、Docker、Bubblewrap、Apple Container、Kubernetes、E2B、Daytona 和 OpenSandbox。这里的隔离范围取决于具体后端和工具接线。以 OpenSandbox 为例，应用仍运行模型循环，走这个后端的命令通过 [commands.run](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_backend.py#L94-L154) 到远端执行。自己注册的任意 Python 函数不会因此自动搬进远端。

[OpenSandboxWorkspaceManager](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/workspace_manager/_opensandbox_workspace_manager.py#L53-L81) 默认按 Agent 分配工作区，具体 ID 由[隔离策略](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/workspace_manager/_base.py#L121-L186)或显式绑定决定。进入管理器后先按 `workspace_id` 加锁、查缓存并检查能否复用。未命中时，[远端查找](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L320-L403) 用元数据找到运行中或暂停的沙箱，分别连接或恢复。找不到就新建。

我把用户和 Agent 固定，只换会话、工作区和复用检查结果。测试保留真实的[缓存与淘汰逻辑](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/workspace_manager/_opensandbox_workspace_manager.py#L247-L330)，把远端构建函数换成返回带编号对象的替身。下面的编号从 0 开始，只代表进程里的对象。

| 会话 | 工作区 | 条件 | 返回对象 | 累计构建 |
| --- | --- | --- | --- | --- |
| s1 | w1 | 首次请求 | 0 | 1 |
| s2 | w1 | 复用检查通过 | 0 | 1 |
| s2 | w2 | 只换工作区 | 1 | 2 |
| s1 | w1 | 复用检查失败 | 2 | 3 |

第二行和第四行值得一起看。换了会话，拿到的还是原对象。回到原会话和原工作区，旧对象却已经不能用了。这组数据只证明管理器选择了哪条分支。重新构建时仍可能接回同一个远端实例，必须再查沙箱 ID 和文件内容才能判定数据是否保留。

正常关闭时，[OpenSandbox 尝试暂停](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L209-L227)。[K8sWorkspace](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_k8s/_k8s_workspace.py#L1-L25) 默认删除 Pod、保留 PVC。初始化失败还有单独的[清理规则](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/workspace_manager_opensandbox_test.py#L80-L192)，要区分刚创建的实例和原本就存在的实例。做成本估算时，我会分开记活跃计算、暂停保留和持久卷。只数在线 Agent 会漏掉后两项。

### 同一个团队里，一个文件路径有几种含义

这是我选型时最想先验证的一点。[AgentCreate](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_agent_create.py#L436-L451) 创建独立的 Worker 会话，却把 Leader 的工作区 ID 写进新会话。这样交接文件很方便，也意味着两个成员可能同时改写同一路径。想要隔离，就不能只数会话。

[AgentInvite](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_agent_invite.py#L346-L377) 则先查调用者名下该 Agent 的会话。[同一所有者的测试](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/service_team_tools_test.py#L1479-L1496)里，借来的会话不同，仍沿用被邀请者的工作区。[跨所有者的测试](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/service_team_tools_test.py#L1583-L1602)还专门确认没有借用对方的私有工作区。两个成员都收到了文件名，谁能打开它，取决于实际绑定。

跨 harness 或跨租户时，我会交付带版本的产物引用、摘要和读取权限，让接收方按自己的身份读取并核验。共享工作目录适合一起编辑，冻结产物适合独立复核。要是 C 复核时 A 仍能改写原文件，就连“验收的是哪一版”都答不上来。

## 如果运行到一半要换 harness

让两个不同的 Worker 同时工作，与让同一个 Worker 从 Codex 切到 Hermes，是两项验收。前者只需要约定交付物。后者还要回答旧进程是否停止、上一次副作用是否发生、谁有权继续提交。

AgentTeams 的[恢复契约](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-recovery-boundaries.md#L10-L32)保留 Worker 身份与任务 ID。目标 harness 读取公共配置、已完成步骤、剩余工作和产物。私有对话只是有条件复用的缓存。[配置代次、执行代次和投递租约](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/member-runtime-config-contract.md#L119-L132)各有职责。旧进程迟到的结果、同一通知重发和配置刷新，需要三种判断。

这里仍有未完成的工作。恢复文档明确提到，Matrix 的接收、已读证据和原生 SDK 游标还没有完全统一。把一种 harness 的会话文件拷给另一种，不能代替恢复测试。AgentScope 的 A2A 上下文也只描述与远端的对话关系。它不能替本地进程恢复一条已经执行到一半的外部命令。

## 我会怎样做技术选型

| 决定因素 | 优先看 AgentTeams 的条件 | 优先看 AgentScope 的条件 |
| --- | --- | --- |
| 产品入口 | 人从 Matrix 发起、追问并收取结果。 | 已有产品要嵌入流式对话、Web UI 或实时语音。 |
| 核心改动 | 变更成员、角色、派单和验收规则。 | 改变推理、记忆、工具调度和结构化输出。 |
| 执行边界 | 成员需要独立进程、镜像与原生工具。 | 希望多个会话由应用服务托管，按需把工具放到远端。 |
| 依赖顺序 | 下一步必须绑定前一步的确切交付。 | Leader 按回复临时决定下一步，或应用自己管理依赖。 |
| 并行度 | 按就绪节点、可用 Worker 和资源配额规划。 | 按同轮不同成员并行，另算服务进程、模型和工具容量。 |
| 文件语义 | 跨成员交付固定版本，保留可复核证据。 | 希望新成员在同一工作区内协同编辑。 |
| 失败恢复 | 要追查任务代次、检查点、投递和最终回告。 | 应用已掌握业务状态，主要恢复会话和工具工作区。 |
| 人工介入 | 在团队的审批、返工和整体验收处介入。 | 在一次工具调用前暂停，通过事件定位要恢复的成员。 |
| 平台投入 | 愿意运营 Controller、Matrix、对象存储和成员镜像。 | 希望先嵌入 SDK，产品变大后再接存储、消息总线与工作区。 |
| 云沙箱 | 已有成员容器编排能力，能单独验证沙箱接入。 | 现成 OpenSandbox、E2B 等环境要作为工具后端。 |

这张表里最容易被低估的是运维责任。用 AgentTeams，我要同时跟踪[模型授权](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/model-grant-enforcement.md#L7-L24)、[原生审批](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/runtime-approvals.md)和不同镜像的版本。用 AgentScope，我能直接修改[循环与中间件](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README.md#L122-L136)，也可以启用[会话和调度服务](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README.md#L179-L193)。如果业务需要可审计的跨进程交付，我仍得定义什么叫一次提交、一次验收和一次重试。

### 已有多套编码 harness 和云沙箱，我会怎么接

如果已有 Codex、Claude Code 和云沙箱，我会先决定谁拥有任务终态。需要有原生身份的长期成员互相交付时，我会先验证 AgentTeams 的两种角色组合。要把一个能力嵌进已有业务流程，特别是自己的应用已经负责任务调度时，我会先接 AgentScope 的工具和工作区。只需要跑一次命令，我会保留现有调度器。

**下面是我的组合方案，尚未做联调。** 让 AgentTeams 管跨成员的任务图。一个受管 Worker 通过适配器调用 AgentScope 服务。服务管理推理、工具和工作区，只返回候选产物。Worker 核对内容，按当前执行身份提交。外层负责最终验收和向原会话回告。

适配器需要保存两侧标识的映射。外层任务 ID 加执行代次定位一次执行，内层会话 ID 定位对话，工作区 ID 定位文件，产物版本定位交付字节。另给会产生副作用的操作一个跨重试稳定的业务键。请求超时时先查原操作；确认已经成功就补记结果，状态未知就停下来核对。外层取消后，迟到的产物仍可留作诊断，不能据此把任务改回成功。

## 我会怎样验收这套选型

我会先让候选 harness 交换 Leader 和 Worker 角色，按[上游交叉验收规则](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-integration-guide.md#L217-L234)分别做简单任务和带依赖的交付，再把下面四个断点逐个拉开。这是上线前的验证计划。

| 切断位置 | 恢复后要独立读回的证据 |
| --- | --- |
| A 已提交，C 尚未收到通知 | 检查冻结的提交 ID、C 的指派和通知事务。重放通知不能重复派单。 |
| 工具已写文件，回包丢失 | 按操作键查询结果并核对产物摘要，复用已完成结果。 |
| 同一 Worker 切换 harness，旧进程迟到 | 核对当前执行代次、已完成步骤和最终决定，确认旧结果没有覆盖新结果。 |
| 云工作区过期，只有会话记录还在 | 重新接入后按版本读取文件并校验内容。必须能分辨恢复、重建和文件遗失。 |

我这次实际跑了[三个 Go 检查](https://github.com/teavamc/engineering-notes/actions/runs/50797171195/job/156761871689)，包括直接交接、插件构造和开源注册入口。[另一组检查](https://github.com/teavamc/engineering-notes/actions/runs/50797171195/job/156761871124)包含 AgentTeams 的 4 个协议判定测试、AgentScope 的 31 个 Python 测试，以及成员类型和工作区复用两个探针。[复现脚本](https://github.com/teavamc/engineering-notes/blob/54810177ffeef6d7720d2565a4b6d33104170fdd/.github/workflows/research-harness.yml)固定了两个源码提交，保留了命令、断言和替身。依赖安装没有全量锁版。

这些检查没有连接真实的云沙箱、模型或 Matrix 集群，也没有测延迟、费用或模型任务成功率。AgentTeams 的[判定器测试](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/tests/task-protocol/test_protocol_verdict.py#L6-L37)就保留了一个很好的反例。业务答案可以是错的，交接协议仍然可以全部通过。

回到开头那条空评审记录。它让我愿意把“交付”和“判断交付物是否正确”写成两个独立步骤。如果明天只能留下一份排障证据，我想拿到的是 C 实际读取的那一版产物，以及谁依据什么接受了它。
