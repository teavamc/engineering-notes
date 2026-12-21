# Worker 交卷后，谁叫醒下一个？

**AgentTeams 与 AgentScope 的架构取舍**　·　研究笔记审阅稿

[读中文全文](zh.md)　·　[English](../../docs/agentteams-agentscope-harness.md)　·　[下载中文 HTML](https://github.com/teavamc/engineering-notes/raw/14962e04cb45033871e7c310539630d0163a6173/_preview/agentteams-agentscope-harness/zh.html)　·　[Download English HTML](https://github.com/teavamc/engineering-notes/raw/14962e04cb45033871e7c310539630d0163a6173/_preview/agentteams-agentscope-harness/en.html)

两份 HTML 均可离线阅读。展开「读源码」可以对照六段实现。桌面版用并排图解，手机版按事件顺序展示相同路径。

## 三张图看懂边界

| 读图 | 要回答的问题 |
| --- | --- |
| [架构与状态归属](../../docs/figures/agentteams-agentscope-control-960x694.svg) | 谁控制推理循环，谁记录交付，谁负责唤醒成员？ |
| [三种任务交接](../../docs/figures/agentteams-agentscope-handoff-960x658.svg) | 主任务的依赖派发、工具返回和会话投递分别保证了什么？ |
| [云沙箱的两种粒度](../../docs/figures/agentteams-agentscope-sandbox-960x660.svg) | 整个 Worker 在哪里运行，工具又在哪个工作区执行？ |

## 可以复查的实验

[固定版本和复现命令](https://github.com/teavamc/engineering-notes/blob/54810177ffeef6d7720d2565a4b6d33104170fdd/.github/workflows/research-harness.yml)　·　[完整运行记录](https://github.com/teavamc/engineering-notes/actions/runs/50797171195)

| 检查 | 本次验证范围 |
| --- | --- |
| 3 项 Go 检查 | Worker 直交与重复通知恢复、假插件收到 Claim、真实开源工厂在指定配置下返回零个后端 |
| 4 项 AgentTeams 协议判定测试 | 业务正确性与协议完成、交付证据、人工干预和超时边界 |
| 31 项 AgentScope 测试 | TeamPipeline 16 项、服务团队工具 9 项、OpenSandbox 管理器 5 项、A2A 任务续接 1 项 |
| 2 个额外探针 | 本地与远端成员类型的校验差异，以及会话、工作区和缓存有效性对复用的影响 |

固定版本为 AgentTeams `192d1b82` 与 Python AgentScope `d1ad690f`。没有调用付费模型、真实 Matrix 集群或云沙箱。组合架构及故障演练属于设计建议。

## 阅读效果

[桌面](desktop.jpg)　·　[手机](mobile.jpg)　·　[沙箱对照](sandbox.jpg)

[双语站点预检](https://github.com/teavamc/engineering-notes/actions/runs/50798772528)　·　[离线阅读与 HTML 校验](https://github.com/teavamc/engineering-notes/actions/runs/50799089394)
