# AgentTeams 与 AgentScope 的架构与选型

[读中文全文](zh.md)　·　[English](../../docs/agentteams-agentscope-harness.md)　·　[下载中文 HTML](https://github.com/teavamc/engineering-notes/raw/46d38cf74ca9261d7a68b9c399dd0c4db74363d9/_preview/agentteams-agentscope-harness/zh.html)　·　[Download English HTML](https://github.com/teavamc/engineering-notes/raw/46d38cf74ca9261d7a68b9c399dd0c4db74363d9/_preview/agentteams-agentscope-harness/en.html)

[AgentScope 官方全景图](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/assets/images/agentscope.png)把两个项目放在同一张图里。本文从应用和框架各自管理的对象出发，再看一次代码返工如何影响复核、测试和沙箱中的文件。

[AgentTeams 分层图](agentteams.jpg) · [AgentScope 分层图](agentscope.jpg) · [模块职责与源码入口](modules.md)

[参考资料与版本差异](reading.md) · [任务恢复图](handoff.jpg) · [Redis 实验读数](replay.jpg) · [调用与写入路径](../../docs/figures/agentteams-agentscope-control-960x694.svg)

## 实验范围

[运行记录](https://github.com/teavamc/engineering-notes/actions/runs/50818237007) · [复现命令](https://github.com/teavamc/engineering-notes/blob/bbe9af5fd6276e256a8d9340c273b156b9f013a9/.github/workflows/trace-stage-boundaries.yml) · [实验代码](lab/)

| 范围 | 检查内容 |
| --- | --- |
| AgentTeams · 内存对象存储 | 3 轮。先断开主任务写入，再恢复写入，最后扫描两次。首次扫描后复核节点获得指派。 |
| AgentScope · Redis | 3 轮，每轮 7 个用例。广播中第二次唤醒报错后，两人各有 1 条消息。整轮重发后各有 2 条。 |
| AgentScope · OpenSandbox | 3 轮，每轮 5 组 SDK 替身。覆盖多候选、无候选和两类续租错误。没有读写远端文件。 |
| Hermes 与 DeepSeek Harness | 各 4 个适配器测试。覆盖任务目录、交接输入、缓存兼容性与已存结果补发。 |
| AgentScope · SOP | 38 个引擎和服务测试。覆盖人工判定、退回重做、存档和暂停续接。 |

## 原始基线

[固定版本和复现命令](https://github.com/teavamc/engineering-notes/blob/54810177ffeef6d7720d2565a4b6d33104170fdd/.github/workflows/research-harness.yml)　·　[完整运行记录](https://github.com/teavamc/engineering-notes/actions/runs/50797171195)

| 检查 | 本次验证范围 |
| --- | --- |
| 3 项 Go 检查 | Worker 直接交接、通知恢复、模拟插件的请求与开源启动入口注册情况 |
| 4 项 AgentTeams 协议判定测试 | 业务正确性与协议完成、交付证据、人工干预和超时边界 |
| 31 项 AgentScope 测试 | TeamPipeline 16 项、服务团队工具 9 项、OpenSandbox 管理器 5 项、A2A 任务续接 1 项 |
| 2 个额外探针 | 本地与远端成员类型的校验差异，以及会话、工作区和缓存有效性对复用的影响 |

固定版本为 AgentTeams `192d1b82` 与 Python AgentScope `d1ad690f`。没有调用付费模型、真实 Matrix 集群或云沙箱。两种编码运行时与 CI 的集成方案尚未经过端到端验证。

## 阅读效果

[桌面](desktop.jpg)　·　[手机](mobile.jpg)　·　[沙箱对照](sandbox.jpg)

[双语站点预检](https://github.com/teavamc/engineering-notes/actions/runs/50837011516)　·　[离线阅读与 HTML 校验](https://github.com/teavamc/engineering-notes/actions/runs/50837011466)
