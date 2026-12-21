# 参考资料与版本差异

[研究笔记](zh.md) · [实验记录](https://github.com/teavamc/engineering-notes/actions/runs/50818237007) · [复现命令](https://github.com/teavamc/engineering-notes/blob/bbe9af5fd6276e256a8d9340c273b156b9f013a9/.github/workflows/trace-stage-boundaries.yml)

## 从官方全景图读起

1. [AgentScope 2.0 全景图](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/assets/images/agentscope.png)。先看粉色应用区中的 AgentTeams 和 QwenPaw，再看蓝色的 AgentScope 框架。两者在同一张图上，但要分别判断应用与框架的扩展接口。图中列出的外部模型、数据库与云沙箱是生态选项，不能据此推断默认安装了哪些后端。
2. [AgentTeams 中文架构说明](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/zh-cn/design/architecture.md#组件关系)。逻辑视图画出参与方与服务关系。紧接着的部署图说明为什么本地进程和 Kubernetes 工作负载的数量不同。[运行时模型](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/zh-cn/design/architecture.md#运行时模型)列出成员角色对应的运行时选项。
3. [AgentScope 2.0.13 中文总览](https://github.com/agentscope-ai/docs/blob/aa454589c0ec2e378ce1ba0c3ad7ff1810cb8ff7/zh/versions/2.0.13/index.mdx) 与[服务架构](https://github.com/agentscope-ai/docs/blob/aa454589c0ec2e378ce1ba0c3ad7ff1810cb8ff7/zh/versions/2.0.13/deploy/agent-service.mdx#资源模型)。前者列出能力入口，后者只展开智能体服务。图中一个 Agent 可以对应多个 Session，每个 Session 绑定工作区并拥有消息记录。文中源码固定在 [2.0.14dev](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/_version.py)，包数量按这份代码统计。
4. [源码对照表](modules.md)。从官方图中的一个职责找到维护入口，再核对本文的测试适用了哪些条件。

[pi-workbench 的角色分析](https://github.com/ZY-LI-F/pi-workbench/blob/343df9486cecebe31306c2cfcc620a6e9ad05879/docs/research/hiclaw-channel-manager-worker-audit-2026-07-18.md#L30-L52)有助于区分 Manager 和团队内部的 Leader。[AgentScope Visual Guide 的架构讲解](https://github.com/verdenmax/agentscope-visual-guide/blob/61c81478c1de74f9f23f4e149b4f5cb93c9890b2/lessons/02-architecture.html)展示了按职责阅读代码的方式。这两份资料只用来辅助阅读，版本相关的判断以本文锁定的代码为准。

## AgentTeams 的验收规则

[pi-workbench 的 HiClaw 协作分析](https://github.com/ZY-LI-F/pi-workbench/blob/343df9486cecebe31306c2cfcc620a6e9ad05879/docs/research/hiclaw-channel-manager-worker-audit-2026-07-18.md#L74-L96)引用了[旧版 DAG 操作说明](https://github.com/agentscope-ai/AgentTeams/blob/bdc4f640828d8ca3eb8db2cee53eebd875d827f5/manager/agent/team-leader-agent/skills/task-management/references/dag-tasks.md#L34-L70)。该版本要求 Leader 拉取任务结果、核对交付标准并更新计划。

本文分析的版本允许符合[直接交接条件](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff.go#L43-L55)的普通节点在提交后触发下游分派。[恢复测试](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff_test.go#L306-L330)明确检查了实现节点没有评审记录。[返工测试](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server/task_handoff_test.go#L204-L304)则验证修订后下游任务的依赖如何变化。显式人工审批和最终验收仍是单独的决策。

## AgentScope 的流程状态

[Nanzi 的 2.0.11 模块评估](https://github.com/RandyChen1985/nanzi-ai-agent-platform/blob/03d6e2984290d50fe98eb3219f3ed9d038e52e17/docs/md/agentscope_2.0.11_module_review.md#L596-L622)将 ChatBI 的任务依赖图与 AgentScope SOP 对照。本文进一步核查了 Python 实现的三处行为。

- [驳回与重试](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/app_sop_service_test.py#L312-L346)将复核意见传回执行者，保留同一步骤的多次判定。
- [暂停与恢复](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/tests/sop_engine_test.py#L479-L502)允许复核者继续工作，无需重新调用执行者。
- [流程状态定义](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/sop/_state.py#L108-L128)区分步骤记录与执行者自己的会话状态。

[AgentScope Java 2.0 的 Harness 设计](https://github.com/agentscope-ai/agentscope-java/blob/33f73b7b5f6c6952e62b879da2e07800164ddb90/docs/v2.0.5/zh/blogs/agentscope-v2-explained.md#L17-L54)提供了另一种 SDK 的架构背景。本文的接口和测试结论仅适用于注明版本的 Python 实现。

## 公开项目实践

| 资料 | 与本文相关的设计决策 |
| --- | --- |
| [HiClaw 架构说明](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/blog/zh-cn/agentteams-k8s-native-multi-agent-collaboration.zh-CN.md#L11-L30) | 分别管理成员的生命周期和成员之间的协作关系。 |
| [RepoMesh 部署复盘](https://github.com/LBP97541135/GOAI-infra-repomesh/blob/d8b76305a6fcd1c1fa1168265bdb1741e976124b/docs/agentteams-worker-failure-review-20260830.md#L236-L263) | 容器重建后，分别验证进程状态、身份连续性和端到端消息投递。 |
| [OrgRebase 的 Element 集成说明](https://github.com/bingjiezhu/OrgRebase/blob/ef0785041b68bef13b4f5e0227c0e6d5f969046f/orgrebase/docs/MATRIX-OBSERVATION.md#L1-L17) | 区分观察端收到快照和执行端接受任务。 |
| [Socratopia 的 2.0.10 迁移记录](https://github.com/caoronglin/Socratopia-agentscope/blob/1b8449bc51956d6ae446d297b207e8887fcd150b/docs/AGENTSCOPE_ONLY.md#L8-L14) | 应用保存课程数据和评分决定，推理请求可以使用新建的 Agent。 |
| [Nanzi 升级评估](https://github.com/RandyChen1985/nanzi-ai-agent-platform/blob/03d6e2984290d50fe98eb3219f3ed9d038e52e17/docs/md/agentscope_2.0.11_upgrade_assessment.md#L191-L207) | 已有并行委派能力时，单独评估是否需要由 Leader 动态规划。 |

这些部署和迁移结果由各项目作者报告。我在本文中复现的范围限于文末列出的测试和[实验代码](lab/)。
