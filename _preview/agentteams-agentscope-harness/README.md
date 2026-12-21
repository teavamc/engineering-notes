# Worker 交卷后，谁叫醒下一个？

**AgentTeams 与 AgentScope 的架构取舍**　·　研究笔记审阅稿

[读中文全文](zh.md)　·　[English](../../docs/agentteams-agentscope-harness.md)　·　[下载中文 HTML](https://github.com/teavamc/engineering-notes/raw/719da510c6949062793f1cf1465242e0424487fa/_preview/agentteams-agentscope-harness/zh.html)　·　[Download English HTML](https://github.com/teavamc/engineering-notes/raw/719da510c6949062793f1cf1465242e0424487fa/_preview/agentteams-agentscope-harness/en.html)

**一条消息写进 Redis 后，发送工具报错。再发一次，会怎样？** 我在 AgentScope 和 AgentTeams 各切断了一次交接，追到接收端，又用两套框架各自的返工测试对照验收记录。

[阅读索引与版本差异](reading.md)　·　[故障快照图](handoff.jpg)　·　[离线实验界面](replay.jpg)

两份 HTML 下载后均可离线阅读。展开「读源码」对照六段实现，或在「Redis · 切换实验读数」里选取六个实测快照。页面只显示已记录的数据，不连接 Redis。

## 三张图看懂边界

| 读图 | 要回答的问题 |
| --- | --- |
| [架构与状态归属](../../docs/figures/agentteams-agentscope-control-960x694.svg) | 谁控制推理循环，谁记录交付，谁负责唤醒成员？ |
| [中断前后的状态](../../docs/figures/agentteams-agentscope-handoff-960x658.svg) | 存储恢复后，下游何时获派？重发和补唤醒各写入多少条消息？ |
| [云沙箱的两种粒度](../../docs/figures/agentteams-agentscope-sandbox-960x660.svg) | 整个 Worker 在哪里运行，工具又在哪个工作区执行？ |

## 本轮新增实验

[运行记录](https://github.com/teavamc/engineering-notes/actions/runs/50818237007) · [复现命令](https://github.com/teavamc/engineering-notes/blob/bbe9af5fd6276e256a8d9340c273b156b9f013a9/.github/workflows/trace-stage-boundaries.yml) · [实验代码](lab/)

| 范围 | 读数和边界 |
| --- | --- |
| AgentTeams · 内存对象存储 | 3 轮。先断开主任务写入，再恢复写入，最后扫描两次。首次扫描后 C 得到指派。 |
| AgentScope · Redis | 3 轮，每轮 7 个用例。广播中第二次唤醒报错后，两人各有 1 条消息。整轮重发后各有 2 条。 |
| AgentScope · OpenSandbox | 3 轮，每轮 5 组 SDK 替身。覆盖多候选、无候选和两类续租错误。没有读写远端文件。 |
| Hermes 与 DeepSeek Harness | 各 4 个适配器测试。覆盖任务目录、交接输入、缓存兼容性与已存结果补发。 |
| AgentScope · SOP | 38 个引擎和服务测试。覆盖人工判定、退回重做、存档和暂停续接。 |

## 原始基线

[固定版本和复现命令](https://github.com/teavamc/engineering-notes/blob/54810177ffeef6d7720d2565a4b6d33104170fdd/.github/workflows/research-harness.yml)　·　[完整运行记录](https://github.com/teavamc/engineering-notes/actions/runs/50797171195)

| 检查 | 本次验证范围 |
| --- | --- |
| 3 项 Go 检查 | Worker 直交与重复通知恢复、假插件收到 Claim、真实开源工厂在指定配置下返回零个后端 |
| 4 项 AgentTeams 协议判定测试 | 业务正确性与协议完成、交付证据、人工干预和超时边界 |
| 31 项 AgentScope 测试 | TeamPipeline 16 项、服务团队工具 9 项、OpenSandbox 管理器 5 项、A2A 任务续接 1 项 |
| 2 个额外探针 | 本地与远端成员类型的校验差异，以及会话、工作区和缓存有效性对复用的影响 |

固定版本为 AgentTeams `192d1b82` 与 Python AgentScope `d1ad690f`。没有调用付费模型、真实 Matrix 集群或云沙箱。组合架构和文末四项部署演练属于设计建议。

## 阅读效果

[桌面](desktop.jpg)　·　[手机](mobile.jpg)　·　[沙箱对照](sandbox.jpg)

[双语站点预检](https://github.com/teavamc/engineering-notes/actions/runs/50818878380)　·　[离线阅读与 HTML 校验](https://github.com/teavamc/engineering-notes/actions/runs/50819442693)
