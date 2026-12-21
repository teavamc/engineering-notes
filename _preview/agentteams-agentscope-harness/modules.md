# 从架构图定位源码

[研究笔记](zh.md) · [官方文档与版本差异](reading.md)

## 先确定改动由谁负责

| 要改什么 | AgentTeams | AgentScope |
| --- | --- | --- |
| 让一个独立进程参与协作 | 为成员选择运行时，核对任务工具、回执与产物协议 | 选择进程内调用或远端接口，明确谁持有会话、如何续接任务 |
| 给执行环境接入新的容器平台 | 检查 Worker 的创建、回收和状态调谐 | 检查工作区的分配、复用和工具执行环境。若要隔离整个推理进程，还要单独设计其部署方式 |
| 规定代码更新后必须重新复核 | 检查任务依赖和提交记录，明确复核对应哪一版产物 | 使用 SOP 时检查步骤提交与复核记录。由 CI 管理版本时保留 CI 的验收规则 |

## AgentTeams · 4 层，11 个逻辑组件

[分层图](agentteams.jpg) · [官方逻辑图及部署图](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/zh-cn/design/architecture.md) · [TeamHarness 边界说明](https://github.com/agentscope-ai/AgentTeams/blob/192d1b8215bebdbb2b741c95d63a0631a41eb482/docs/zh-cn/design/teamharness/boundary-and-contracts.md)

官方逻辑图分出使用者、基础设施、控制器和 Agent 容器，并标出外部模型与 MCP 服务。本文把 Element Web 和成员容器里的 agt 放在接入层，把控制器中的后端单独列出，并把多个 Worker 实例合为一类。TeamHarness 表示运行时共享的协作协议与适配实现。同一份协议可以由多个不同运行时实现。

| 职责层 | 组件 | 主要职责 | 查阅入口 |
| --- | --- | --- | --- |
| 接入层 | Element Web | 通过浏览器参与房间协作 | [`install`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/install) |
| 接入层 | agt CLI | 查询和管理团队、成员与任务 | [`cmd/agt`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/cmd/agt) |
| 控制层 | REST API | 提供资源管理与任务接口 | [`internal/server`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server) |
| 控制层 | Reconcilers | 使运行状态与资源声明一致 | [`internal/controller`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/controller) |
| 控制层 | Worker Backend | 创建并管理容器或 Pod | [`internal/backend`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend) |
| 运行层 | Manager | 管理团队并分配工作 | [`manager`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/manager) |
| 运行层 | Worker | 运行原生工具并提交产物 | [`api/v1beta1`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/api/v1beta1) |
| 运行层 | TeamHarness | 统一任务工具、技能与回执 | [`plugins/teamharness`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/plugins/teamharness) |
| 基础设施层 | Tuwunel | 托管 Matrix 房间和消息 | [`internal/matrix`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/matrix) |
| 基础设施层 | Higress | 代理模型、MCP 及 API 请求 | [`internal/gateway`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/gateway) |
| 基础设施层 | Object storage | 保存任务记录、配置和文件 | [`internal/oss`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/oss) |

Tuwunel、Higress、对象存储和 Element Web 所列的是平台的集成或安装入口。Worker 一行指向资源定义。[本地安装](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/install)和 [Kubernetes 部署](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/helm/agentteams)可以用来核对哪些服务共享容器。

### 只看控制器内部 · 32 个一级 Go 包

范围限定为 [agentteams-controller/internal](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal) 下直接包含 Go 实现文件的子目录。以下按日常维护任务分组。这里的 32 个包展开了控制器的实现，不能和上图的 11 个组件相加。

| 维护范围 | 包 | 负责什么 |
| --- | --- | --- |
| 启动与本地部署 | [`app`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/app) | 装配控制器的客户端、服务和后台任务 |
| 启动与本地部署 | [`config`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/config) | 读取控制器配置 |
| 启动与本地部署 | [`initializer`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/initializer) | 初始化管理员和默认资源 |
| 启动与本地部署 | [`apiserver`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/apiserver) | 在本地模式中管理嵌入式 API Server |
| 启动与本地部署 | [`store`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/store) | 通过 kine 提供本地状态存储 |
| 启动与本地部署 | [`watcher`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/watcher) | 将本地资源文件的变化同步到存储 |
| 接口与授权 | [`server`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/server) | 处理资源、任务和交付物等 HTTP 请求 |
| 接口与授权 | [`httputil`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/httputil) | 封装 HTTP 响应、ETag 与压缩 |
| 接口与授权 | [`auth`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/auth) | 识别调用方并校验操作权限 |
| 接口与授权 | [`accessresolver`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/accessresolver) | 根据资源声明解析访问范围 |
| 接口与授权 | [`audit`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/audit) | 写入和查询审计记录 |
| 成员与运行环境 | [`controller`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/controller) | 调谐团队、人员和运行实例的状态 |
| 成员与运行环境 | [`backend`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/backend) | 根据后端创建和维护容器或 Pod |
| 成员与运行环境 | [`remoteclient`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/remoteclient) | 缓存远程集群客户端 |
| 成员与运行环境 | [`agentconfig`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/agentconfig) | 生成成员配置和协作指令 |
| 成员与运行环境 | [`runtimeconfig`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/runtimeconfig) | 将运行参数转换为特定运行时需要的配置 |
| 成员与运行环境 | [`skillscan`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/skillscan) | 探测容器环境中可用的技能 |
| 成员与运行环境 | [`promptsigner`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/promptsigner) | 管理提示签名所需的密钥和签名服务 |
| 协作与持久化 | [`matrix`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/matrix) | 管理 Matrix 通信及应用服务配置 |
| 协作与持久化 | [`oss`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/oss) | 读写对象存储并管理存储访问 |
| 协作与持久化 | [`taskblob`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/taskblob) | 处理任务快照及其存放策略 |
| 协作与持久化 | [`workflow`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/workflow) | 将工作流快照表示为 Mermaid 图 |
| 协作与持久化 | [`mail`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/mail) | 通过 SMTP 发送邮件 |
| 服务、凭证与代理 | [`service`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/service) | 根据模板部署和配置业务服务 |
| 服务、凭证与代理 | [`executor`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/executor) | 解析服务包并执行部署脚本，集成 Nacos |
| 服务、凭证与代理 | [`gateway`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/gateway) | 配置 Higress 网关路由和消费者 |
| 服务、凭证与代理 | [`credentials`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/credentials) | 管理管理员密码与临时凭证 |
| 服务、凭证与代理 | [`credprovider`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/credprovider) | 提供云凭证及集群访问配置 |
| 服务、凭证与代理 | [`proxy`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/proxy) | 代理容器 API 并限制允许的操作 |
| 运行观测 | [`metrics`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/metrics) | 记录资源数量等运行指标 |
| 运行观测 | [`modelhealth`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/modelhealth) | 检查模型服务的健康状态 |
| 运行观测 | [`observability`](https://github.com/agentscope-ai/AgentTeams/tree/192d1b8215bebdbb2b741c95d63a0631a41eb482/agentteams-controller/internal/observability) | 组织遥测配置 |

## AgentScope · 5 层，27 个一级 Python 子包

[分层图](agentscope.jpg) · [源码根目录](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope) · [服务资源模型](https://github.com/agentscope-ai/docs/blob/aa454589c0ec2e378ce1ba0c3ad7ff1810cb8ff7/zh/versions/2.0.13/deploy/agent-service.mdx#资源模型)

### 先从官方图找到对应实现

[AgentScope 2.0 全景图](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/assets/images/agentscope.png)蓝色区域有七个主要分区。下表列出每个分区的代表性源码入口。下方五层图则回答另一件事，即 Python 仓库里有哪些包，各自主要维护什么。

| 官方分区 | 主要职责 | 源码入口 |
| --- | --- | --- |
| Agent Service | 托管会话、调度、存储与工作区分配 | [服务装配](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/_app.py) · [工作区管理器](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/workspace_manager) |
| Event System | 表达消息和执行事件，支持流式消费 | [消息](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/message) · [事件定义](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/event/_event.py) |
| Agent Engine | 组织推理和动作，判断工具是否允许执行 | [Agent](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/agent/_agent.py) · [权限引擎](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/permission/_engine.py) · [工具](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/tool) |
| Workspace | 为工具提供文件、进程与沙箱能力 | [接口](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_base.py) · [OpenSandbox 适配](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox) |
| Model | 对接不同模型服务 | [模型接口](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/model/_base.py) · [模型实现](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/model) |
| Context Management | 管理上下文大小和内容卸载 | [上下文压缩](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/agent/_agent.py#L384-L402) · [卸载协议](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_offload_protocol.py#L8-L48) |
| Agent Middleware | 在推理、动作与回复等阶段扩展执行逻辑 | [中间件接口](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/middleware/_base.py) · [模型路由](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/middleware/_model_router.py) |

**用沙箱复用检验这张图。** 看到两个会话共享文件时，先看 Agent Service 里的 [get_workspace](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/workspace_manager/_opensandbox_workspace_manager.py#L247-L279)。该实现按工作区 ID 缓存，用户 ID 和智能体 ID 只用作沙箱元数据。在确认两个会话最终分到了哪个工作区之后，再看 Workspace 的[沙箱适配代码](https://github.com/agentscope-ai/agentscope/blob/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py)。同一次文件访问涉及两种职责，前者决定复用哪个环境，后者提供在该环境中操作文件的能力。

### 再按源码包查找

按 [src/agentscope](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope) 下直接包含 `__init__.py` 的一级子目录统计，保留内部包 `_utils`。例如 [app/storage](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/storage)、[app/message_bus](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/message_bus) 和 [app/workspace_manager](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app/workspace_manager) 都在 `app` 内，只计一次。每个包按主要职责归入一层，实际代码允许跨层复用。

| 职责层 | 子包 | 负责什么 |
| --- | --- | --- |
| 接入层 | [`app`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/app) | 托管会话、调度与消息 |
| 接入层 | [`tui`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/tui) | 交互式终端界面 |
| 接入层 | [`console`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/console) | 渲染事件和调试输出 |
| 编排层 | [`pipeline`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/pipeline) | 管理目标循环和成员委派 |
| 编排层 | [`sop`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/sop) | 按步骤执行、复核和恢复 |
| 执行层 | [`agent`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/agent) | 组织推理和工具调用 |
| 执行层 | [`middleware`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/middleware) | 干预执行、管理上下文 |
| 执行层 | [`state`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/state) | 记录可恢复的运行状态 |
| 执行层 | [`message`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/message) | 定义消息与内容块 |
| 执行层 | [`event`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/event) | 定义执行过程中的事件 |
| 能力层 | [`tool`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/tool) | 注册、分组和调用工具 |
| 能力层 | [`mcp`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/mcp) | 连接外部 MCP 服务 |
| 能力层 | [`skill`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/skill) | 发现并加载技能 |
| 能力层 | [`permission`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/permission) | 判断工具调用是否获准 |
| 能力层 | [`workspace`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/workspace) | 管理文件与执行环境 |
| 能力层 | [`model`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/model) | 调用语言模型 |
| 能力层 | [`formatter`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/formatter) | 适配各模型的消息格式 |
| 能力层 | [`credential`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/credential) | 管理模型连接配置 |
| 能力层 | [`classifier`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/classifier) | 按类别计算预测概率 |
| 能力层 | [`embedding`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/embedding) | 生成文本向量 |
| 能力层 | [`rag`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/rag) | 解析、索引与检索文档 |
| 能力层 | [`asr`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/asr) | 将语音识别为文字 |
| 能力层 | [`tts`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/tts) | 将文字转换为语音 |
| 能力层 | [`realtime`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/realtime) | 管理实时多模态会话 |
| 基础层 | [`types`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/types) | 定义公共类型 |
| 基础层 | [`exception`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/exception) | 定义和归类异常 |
| 基础层 | [`_utils`](https://github.com/agentscope-ai/agentscope/tree/d1ad690f6285a94640c45546442d723d15b535f4/src/agentscope/_utils) | 提供内部通用函数 |
