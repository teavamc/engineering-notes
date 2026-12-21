# Worker 交卷后，谁叫醒下一个？AgentTeams 与 AgentScope 的架构取舍

我让 AgentScope 给一个空闲的 Worker 发消息，在消息写进 Redis 之后、唤醒 Worker 之前抛了一个异常。发送工具报错了。我把同一句话再发一遍，收件箱里有了两份，唤醒队列里只有一条记录。

我在 AgentTeams 里也切断了一次交接。A 交了实现，C 负责复核。我让主任务暂时记不下 A 的提交。A 已完成，C 却一直等着。恢复写入后，我没有让 A 重做。Controller 扫描一次，C 就拿到了指派。

**模型已经做完的事，系统凭什么知道不用再做？** 这是我给两套架构出的同一道题。AgentTeams 可以沿着任务图找回一次提交。AgentScope 允许我把协作写成工具调用、会话消息，或接到自己的工作流里。选哪条路，决定了第二天排障时能查到什么，也决定了哪些记录得由我自己保存。

我固定了 [AgentTeams 192d1b82](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/README.md) 和 [Python AgentScope d1ad690f](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README.md)，后者标为 [2.0.14dev](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/_version.py)。另查了 [AgentTeams v1.3.0 的启动代码](https://github.com/agentscope-ai/AgentTeams/blob/v1.3.0/agentteams-controller/internal/app/app.go) 和 [AgentScope v2.0.13 的 A2A 类型](https://github.com/agentscope-ai/agentscope/blob/v2.0.13/src/agentscope/agent/_a2a_agent.py)，这两个关键边界在对应发布标签也能看到。下文的实验跑在固定提交上，范围限于这两套开源实现和锁定版本的适配器。

## 先把两套架构放在同一张纸上

读 AgentTeams 仓库里仍沿用 HiClaw 名字的[架构文章](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/blog/zh-cn/agentteams-k8s-native-multi-agent-collaboration.zh-CN.md#L11-L30)，我喜欢它把两件事拆开问。谁让一个 Worker 一直活着？谁规定它能接谁的活？沿着这个思路，我还要加第三问。谁能判定这一次工作已经完成？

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

## 一次交接，四种完成条件

![AgentTeams 扫描后补齐主任务记录。AgentScope 中断唤醒后，整条重发和只补唤醒留下不同的收件数。](../../docs/figures/agentteams-agentscope-handoff-960x658.svg)

图 2　上半图沿时间向下读。下半图的最后两行从同一个失败点分别重试。两组实验各跑三遍，读数一致。前者观察任务状态，后者数队列条目，两者都没有启动下游模型。

### 01　AgentTeams 支持跳过一次 Leader 往返

[一份早期协作分析](https://github.com/ZY-LI-F/pi-workbench/blob/343df9486cecebe31306c2cfcc620a6e9ad05879/docs/research/hiclaw-channel-manager-worker-audit-2026-07-18.md#L74-L96)写道，Worker 报告成功后，Leader 验收并勾掉节点，依赖才满足。我点进它引用的[旧版任务规则](https://github.com/agentscope-ai/AgentTeams/blob/bdc4f640828d8ca3eb8db2cee53eebd875d827f5/manager/agent/team-leader-agent/skills/task-management/references/dag-tasks.md#L34-L70)，确实要求 Leader 拉取结果、核对交付标准，再查就绪节点。把这套解释直接套到[现在的恢复测试](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff_test.go#L306-L330)上，会得到相反的预测。测试明确要求完成交接后 A 没有评审记录。

普通单团队需求用[主任务和执行任务](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/task-api-coordination.md#L1-L14)表达。主任务保存原始请求和计划，`depends_on` 控制执行顺序。测试给 C 的要求是独立验证 A。A 交完实现，C 的验证才刚开始。如果系统在这里替 Leader 写一个“已验收”，就提前回答了本来要交给 C 的问题。

[准入判断](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff.go#L43-L87) 先查任务是否属于仍在执行的计划。旧任务和需要显式人工审批的 `r1` 节点不走直交。符合条件且提交成功时，[SubmitTask](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_submit.go#L183-L211) 固定这一次提交，把节点标为 `completed`，写入 `task_handoff`，再把结果投影回主任务并触发就绪节点的派发。

我在[原来的测试夹具上加了四次读回](https://github.com/teavamc/engineering-notes/blob/748d259e9925738008bdf17f2d4fdfca2c37e6cf/_preview/agentteams-agentscope-harness/lab/projection_test.go)。故障只拦截主任务记录提交的那次条件写。第一次，A 的 `task_handoff` 已经存在，`task_review` 是空的，主任务里还查不到同一份提交，C 的状态是 `planned`。第二次，我只解除写入故障，三个对象都没变。

这时返回给 A 的[响应结构](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff.go#L58-L87)很重要。即使 HTTP 是 200，`mainProjection` 和 `dispatchStatus` 也可以同时是 `pending`。客户端如果只看状态码，就会把“交卷成功”显示成“复核已开始”。

第三次读之前，我执行了[通知恢复扫描](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_notifications.go#L222-L244)。它从子任务取出已经保存的交接，把提交 ID 补到主任务。派发前还要[逐一读回依赖](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_plan_dispatch.go#L131-L191)，检查它们确实属于这个主任务、已经完成且仍在计划内。C 这才变成 `assigned`。第四次再扫描，C 的 `notifyTxn` 与第三次相同。

还有个容易看错的字段。C 在等待时就有通知事务值。仅凭它非空，推不出 C 已接单。要判断是否已派发，我会同时看主任务引用的提交、C 的状态和对应的指派通知。要判断 C 是否读过代码，还得去接收端找证据。

**如果复核发现标题写错了呢？** 我又跑了[上游的返工测试](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff_test.go#L204-L304)。这里多了一个测试员。最初的链路是实现、复核、测试。Leader 针对复核那次提交发起返工，新的修正任务做完后，测试员仍在等待。第二次独立复核提交后，测试员才获派，依赖里同时包括修正任务和新复核。

旧实现仍标为完成，旧复核保留原提交 ID 并进入返工状态。重放驳回请求也能成功。这里保留下来的历史可以回答一个具体问题。测试员拿到的是修正后的实现和对它的判断，还是旧实现和一句新的“通过”？

### 02　AgentScope SOP 把验收放进步骤里

我起初拿群聊和任务图对比，漏掉了最接近的一条路径。[Nanzi 平台的模块评估](https://github.com/RandyChen1985/nanzi-ai-agent-platform/blob/03d6e2984290d50fe98eb3219f3ed9d038e52e17/docs/md/agentscope_2.0.11_module_review.md#L596-L622)把自己的 ChatBI 依赖图和 AgentScope 的 SOP 放在一起比，另把请求处理流水线和成员委派分开。这让我回去跑了 Python 版的[实验性流程引擎](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README_zh.md#L75-L79)。

[引擎按顺序处理步骤](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/sop/_engine.py#L109-L184)。第一步拿原始输入，下一步拿前一步提交的交接内容。想让测试员同时看到补丁和复核结论，需要在交接内容里带上补丁版本或引用。引擎不会沿着两条依赖边去取两份输入，也不会自动把上一步的目录和对话一起交过去。

我最喜欢的[驳回用例](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/app_sop_service_test.py#L312-L346)写的是一艘漏水的船。执行者交了船体，复核者指出第三块板漏水。下一次执行的输入带着这条意见。修好再交，复核通过。同一步留下两次判定。换成[人工复核](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/app_sop_service_test.py#L421-L466)，流程停在等待状态，人写入判定后才继续。

如果停在复核中途，[恢复测试](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/sop_engine_test.py#L479-L502)里执行者只被调用一次，复核者被调用两次。[另一个测试](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/sop_engine_test.py#L524-L564)把流程状态转成 JSON，用新建的执行者和复核者恢复原运行 ID。这也划清了[存档范围](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/sop/_state.py#L108-L128)。流程记住走到了哪一步，有状态的执行者仍要另存自己的上下文。

**同样是返工，AgentTeams 的例子改写了后续依赖，SOP 的例子在同一步追加判定。** 如果流程一直是填写、审核、归档，我会先试 SOP。若两队并行修复，测试必须等两份版本各自通过独立复核，我会把汇合条件显式写进任务图。

### 03　TeamPipeline 把委派当成一次工具调用

在 [TeamPipeline](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_team_pipeline.py#L113-L150) 中，Leader 调用 `TeamAssign`，成员在自己的上下文里运行。Leader 收到最终回复，成员的中间工具轨迹留在成员侧。若想让 C 接着核查 A，Leader 要把 A 的结论或可读的产物位置带进下一次指派。这个 Pipeline 没有成员间的直接交接通道。

[调度器](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_team_pipeline.py#L303-L432) 按成员分组。不同成员同轮可并发，同一成员的多次调用依次执行，结果按调用顺序回填。把相互依赖的 A 和 C 一次性发给两个成员，即使输出排得整整齐齐，C 也可能先跑。**结果顺序不能充当执行依赖。**

还有一个容易漏掉的默认值。`reset_members=True` 在 Leader 这次回复结束后清空成员上下文。同一轮可以追问，下一轮若要引用 A 的上一次判断，就要主动保存它。需要的是反复执行和验证同一目标时，也可以直接看 [GoalPipeline](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline/_goal_pipeline.py#L65-L93)。

### 04　Agent Service 允许直接送信

AgentScope 的服务层还提供了[直接送信工具](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_team_say.py#L280-L307)。它逐个遍历接收方。正常返回时给出收件人数，途中遇到异常则返回错误。接收端的[收件箱中间件](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/middleware/_inbox_middleware.py#L1-L60)在推理前把提示放进上下文。于是我想知道，发送工具报错时，还有多少工作已经发生？

我把[服务测试里的消息总线](https://github.com/teavamc/engineering-notes/blob/748d259e9925738008bdf17f2d4fdfca2c37e6cf/_preview/agentteams-agentscope-harness/lab/note_trace.py)接到独立 Redis 进程。每个用例有自己的数据库，读数用[非破坏性读取](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/message_bus/_redis_message_bus.py#L499-L517)，没有后台 Worker 取走消息。空闲时发一次，收件箱和唤醒队列各有一条。预先登记一个消费者再发，收件箱一条，唤醒零条。这里我只登记消费者，没有启动实际推理。

再换一个空闲会话。我让 `enqueue_run_trigger` 在入口抛异常。读数也是一条收件、零条唤醒。区别藏在[发送端的锁](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_bus_ops.py#L1770-L1811)里。写入收件箱和查询消费者登记共用一把锁。发现有人在处理，生产者可以收工。没人处理，生产者要在释放锁后再发唤醒。异常就发生在后一条路上。

**为什么不在每次写入时都唤醒？** 考虑消费者正要退出的那一刻。我把[退出检查](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_bus_ops.py#L1814-L1865)放到发信之后，检查返回真，当前消费者应再处理一轮。把检查移到发信之前，空箱让它释放登记，随后生产者补上一条唤醒。两种顺序下，都有一方负责下一步。这里测的是两种先后顺序，没模拟进程猝死。

检查还有个意外的结果。它把消息取出再放回。我比较了前后的 Redis Stream 条目，内容相同，条目 ID 变了。用这个 ID 给业务操作去重，即使发送者只发一次，也可能把同一请求认成两次。

回到失败的那条消息。我从相同故障分别重试。重发整条消息留下两条收件、一条唤醒。只调用唤醒函数则各留一条。把同样的故障移到广播的第二位接收者，两人各有一条收件，总共一条唤醒。整轮重发后，两个收件箱各有两条，唤醒累计三条。**一次工具报错，无法告诉调用方应该重试哪位接收者。**

补唤醒是实验对照。线上还要考虑消费租约变化、会话已换代，以及别的进程正在恢复。两份消息也不等于执行了两次。我会把“帮我看一下进度”直接发出去。对于“请发布这个版本”，我会先按接收者登记发布请求，再发提示，并要求执行方凭请求记录决定能否发布。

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

### 适配器究竟要替两种运行时翻译什么？

我取了 AgentTeams 在这个提交锁定的两个子模块。先看 [Hermes 如何接单](https://github.com/agentteams-group/agentteams-harness-hermes/blob/ac50686c89c630f11f8f135d7e7c7e22501e3930/src/hermes_matrix/public_tasks.py#L153-L211)。执行时，它把任务回执指定的输出目录绑定到原生终端的任务 ID。任务结束后恢复原来的工作目录。它还会临时关掉回合结束后的自动评审，防止后台评审继续使用已经交卷的任务租约。

[上下文测试](https://github.com/agentteams-group/agentteams-harness-hermes/blob/ac50686c89c630f11f8f135d7e7c7e22501e3930/tests/test_public_tasks.py#L69-L112)给了我一个很好的例子。输入里有文件路径和整份内容预览。模型提示保留了路径，去掉了预览，原来的输入对象仍保留全文。于是下一位成员想核实某个字段，就得主动去读交付文件。文件读取权限和版本直接决定了它能验证什么。

再看 [DeepSeek Harness 的恢复入口](https://github.com/agentteams-group/agentteams-harness-deepseek/blob/3db5fc6de3a841062856e123fecef27be3c658ee/scripts/matrix_bridge.py#L815-L847)。它检查执行状态、运行时、实例和进程。已经保存结果、还欠一次投递时，先补发再读任务。任务已经提交或完成，就跳过模型。需要继续推理时，才检查执行代次、检查点摘要和原生会话缓存。

我跑的[恢复用例](https://github.com/agentteams-group/agentteams-harness-deepseek/blob/3db5fc6de3a841062856e123fecef27be3c658ee/tests/test_task_recovery.py#L129-L189)把缓存的运行时换成 Codex，又分别改了摘要、过期时间和检查点。四种改动都不再复用旧会话。另一个用例让已保存的报告欠一次投递，发送接口收到了报告，模型执行入口调用了零次。[两组适配器测试](https://github.com/teavamc/engineering-notes/actions/runs/50817405142/job/156830872867)各通过四项。它们分别验证接单和恢复行为，尚未让两个真实模型在同一个 Matrix 房间接力。

### 远端 Agent 能直接加入本地团队吗？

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

[RepoMesh 的部署复盘](https://github.com/LBP97541135/GOAI-infra-repomesh/blob/d8b76305a6fcd1c1fa1168265bdb1741e976124b/docs/agentteams-worker-failure-review-20260830.md#L236-L263)把 Worker 恢复验收分成了很具体的几步。重建后先看资源状态，再让 Manager 发一条消息，等 Worker 回复，最后重建容器再核对身份是否延续。这份记录涉及当时的本地镜像。我的部署验收还会多加一步，在重建前交一份文件，重建后让下游按原版本读回。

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

我接着绕过本地缓存，用[第二个探针](https://github.com/teavamc/engineering-notes/blob/748d259e9925738008bdf17f2d4fdfca2c37e6cf/_preview/agentteams-agentscope-harness/lab/workspace_trace.py)固定工作区为 `w1`。这次保留工作区的查找、连接和续租逻辑，只替换云厂商 SDK 的远程操作。只返回运行中的 a，框架连接 a。再给它一个创建时间更晚、已经暂停的 b，它恢复 b。匹配列表为空，它才创建新实例。

[选择规则](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L320-L400)按创建时间倒序排列。假设 A 把文件写到 a，C 重新连接时读到了 b，二者可能拥有同一个工作区名。为了证明读到同一份文件，我需要记下实际实例 ID 和文件摘要。这个实验只测选择分支，没在真实云盘上写文件。

再让 a 在连接成功后[立即续租](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L182-L207)。模拟 503，句柄保留，后续使用时提前重试。模拟 404，[续租逻辑](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L244-L291)判定租约丢失，这次初始化中止。我没有观察到它在同一次调用里创建一个空实例接着跑。这也是为什么要分开处理“查无实例”和“刚连上的实例消失了”。

正常关闭时，[OpenSandbox 尝试暂停](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py#L209-L227)。[K8sWorkspace](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_k8s/_k8s_workspace.py#L1-L25) 默认删除 Pod、保留 PVC。初始化失败还有单独的[清理规则](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/workspace_manager_opensandbox_test.py#L80-L192)，要区分刚创建的实例和原本就存在的实例。做成本估算时，我会分开记活跃计算、暂停保留和持久卷。只数在线 Agent 会漏掉后两项。

### 同一个团队里，一个文件路径有几种含义

这是我选型时最想先验证的一点。[AgentCreate](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_agent_create.py#L436-L451) 创建独立的 Worker 会话，却把 Leader 的工作区 ID 写进新会话。这样交接文件很方便，也意味着两个成员可能同时改写同一路径。想要隔离，就不能只数会话。

[AgentInvite](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_tool/_agent_invite.py#L346-L377) 则先查调用者名下该 Agent 的会话。[同一所有者的测试](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/service_team_tools_test.py#L1479-L1496)里，借来的会话不同，仍沿用被邀请者的工作区。[跨所有者的测试](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/service_team_tools_test.py#L1583-L1602)还专门确认没有借用对方的私有工作区。两个成员都收到了文件名，谁能打开它，取决于实际绑定。

跨 harness 或跨租户时，我会交付带版本的产物引用、摘要和读取权限，让接收方按自己的身份读取并核验。共享工作目录适合一起编辑，冻结产物适合独立复核。要是 C 复核时 A 仍能改写原文件，就连“验收的是哪一版”都答不上来。

## 如果运行到一半要换 harness

把两个任务分别交给 Codex 和 Hermes，要验证两个成员的身份、路由、任务权限和产物读取。让同一个 Worker 执行到一半从 Codex 切到 Hermes，还得判定旧进程是否停止、最后一次写入是否发生、谁有权提交。

AgentTeams 的[恢复契约](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-recovery-boundaries.md#L10-L32)保留 Worker 身份与任务 ID。目标 harness 读取公共配置、已完成步骤、剩余工作和产物。私有对话只是有条件复用的缓存。[配置代次、执行代次和投递租约](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/member-runtime-config-contract.md#L119-L132)各有职责。旧进程迟到的结果、同一通知重发和配置刷新，需要三种判断。

这里仍有未完成的工作。恢复文档明确提到，Matrix 的接收、已读证据和原生 SDK 游标还没有完全统一。把一种 harness 的会话文件拷给另一种，不能代替恢复测试。AgentScope 的 A2A 上下文也只描述与远端的对话关系。它不能替本地进程恢复一条已经执行到一半的外部命令。

## 我会怎样做技术选型

[Socratopia 的迁移记录](https://github.com/caoronglin/Socratopia-agentscope/blob/1b8449bc51956d6ae446d297b207e8887fcd150b/docs/AGENTSCOPE_ONLY.md#L8-L14)描述了一种我会优先考虑的分工。每次推理新建一个有边界的 Agent，课程事实留在 SQLite 和 Markdown 里。模型可以参与讨论，评分和归档仍由应用决定。[Nanzi 的升级评估](https://github.com/RandyChen1985/nanzi-ai-agent-platform/blob/03d6e2984290d50fe98eb3219f3ed9d038e52e17/docs/md/agentscope_2.0.11_upgrade_assessment.md#L191-L207)也先盘点已有的并行委派，再问是否真的需要让 Leader 动态规划。这两份记录给了我一个更具体的选型起点。先列出哪些决定已经有系统负责。

| 决定因素 | 优先看 AgentTeams 的条件 | 优先看 AgentScope 的条件 |
| --- | --- | --- |
| 产品入口 | 人从 Matrix 发起、追问并收取结果。 | 已有产品要嵌入流式对话、Web UI 或实时语音。 |
| 核心改动 | 变更成员、角色、派单和验收规则。 | 改变推理、记忆、工具调度和结构化输出。 |
| 执行边界 | 成员需要独立进程、镜像与原生工具。 | 希望多个会话由应用服务托管，按需把工具放到远端。 |
| 依赖顺序 | 下一步必须绑定前一步的确切交付。 | 依次交接用 SOP，临时委派由 Leader 决定。 |
| 并行度 | 按就绪节点、可用 Worker 和资源配额规划。 | 按同轮不同成员并行，另算服务进程、模型和工具容量。 |
| 文件语义 | 跨成员交付固定版本，保留可复核证据。 | 希望新成员在同一工作区内协同编辑。 |
| 失败恢复 | 要追查任务代次、检查点、投递和最终回告。 | 分别恢复 SOP 步骤、执行者上下文和工作区。 |
| 人工介入 | 在团队的审批、返工和整体验收处介入。 | 在工具调用前暂停，或等待人给 SOP 步骤下判定。 |
| 平台投入 | 愿意运营 Controller、Matrix、对象存储和成员镜像。 | 希望先嵌入 SDK，产品变大后再接存储、消息总线与工作区。 |
| 云沙箱 | 已有成员容器编排能力，能单独验证沙箱接入。 | 现成 OpenSandbox、E2B 等环境要作为工具后端。 |

这张表里最容易被低估的是运维责任。用 AgentTeams，我要同时跟踪[模型授权](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/model-grant-enforcement.md#L7-L24)、[原生审批](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/runtime-approvals.md)和不同镜像的版本。用 AgentScope，我能直接修改[循环与中间件](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README.md#L122-L136)，也可以启用[会话和调度服务](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/README.md#L179-L193)。如果业务需要可审计的跨进程交付，我仍得定义什么叫一次提交、一次验收和一次重试。

### 已有多套编码 harness 和云沙箱，我会怎么接

拿一条真实工程里常见的需求来推演。Codex 改接口，Claude Code 独立检查兼容性，云沙箱跑回归，只有通过复核的代码能发布。我的第一问是，谁有资格把这次变更标成可发布？

如果 GitHub 和 CI 已经管住了合并条件，我会保留它们的决定权。AgentScope 负责调工具、读测试输出，固定的复核步骤可以交给 SOP。两种编码 CLI 可以通过受控工具接入，调用方负责捕捉退出码和补丁版本。这里不需要为了两个命令再运营一整套成员体系。

如果需求从房间里进来，开发和复核各有长期身份，能被追问、返工或替换，任务还要并行分拆再汇合，我会先验证 AgentTeams。验收时我会让评审记录绑定提交版本，把回归结果也绑定到同一个版本。补丁变了，旧的通过记录就失去放行资格。

**下面是我的组合方案，尚未做联调。** 让 AgentTeams 管跨成员的任务图。一个受管 Worker 通过适配器调用 AgentScope 服务。服务管理推理、工具和工作区，只返回候选产物。Worker 核对内容，按当前执行身份提交。外层负责最终验收和向原会话回告。

具体做法是给每个待执行操作存一行记录。用仓库、提交版本、检查项和执行目标共同标识一次检查。用执行代次约束谁可以写回结果。代次变化时仍能查到原操作，旧进程却不能覆盖接班人的结论。工作区 ID 和会话 ID 只作定位，另存实际读取的产物摘要。

以发布请求超时为例。我会先拿原操作键查发布端，确认成功就补记结果。如果发布端既不能按键查询也不支持幂等提交，就停下来人工核对。给消息总线多加几次重试，无法补出发布端没有保存的证据。

## 我会怎样验收这套选型

[OrgRebase 的联调说明](https://github.com/bingjiezhu/OrgRebase/blob/ef0785041b68bef13b4f5e0227c0e6d5f969046f/orgrebase/docs/MATRIX-OBSERVATION.md#L1-L17)把“Element 里看得到”和“Worker 从房间里接单”明确分开。它用服务账号发布已验证的快照，再读回消息。这个检查能证明观察端看到了什么。要证明执行端也对，我会再做下面四组演练。

我会先让候选 harness 交换 Leader 和 Worker 角色，按[上游交叉验收规则](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/design/harness-integration-guide.md#L217-L234)分别做简单任务和带依赖的交付，再把下面四个断点逐个拉开。这是上线前的验证计划。

| 切断位置 | 恢复后要独立读回的证据 |
| --- | --- |
| A 已提交，C 尚未收到通知 | 检查冻结的提交 ID、C 的指派和通知事务。重放通知不能重复派单。 |
| 工具已写文件，回包丢失 | 按操作键查询结果并核对产物摘要，复用已完成结果。 |
| 同一 Worker 切换 harness，旧进程迟到 | 核对当前执行代次、已完成步骤和最终决定，确认旧结果没有覆盖新结果。 |
| 云工作区过期，只有会话记录还在 | 重新接入后按版本读取文件并校验内容。必须能分辨恢复、重建和文件遗失。 |

[本轮实验记录](https://github.com/teavamc/engineering-notes/actions/runs/50818237007)包含三轮 AgentTeams 故障恢复、三轮各七个 Redis 用例、三轮各五个 OpenSandbox 选路用例，以及八个适配器测试和 38 个 SOP 测试。[复现命令](https://github.com/teavamc/engineering-notes/blob/bbe9af5fd6276e256a8d9340c273b156b9f013a9/.github/workflows/trace-stage-boundaries.yml)列出了固定版本、测试名和所需依赖。Go 用内存对象存储。Redis 是真实进程，未打开磁盘持久化。云端调用、原生模型和外部消息服务使用替身或未启动。

此前的基线包含[三个 Go 检查](https://github.com/teavamc/engineering-notes/actions/runs/50797171195/job/156761871689)，包括直接交接、插件构造和开源注册入口。[另一组检查](https://github.com/teavamc/engineering-notes/actions/runs/50797171195/job/156761871124)包含 AgentTeams 的 4 个协议判定测试、AgentScope 的 31 个 Python 测试，以及成员类型和工作区复用两个探针。[复现脚本](https://github.com/teavamc/engineering-notes/blob/54810177ffeef6d7720d2565a4b6d33104170fdd/.github/workflows/research-harness.yml)固定了两个源码提交，保留了命令、断言和替身。依赖安装没有全量锁版。

这些检查没有连接真实的云沙箱、模型或 Matrix 集群，也没有测延迟、费用或模型任务成功率。AgentTeams 的[判定器测试](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/tests/task-protocol/test_protocol_verdict.py#L6-L37)就保留了一个很好的反例。业务答案可以是错的，交接协议仍然可以全部通过。

再回到最初那条报错的消息。收件箱里有两份，发布系统里应该有几个版本？我希望这个答案能从审核过的提交和发布回执里直接读出来。选框架前，我会让候选方案当场演示一次这样的恢复。
