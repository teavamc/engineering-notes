# 读到一篇框架分析后，我怎么判断它还适不适用？

最值得回头核查的两个词是「验收」和「团队」。在早期 AgentTeams 材料里，验收可能是放开下一个节点的前提。在 AgentScope 里，一句“支持团队协作”至少要拆成成员委派、跨会话消息、标准流程三条路径来读。

[回到研究笔记](zh.md) · [固定版本的执行记录](https://github.com/teavamc/engineering-notes/actions/runs/50818237007)

## 两次改变判断的阅读

### 如果每一步都要 Leader 验收，为什么测试却要求评审记录为空？

[pi-workbench 的 HiClaw 协作分析](https://github.com/ZY-LI-F/pi-workbench/blob/343df9486cecebe31306c2cfcc620a6e9ad05879/docs/research/hiclaw-channel-manager-worker-audit-2026-07-18.md#L74-L96)引用了[旧版 DAG 操作说明](https://github.com/agentscope-ai/AgentTeams/blob/bdc4f640828d8ca3eb8db2cee53eebd875d827f5/manager/agent/team-leader-agent/skills/task-management/references/dag-tasks.md#L34-L70)。它的结论在引用的版本有依据。旧流程要求 Leader 拉取任务结果、核对交付标准并更新计划。

同样的问题放到本文版本，先读[直交条件](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff.go#L43-L55)，再看[原测试的末尾](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff_test.go#L306-L330)。计划内普通节点可以在交付后接着派发。显式人工审批节点有自己的路径。文章里画的 A 到 C 只取前一种情况。[返工用例](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff_test.go#L204-L304)又补足了另一个问题，旧的提交不会因为后续纠正而消失。

### 如果直接发消息没有验收，AgentScope 就没有验收吗？

[Nanzi 的 2.0.11 模块评估](https://github.com/RandyChen1985/nanzi-ai-agent-platform/blob/03d6e2984290d50fe98eb3219f3ed9d038e52e17/docs/md/agentscope_2.0.11_module_review.md#L596-L622)比较了 ChatBI 的依赖图和框架的标准流程。它提醒我在相同层次上做比较。真正要回答的是上一步被驳回后，谁保存意见，下一次从哪一步开始。

[上游服务测试](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/app_sop_service_test.py#L312-L346)把验收意见传回执行者。[恢复测试](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/sop_engine_test.py#L479-L502)暂停在评审阶段，恢复后执行者调用次数仍为一。[状态定义](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/sop/_state.py#L108-L128)同时提醒调用方，流程状态和执行者自己的记忆分开保存。这三条依据共同限定了正文的选型建议。

## 实践记录里值得借用的检查方法

| 公开材料 | 我借用了哪个问题 | 这份材料不能单独证明什么 |
| --- | --- | --- |
| [AgentTeams 仓库里的 HiClaw 架构文](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/blog/zh-cn/agentteams-k8s-native-multi-agent-collaboration.zh-CN.md#L11-L30) | 让成员保持运行和决定成员间如何交接，各归谁管？ | 今天每一个后端是否已经接到开源启动入口。 |
| [RepoMesh 的部署复盘及后续更正](https://github.com/LBP97541135/GOAI-infra-repomesh/blob/d8b76305a6fcd1c1fa1168265bdb1741e976124b/docs/agentteams-worker-failure-review-20260830.md#L236-L263) | 重建之后，进程、身份和端到端消息是否分别通过验证？ | 其他版本和部署环境也会遇到相同问题。 |
| [OrgRebase 的 Element 观察说明](https://github.com/bingjiezhu/OrgRebase/blob/ef0785041b68bef13b4f5e0227c0e6d5f969046f/orgrebase/docs/MATRIX-OBSERVATION.md#L1-L17) | 看到房间快照的账号和实际接单的 Worker 是谁？ | 只凭观察消息就能判断执行端已经完成。 |
| [Socratopia 的 2.0.10 迁移记录](https://github.com/caoronglin/Socratopia-agentscope/blob/1b8449bc51956d6ae446d297b207e8887fcd150b/docs/AGENTSCOPE_ONLY.md#L8-L14) | 每次重新创建 Agent 时，哪些课堂事实必须留在应用？ | 所有业务都适合短会话，也无法据此比较吞吐量。 |
| [Nanzi 的升级评估](https://github.com/RandyChen1985/nanzi-ai-agent-platform/blob/03d6e2984290d50fe98eb3219f3ed9d038e52e17/docs/md/agentscope_2.0.11_upgrade_assessment.md#L191-L207) | 已有并行委派以后，Leader 自主规划还有多少增量价值？ | 任何团队升级都可以跳过自己的回归测试。 |

## 版本与实验范围

还看了 [AgentScope Java 2.0 的 Harness 讲解](https://github.com/agentscope-ai/agentscope-java/blob/33f73b7b5f6c6952e62b879da2e07800164ddb90/docs/v2.0.5/zh/blogs/agentscope-v2-explained.md#L17-L54)。同一个项目名下的 SDK 不能混用接口结论。本文 AgentScope 侧用的是 Python，SOP 的代码、存档和服务测试都从同一提交读取。

以上是 GitHub 上可核读的公开技术文章、迁移说明和复盘。文中引用的项目实践由各自作者报告，我没有重跑他们的整套部署。本文另行运行的用例见[复现命令](https://github.com/teavamc/engineering-notes/blob/bbe9af5fd6276e256a8d9340c273b156b9f013a9/.github/workflows/trace-stage-boundaries.yml)和[三个探针](lab/)。
