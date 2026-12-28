# 客户端架构

## 本地执行边界

CLI、TUI 和 stdio MCP 的正式入口只装配 Eidos。进程组合根提供宿主工具、工作区和配置，
`ApplicationHost` 持有本地会话适配器，`run_root_turn` 只依赖 `ExecutionKernel`。
普通对话、只读审查和子任务使用同一种本地执行内核。宿主不启动第二套模型循环。
下文的线上协议、远端观察、报告和回放约束仅适用于独立的协议适配器及其契约测试。

- 宿主持有工作区、会话标识、交互、工具注册、审批和转录。内核持有线程、模型请求和内建工具。
- 每轮按当前配置启动 stdio 进程。线程关联以工作区、会话 CID 和 SID 为键，恢复时重新设置权限及动态工具。
- 用户提交前先登记持久化回执。断开时按同一线程和轮次读取历史，不自动重发未知结果。
- 模型只接收任务输入、明确的上下文和工具描述。供应商密钥通过受限的进程环境传递。
- 主动取消先请求内核中断，再关闭 SDK 和宿主输出。清理会话先确认内核删除，再提交本地删除计划。

本文是客户端的架构权威，只定义客户端内部职责、包边界、依赖方向、状态所有权、
生命周期和稳定不变量。需求、修复和重构必须先符合本文，再进入实现。

客户端、AppServer 与 Fabric 的跨系统职责、Authority 和集成边界以
`ARCHITECTURE_SYSTEM.md` 为准；本文受其约束，不重新定义跨系统事实。

本文不复制以下契约：

- 线上 `runtime.v1` 字段、端点、事件和错误以服务端正式契约及 `protocol/schema/`、
  `protocol/client/` 为准；
- 编码代理的工作方式、代码质量和验证流程以 `AGENTS.md` 为准；
- 功能参数、操作说明和领域细节由对应代码、测试及 `docs/` 文档维护；
- `backend/` 是独立打包服务，不属于客户端运行时。

**阅读路线**：定位代码职责时，先看[系统边界](#系统边界)与[依赖方向](#依赖方向)；处理并发、恢复或清理时，再看[组合与生命周期](#组合与生命周期)及对应专题。

本文的“状态所有者”指负责写入并维护该事实的模块；“投影”指从事实派生的显示结果；“端口”指跨模块使用的最小能力契约。例如，前端可以显示任务正在运行，但任务是否结束必须来自运行生命周期的正式事实，不能由界面是否还在转动来决定。

## 架构原则

- 每类状态只有一个权威所有者，缓存和展示均可从事实重建。
- 领域规则、应用用例、运行编排、外部实现和前端展示分层维护。
- 模型、工具、审批、持久化、传输和前端通过具名端口组合。
- Command、Run、外部 Effect 和线上游标具有稳定身份；未知结果进入显式对账。
- 路径、Shell、子进程和信号默认兼容 Windows、Linux、macOS，平台差异集中在 adapter。
- 结构化事件用于观测，不从日志文本、异常文案或 UI 状态反推业务事实。

## 系统边界

```text
main.py
  -> composition.py
      -> agent
      -> protocol
      -> infrastructure
      -> observability
  -> frontends
```

| 边界              | 职责                                         | 不得拥有                          |
|-------------------|----------------------------------------------|-----------------------------------|
| `main.py`         | 稳定进程入口和具体工厂选择                   | 领域规则、前端状态、隐式服务定位  |
| `composition.py`  | 组装应用宿主、运行资源和公开能力             | 业务分支、协议解析、UI 逻辑       |
| `agent/`          | 本地代理的领域、用例、编排、端口和持久事实   | 具体 UI、配置路径、HTTP 实现      |
| `protocol/`       | 可供多前端复用的 `runtime.v1` wire SDK        | 本地运行生命周期、UI 和配置策略   |
| `frontends/`      | CLI、TUI、stdio MCP、Subscription 和终端适配 | Run/Effect 权威状态、具体能力组装 |
| `infrastructure/` | 配置、平台、持久化、服务、工作区和外部实现   | 前端状态、线上 Turn 权威状态      |
| `sidecars/`       | 随客户端发布的隔离子进程入口和固化资产       | 运行编排、审批决定、线上协议语义  |
| `observability/`  | 结构化日志、报告和异常观测                   | 业务状态机、用户交互策略          |
| `metadata/`       | 产品名称、版本、编码和展示元数据             | 配置读取、运行状态                |
| `npm/`            | npm launcher、平台包和发布流程               | Python 运行时、本地执行状态       |
| `backend/`        | 独立打包服务                                 | 对客户端包的反向依赖              |

显示名和中文名由 `metadata.const` 提供。运行路径、命令、协议注册名、发布主体和安装身份
分别保持稳定，不能从展示文本推导。构建工具和官网只向各自的产物投影所需字段。
客户端的服务身份为 `agent-client`，独立工具服务的注册名为 `tool-service`。本地 MCP 请求
使用 `/tools/mcp`，服务生命周期事件、错误码、界面状态与环境快照使用 `tool_service` 命名。

## `agent` 分层

```text
agent/
├── protocol/       # 进程内 Command、Event、Item 和能力值
├── domain/         # 纯规则、身份、状态转换、权限和补丁模型
├── ports/          # 跨职责的最小能力契约
├── application/    # 用例、执行上下文、稳定结果和展示投影
├── harness/        # Session、Run、Agent、Hook、Tool 的生命周期编排
├── stores/         # 本地权威事实和幂等边界
├── capabilities/   # 本机能力实现
├── adapters/       # 线上协议和外部代理映射
└── composition.py  # 只组合 agent 内部能力
```

各层职责如下：

- `agent.protocol` 保存与传输无关的本地类型化契约，不是 HTTP、SSE 或 WebSocket schema。
- `agent.domain` 只依据显式输入计算规则，不读取环境、文件、数据库或前端状态。
- `agent.ports` 描述真实可替换能力和生命周期，不充当 Service Locator。
- `agent.application` 协调领域规则与端口，不拥有事件循环、连接、进程或 UI 控件。
- `agent.harness` 拥有 Session、Run、Agent、Hook、Tool、MCP 和 Subscription 的并发与关闭。
- `agent.stores` 拥有本地事实、CAS 和幂等边界；Store 接收已解析路径或连接。
- `agent.capabilities` 实现本机能力，`agent.adapters` 隔离线上协议和外部代理变化。

跨层契约使用 `Protocol`、ABC、dataclass 或具名结果。创建方负责关闭生命周期；可空依赖
只表示真实可选能力，不作为未注入时的兼容回退。第三方对象必须在 adapter 边界转换，不能
穿透到 application 或 domain。

恢复历史会话时，`ConfigSession` 保留启动目录和 CLI/Profile 覆盖，`SettingsSession`
准备目标目录的配置、偏好与权限。组合根先构建目标工作区能力和工具注册表，再交给
`agent.harness.sessions.workspace_change.WorkspaceChange` 持有。`RootConversationSession`
在旧目录结束旧会话后同步提交工作区，随后更新历史游标。切换收尾释放旧编码资源并重新
建立外部 MCP；准备失败只释放待采用资源，提交后的清理错误不回退活动会话。
项目 Skills 的发现及缓存以显式工作区为键，子代理只在会话边界更新后续提交的依赖。
冻结 Turn 和已保存的子代理线程保留原始 cwd；恢复执行前校验与活动工作区一致，目录不同
时拒绝继续执行并要求回到原目录，不能修改冻结快照来适配新的工具注册表。

## 依赖方向

```text
domain / agent.protocol
        ^
      ports
        ^
   application
        ^
     harness

stores / capabilities / adapters / infrastructure / frontends
        -> 通过上述契约接入
```

依赖规则：

1. `domain` 与 `agent.protocol` 不依赖 application、harness、stores、capabilities、
   adapters、infrastructure 或 frontends。
2. `application` 不依赖 harness、stores、capabilities、infrastructure 或 frontends。
3. `harness` 通过 application、domain、protocol 和 ports 组织生命周期，不导入前端。
4. `agent.composition` 只组装 agent 内部对象，不导入 infrastructure。
5. `infrastructure` 可以实现 agent ports 或消费 application 契约，但不反向控制运行生命周期。
6. `frontends` 只调用 application、ports、protocol 或显式注入的 infrastructure adapter。
7. 顶层 `protocol` 不依赖 agent、frontends、infrastructure、server 或 backend。
8. `backend` 只依赖自身、标准库和第三方库；客户端代码不导入 backend。
9. `sidecars` 不导入 Python 业务包；只有 `infrastructure.sidecars` 可以驱动其私有 IPC。

`tests/test_package_architecture.py` 与 `tests/architecture/` 中的专题审计持续检查这些边界；根文件
保持稳定入口，专题审计共享单一源码清单与 AST 缓存。

## 组合与生命周期

`main.py` 和根 `composition.py` 是唯一具体组合边界：

1. `main.py` 选择应用布局、平台实现、能力工厂和前端入口。
2. `agent.composition.create_runtime_services` 创建与 UI 无关的运行服务。
3. 根 `composition.py` 组装应用宿主、Session、执行资源、持久化和服务 owner。
4. CLI、TUI、MCP 和 Subscription 接收已组装的 host、factory 或 port。
5. `ProcessResourceOwner` 依序关闭前台 Turn、后台任务、MCP、Sidecar、服务、Sandbox、
   Store 和观测资源；单项清理失败不得跳过后续资源。
   Hook 后台任务由 `HookAsyncTaskOwner` 在客户端关闭时取消并回收，包括尚未取得并发
   名额的协程；子进程及输出清理由原执行器完成，不等待后台命令自然结束。

跨前端传递的完整组合对象统一命名为 `host`。进入 feature 或 application 后继续收窄为
实际消费的端口，不把应用宿主当作通用服务定位器。业务模块不得通过全局变量、Controller、
前端对象或产品名反射发现能力。

## Command、Session 与 Run

### 身份与入口

| 范围         | 稳定身份                                      | 序号或幂等键                                    |
|--------------|-----------------------------------------------|-------------------------------------------------|
| 本地运行时   | `session_id`、`run_id`                        | `command_id`、`idempotency_key`、Run `sequence` |
| 线上协议     | `cid`、`sid`、`turn_id`、`attempt`、`item_id` | `request_id`、`client_message_id`、`event_seq`  |
| Subscription | 订阅 `session_id`、任务 `call_id`             | `message_id`、`seq`、`last_acked_seq`           |

这些身份和序号不得互相赋值或比较。Adapter 显式保存映射，不依赖字符串碰巧相等。

所有主动执行入口最终映射为同一应用命令链：

```text
frontend adapter
  -> immutable Command
  -> Session command queue
  -> Run actor
  -> model / tool / approval ports
  -> durable event and projection
  -> frontend adapter
```

Command 入队前必须冻结完整语义、会话创建或续用意图和 `exec_env`。重试与安全 redispatch 复用原快照；相同幂等键
和相同语义返回既有结果，不同语义产生冲突。

Review 使用独立 `SubmitReviewCommand`，在本地 Run 入账前冻结 target、Git workspace、execution、
environment、`session_mode`、`request_id` 和远端 Turn 坐标。执行与恢复上下文均使用冻结的
`session_mode`。确认登记后只观察既有 Turn；冷恢复对已登记项执行
attach/replay，对尚未开始网络操作的 queued Review 以原 Command 安全 redispatch，不把它恢复
成普通 message 或重新打开旧菜单。

Review 复用工作区的 `exec_command` 和 `write_stdin`，按需读取 diff、仓库指令和相关文件；
工具目录在提交时冻结，命令执行使用 `read-only` 沙箱和 `never` 审批策略。

### 单写者与终态

每个 Session 只有一个状态写入者。调用方提交 Command，不直接修改 Session、Run、计划、工具
或审批状态。并发输入、取消、审批和恢复均经命令队列或具名 mailbox 协调。

Run 终态不可离开。连接关闭、展示完成、HTTP 回执、任务取消、SSE EOF 或异常文本都不能替代
逻辑终态事实。

### 待发送输入与运行恢复

pending input 由 TUI Session actor 持有，中断后恢复编辑器。

提交的 Durable Run 必须在首次网络操作前持久化完整模型请求。恢复时 status 只确定
待观察 Turn 和 replay 水位；本地持有冻结请求时，必须完成 attach 并持久化缺失正文及唯一终态，
才能解除执行门。历史残留若既无冻结请求也无远端 Turn 身份，只能记录失败的恢复决议并解除
本地门禁，不得猜测远端结果或自动重投原输入。

## 线上协议

`protocol/` 是独立 wire SDK：

```text
protocol/schema     # 严格字段、判别联合、身份和值约束
protocol/transport  # 认证、端点、可靠请求、SSE 和报告传输
protocol/client     # chat、review、turn control、tool、effect、fork、compact、session deletion 等用例
```

`protocol/client/realtime.py` 在独立的 `duplex.v1` 连接中传输 JPEG、PCM16 和控制事件。
可信控制端签发一次性票据，客户端只在指定服务的握手请求头中兑换票据。每条连接独立管理代次、
输入序列、意图修订号、输出分片及动作回执。订阅连接只承载任务与进度，媒体断开后必须重新授权。
是否允许执行提议及实际执行由宿主负责，SDK 不持有管理员凭据。

前端可以复用协议 SDK，但不要求共享 Python UI。协议层不拥有本地 Session、Run、工具执行器、
配置或前端生命周期；`agent.protocol` 的本地事件也不得暴露为远程 SDK。

HTTP 客户端的同步构造（包括 TLS 证书与代理初始化）由 `protocol.transport` 在线程中执行，
请求作用域持有构造、使用和关闭；异步传输始终在调用方事件循环内运行。构造期间取消须回收
创建结果且不发送请求，不得阻塞终端输入或遗弃客户端。

会话删除 SDK 只提交冻结的显式目标集合和校验远端回执；传输失败与非法回执保留未知语义，
查询沿用原请求身份。代理树、关闭 Hook 和本地持久化仍由既有所有者负责，远端完成回执
不表示本地清理完成。正式协议边界见 `docs/session-deletion-protocol.md`。

本地删除事实归 `agent.stores.sessions.deletion`，在历史库持久保存固定目标、存储位置和
完成事实，通过既有 Store 事务及 Transcript 文件适配器完成可恢复清理。各存储持有自己的
永久身份停写标记，Transcript adapter 持有跨进程文件锁；运行资源的关闭仍归 Harness。
工具 Effect 账本显式绑定线上会话坐标，与本地 Run outbox 身份独立，不能按相同字段名推断归属。

删除生命周期由 `RootConversationSession.delete_session()` 持有：在与提交、绑定、重置和归档
共用的锁内核验冻结身份，收束子代理并持久化根身份、完整集合和请求 ID，再提交正式远端删除。
确认完整回执后退休运行身份、完成资源关闭及 `deleted` 结束 Hook，再调用本地清理；关闭失败
保留计划。未知结果阻止复用目标，恢复只查询原请求并复用关闭流程，不生成新删除身份。
不同请求的重叠目标由 Store 原子拒绝。前端只消费 `SessionDeletionResult`，不得直接调用协议
客户端或本地 Store；恢复其他会话不能切换或结束当前会话。

线上 `event_seq` 在 `cid + sid` 范围内跨 Turn 单调。客户端只在完整处理后推进确认游标，并以
`turn.completed` 作为唯一逻辑终态。其 `status` 区分 completed、interrupted、failed 和
cancelled；服务端内部存储标志不得成为第二个公开终态。
收到 `status=failed` 后，失败视图使用 `turn.failed` 标题并展示服务端错误说明。
实时事件与终态快照共用 `error_details` 校验。仅失败终态可声明非空详情，分类写入
`RunResult.error_code`，来源、供应商错误码、HTTP 状态和重试建议写入 `RunResult.error_details`。
历史事件缺省详情时保留错误文本，不解析文案或自动重新执行工具。
解析 `turn.retrying` 时必须提供 `max_attempts`，有限上限须覆盖当前尝试序号。
只有 `error.retry_kind=connection` 且 `error.retryable=true` 的连接恢复允许上限为显式
`null`。恢复期间继续消费同一事件流，后续有限重试按各自的上限校验。

## Item 与前端展示

正式展示事件先由 `CanonicalItemReducer` 归约：

- active 视图只包含未被 retry 或 `presentation.superseded` 替代的 revision；
- audit 视图保留所有展示 attempt；
- 普通 assistant 正文只从 active text item 派生；结构化 Review 正文只从 active review item 的严格 `output` 派生；
- approval snapshot 只裁决旧审批，不推进确认游标；
- gap 等控制信号不创建展示 item。

Application 只产出与 UI 工具包无关的展示值。前端负责交互、布局和渲染，不从原始 provider
载荷、异常文本或日志重建业务语义。

普通工具在同一 OutputSession 内按 `call_id` 原位归并开始与结果，显示 `Calling` / `Called`。
空文本结果也提供终态；拒绝和取消使用执行结果中的明确状态。正文交接保留稳定调用位置，
后续结果更新原记录；历史恢复使用相同摘要并保留完整参数和输出。未取得结果时只标记观察
结束，不能根据工具活动 lease 释放推断成功。工具动画复用现有活动时钟，完成后由回合状态
承接模型等待；Shell、补丁和 JavaScript 保留各自的内容与生命周期。
活动投影携带当前调用身份，只有匹配记录可消费工具动画；无工具 lease 的模型等待单独标明。
相邻同名调用也必须交接归属，但沿用同一时钟和相位。停止观察并展示下一条输入之前，
工具所有者先提交未确认结果，旧会话清理不得在新输入之后追加或重开旧调用。
`Thinking`、`Calling` 与 `Using computer` 共用前景时钟的呼吸指示符，固定为常规字重的单列 `•`，
只改变颜色亮度。`Thinking` 保留标题扫光，工具标题保持稳定。
工具执行阶段每 1.35 秒呼吸一次，模型思考及结果等待阶段为 1.8 秒，切换时保留相位并平滑变速。
Hook 复用活动时钟，延迟显示并按单次运行的单调时钟计时；后台 Hook 只补充主活动，
不得遮盖工具、重试与恢复状态。运行状态撤下与结果提交属于同一视觉事务；成功且只有
模型上下文的 Hook 不产生 TUI 记录，模型上下文不进入任何 TUI 展示文本。
展示记录更新保留圆点样式，动画阶段只跟随活动投影。主循环阻塞后限制呼吸相位的追赶步长，
活动耗时仍按真实时间累计。
审批、重试与回放期间暂停呼吸时钟。色阶由会话冻结主题解析，ANSI 256 色量化，基础 ANSI、
无色或禁用动画时使用静态圆点；上传、下载及压缩等基础设施活动保留原有指示符。
同一输出会话的展示入口串行交接动态尾部；已知调用的补回结果和重复事件只更新原记录，
不提前提交其他工具的活动区块。
尚待结果的已提交记录保持可更新，原生滚屏前缀不得越过它；结果补齐或观察结束后才释放该边界，
终端尺寸重排及文档状态恢复保留这一约束。

TUI 的相邻 `computer` 调用由单个 OutputSession 的展示适配器归并，完整调用记录保持顺序。
动态区块复用正文尾部；指示符只消费既有活动所有者的时钟，工具与模型等待在该区块内交接。
正文、其他展示和回合终态提交静态摘要；人工审批与回放暂停动画。分组只改变展示，不能
把调用完成等同于任务成功，也不能把本地停止观察等同于远端动作取消。
提交相邻分组不会结束 OutputSession 的终态观察；会话关闭封闭尚在等待正文交接的展示。
未完成的已提交分组保留调用到稳定记录的映射，迟到结果原位补齐，回合结束后释放映射。

手动压缩的待核对身份属于 `RootConversationSession`，由持久 started 证据重建。恢复通过
`CompactionRecovery` 读取既有 Session 回放，只写回匹配 Item 的远端终态；读取随会话结束取消，
不推进聊天确认水位、重提压缩或重放 Hook。本地停止等待只记录观察结束，不能改写远端结果。
用量与压缩的报告授权、分页校验和传输关闭共用协议层 Session 上下文读取路径。

上下文用量是非 Item 的独立事实。`RootConversationSession` 持有应用层用量投影，按
`cid + sid` 和线上 `event_seq` 替换完整快照；它跨越单个 OutputSession，既不取得活动表面，
也不改变 Turn 终态。缓存只保存已确认的远端记录，随本地历史游标淘汰，不是第二个计数
权威。TUI 通过只读订阅消费投影，关闭运行时时解除订阅；恢复中间值沿既有传输追平边界
抑制，Review 的 Turn 占用和子代理不写入主会话用量；inline Review 的空 Turn ID 累计事件
更新共享 Session 快照。冷恢复及历史裁剪通过注入的用量恢复端口读取
既有报告授权和分页回放中的保留快照；该读取有超时边界，不推进聊天确认游标。TUI 在
恢复目标尚未绑定时隐藏默认新会话用量，完成权威恢复后才展示。

最近上下文占用与会话累计实报是不同事实。SDK 的 `SessionTokenUsage` 保留明细与缺报调用数，
累计权威由 AppServer 持久账本拥有，本地具名事实、SQLite 缓存及投影保留全部明细与未知值，
不累加事件。只有完整核心计数参与无窗口时的 used 展示，部分实报仍保留于事实中。
退出快照由根会话 owner 在清空投影前冻结，经既有 conversation 边界交给
`finalize_application`，在统一收尾成功并释放终端后消费一次；命令不各自打印摘要，也不为
展示保留已删除会话的存储。快照区分可恢复、归档、删除完成及未决删除，后者保留原请求身份；
只有远端终态或删除回执能确认相应观察对象停止，本地结束不隐含远端停止。新身份清除旧候选，
恢复其他会话的删除不改写当前快照。统一输出独立判定可靠用量、可恢复身份、归档和未决删除，
恢复命令分行展示；尚未确认远端停止时标注当前已知用量与远端状态。具体语义见
[上下文用量客户端契约](docs/context-usage-protocol.md#退出摘要契约)。
恢复 adapter 将明确的访问拒绝作为具名失败事实交给 Root，由 Root 撤销对应身份的恢复指引；
网络故障和过期查看令牌不推断权限撤销，旧身份的失败不得影响当前身份。

### 终端能力

TUI 读取输入前创建一次不可变终端能力快照。终端身份、颜色、默认前景背景和输出能力是独立
事实；探测只发生在 platform adapter，renderer 不重新读取环境或平台状态。组件消费语义样式，
由唯一 resolver 适配 TrueColor、ANSI 256、ANSI 16 和无色模式。终端身份或颜色能力不得被
当作所有终端特性的总开关。

原始色深与渲染色深分离：未知能力按 ANSI 16 渲染，明确无色保持无色。IDE 背景策略由
共享 resolver 派生，组件在合成样式前应用，输出边界保证背景不泄漏；禁背景不禁用语法
前景或增删提示。补丁无背景时，未识别语法的正文使用增删前景，行号使用次要文本样式。

补丁、Markdown 与工具代码预览共享语法主题和词法器边界；主题仅产生前景样式，语法角色
按目标色深映射。流式解析器由对应展示生命周期持有，完整渲染和历史重绘从同一冻结能力
选择主题。语言识别只使用显式语言、文件路径和结构化内容中确实可用的首行，不重读工作区。
补丁逐 hunk 独立解析旧侧和新侧，删除行使用旧侧状态，上下文与新增行使用新侧状态。
不连续 hunk 不共享词法状态；缺少前文时只基于可见片段高亮，超过输入上限时保留原文和增删前景。

手动 Shell 的会话快照由 `frontends.terminal.shell_cell` 投影为只读执行模型，并在明确的
显示宽度、行数预算下生成命令语义片段与正文行。TUI adapter 只映射语义角色和活动帧；
进程监视器继续独占会话调度、后台交接和完整记录的提交。手动 Shell 与模型 Shell 轨迹
共享命令词法着色，终端布局不参与授权、进程控制或结果判定。未确认退出码不渲染为成功。

Shell 命令词法使用运行时明确提供的方言信息，缺失时采用保守通用识别，不探测执行环境或
展开变量。命令语义角色通过共享终端主题映射到明暗色板、ANSI 或无色样式，手动 Shell
及原生工具轨迹复用同一词法和配色入口。显示层保持片段顺序，完整命令记录不受着色影响。

Shell 执行单元在保持紧凑标题和输出预览的基础上追加共享结果回执；手动会话与原生 Shell
工具结果使用同一状态投影和显示宽度约束。回执只读取已观察到的退出码、后台状态和终止原因；
进程耗时由会话管理器的完成单调时钟提供，工具调用耗时独立标记，不冒充进程耗时。
原始输出及完整记录不混入预览回执；运行中的工具返回不能作为进程完成事实。

前台 Shell watcher 以唯一画面发布协程合并最新输出快照、窗口宽度与活动帧，快照读取协程
只负责接收权威事件与收束终态。每个活动单元独立缓存静态布局，重复活动帧不触发布局计算
或完整记录构建；高色深复用统一呼吸曲线，低色深使用固定字形。运行计时以会话单调耗时样本
为基准，终态使用冻结完成耗时，不将活动帧写入完整记录。

Shell 输出结构识别由共享 `frontends.terminal.shell_output` 负责，完整候选有明确行数及
字符上限；只在可识别 JSON、统一 diff、显式日志/测试标记或 traceback 中分配语义样式。
识别发生在折叠前，样式沿既有显示行宽投影，不改写文本、推断退出状态或持有原始记录。
超限、截断或未知格式降级到普通输出，沿用既有预览行数与完整记录入口。原生工具的短预览
可在预算内保留原本隐藏的最后一条明确失败证据，分别标记两侧省略行数；手动 Shell 保持
稳定的首尾输出窗口。

稳定 Shell 正文持有不可变展示投影及宽度重排入口，使用既有文档 reflow 生命周期恢复被
窄窗口裁剪的内容；历史重排不读取运行会话、不恢复活动动画、不修改 transcript。窄轨迹
使用与宽度匹配的正文缩进，后台完成状态复用共享回执语义。

客户端工具批次仅用于协议完整性校验和按声明顺序执行。展示按单个调用身份归并开始与结果，
不构造独立并行工具展示；活动批次边界仍参与等待状态交接和恢复对账。

普通工具调用让出动态尾部时进入仅展示层的 Awaiting result 状态，保留原位稳定身份及未完成
事实，不改变完整参数记录；后续结果仅更新其所属位置，不失效其他活动调用的帧缓存。
已交接或已完成调用的迟到活动槽不重复绘制备用标题。正式回合终态封闭展示所有者，
未获得结果的调用统一标记观察结束，重复终态不重新提交。

桌面分组交接时，具有调用身份的未完成动作继续等待权威结果；只有观察结束或缺少可配对身份
才标记未确认。普通工具和桌面稳定摘要复用终端状态点样式，Shell 原生轨迹的
状态点从进程回执派生，工具调用成功不能覆盖未知退出结果。所有工具预览共享自适应缩进。

底部交互表面与正文共用同一帧的高度预算。常规尺寸保持输入上下留白、外部间距及 footer；
极短窗口先释放装饰间距，保证输入或临时交互内容至少一行。菜单和审批先保留实际内容，
再分配提示和留白；所有分配均不得超过终端可用高度。画布仍复用原有原生滚屏和交接锚点，
空间策略不拥有输入、审批或活动生命周期。

默认 footer 在固定阅读顺序下按字段优先级分配单行宽度：权限、显示模式和待处理消息优先，
品牌、模型及工作区使用剩余预算。权限和消息计数优先完整展示，模型和工作区允许显式省略；
字段省略不遗留分隔符。历史搜索、回退编辑及排队提示仍由互斥模式独占，不向默认状态栏
添加未获授权的上下文用量；所有模式遵守单行显示宽度预算。

辅助表面在输入预算之外先为存在的活动、进程和排队状态各分配一个入口，再分配详情；
队列实际渲染使用同帧剩余预算，空间不足先移除前导空行，零行预算不生成标题。
记录、收件箱及静态阅读 overlay 共用布局规则，非零高度至少保留一行正文，
不以标题和底栏占满阅读区域；所有空间收缩仅改变展示，不转移输入或执行所有权。

自适应工具预览以现有工具视图和完整候选文本为输入。普通工具与 JavaScript 结果
复用 Shell 的保守结构识别、语义样式及有界折叠；明确 JSON、统一 diff、traceback 使用
结构化展示，普通失败文本仅在首屏或首尾折叠会隐藏明确异常证据时切换策略。未知格式保留
原有预览，图像工具保持专用纯文本展示。结构识别不改变工具业务终态，不增加模型调用，
完整记录及原始文本出口不参与预览折叠。

自适应结果在明确的文件位置列表中按连续路径分组，显示已观察到的位置行和路径数量，
不合并非连续分组、不推断全量搜索结果。较大的合法 JSON 集合按顶层成员编排，保留
原始字符串、数字词法文本和成员顺序；成员省略数量与原始物理行数独立。两种策略均
使用已有预览预算与共享语义样式，不改变小型 JSON、混合文本、原始结果或完整记录。

普通工具与 JavaScript 结果使用既有归一化和预览选择入口，保留正文内部空白。
结构摘要在宽度不足时先缩短装饰性文案，保留准确计数及单位，无法容纳时以省略号
代替残缺数字。原始文本与完整记录不参与此收缩，也不新增跨会话缓存。

已知终端背景且支持真彩或 256 色时，通用状态色复用 Shell 光谱的命令头、字符串及数字色，
失败色由同一语义样式模块拥有；颜色在冻结主题解析时按实际背景检查 4.5:1 对比度，
256 色检查量化后的实际候选。未知背景或基础 ANSI 保留终端自有颜色，无色模式不输出
RGB。对比度目标仅针对已知默认背景上的通用状态前景，不覆盖代码高亮、动态动画、
装饰色或所有叠加表面，也不重新探测运行环境。

执行轨迹字形由通用展示样式拥有：彩色终端保留圆点节奏，无色终端用不同字形区分成功、
失败、等待、观察未确认、未知退出及后台执行。单工具、Shell、Computer 和
历史回放按既有事实及冻结色深选择字形，不改变完整记录或调用身份；活动动画仍复用圆点。
普通工具标题强调动作词，名称使用常规字重，避免整行同等加粗。

代码高亮在既有主题标识下复用 Shell 光谱角色颜色，词法解析及 ANSI/无色降级不变。
审批命令在真彩及 256 色且背景已知时按实际审批表面校正前景，普通输入、审批、菜单、
阅读选择及交替行的装饰背景按量化后已知默认前景和通用状态色检查对比度；无法满足
4.5:1 时不填充该背景，其他表面独立保留。此约束不覆盖动态动画、dim 效果、差异背景
或未知默认前景。输出控制器在构造展示适配器前先绑定运行时与冻结能力。

### Turn 表面

每个 Turn 创建带稳定 scope 的 `OutputSession`，并区分四类出口：

- `OutputControlPort`：流式输出资源；
- `ContentSink`：正文事实；
- `PresentationSink`：稳定展示单元；
- `OutputActivityPort`：等待、工具、审批、重试和恢复等活动事实。

四者共享 scope，但不读取彼此状态或替代彼此生命周期。协议和工具活动由
`TurnActivityProjector` 发布；人工审批批次由实际展示端发布 `ApprovalPresentationChanged`，
其事实出口随 TUI OutputSession 打开时绑定、关闭时解除。所有活动通过
`reduce_turn_surface() -> TuiTurnSurfaceCoordinator` 形成一个前景投影。
Reducer 是纯状态转换；Coordinator 独占 timer、lease、replay 抑制和画面提交。

自动压缩以 `ContextCompactionChanged` 进入同一个活动通道，按 scope、Item、水位和代次
归约。Coordinator 持有每个活动 Item 的本地观察时钟；审批和同进程恢复只抑制画面，
不扣除远端继续执行的时间，冷恢复在追平后开始观察计时。压缩计时不重置整轮等待时钟。
手动压缩属于前台操作屏障，使用具名 `CompactionActivitySnapshot` 和操作活动槽，
不创建 OutputSession 或伪 Turn；fork/backtrack 使用通用操作槽。

Turn 表面遵循以下不变量：

- `lifecycle` 表示 Turn 是否运行，`status_requested` 表示是否请求状态行，两者相互独立；
- 正文和审批可以临时隐藏状态行；replay 抑制历史活动动画并显示当前恢复状态，不能结束 Turn；
- 自动评审、策略决定和已有授权不取得人工审批表面；真实人工审批批次暂停等待及重试、恢复提示，连续换卡不恢复状态行；
- 工具开始立即请求状态行，工具完成只释放工具 lease；
- 同一因果交接（包括同来源重试替换及重连到 replay 的转换）以原子批次归约，只提交最终投影，不产生中间空帧；
- 终端可见内容未变化时只推进 revision，不重建组件、重置 elapsed time 或推迟待交接投影的截止时间；
- 重试与恢复提示遵循本地最短可见时间；结束后恢复 Thinking 沿用生命周期延时，正文、人工审批和终态可以立即接管；
- 正文实际进入画布后才产生 `AssistantVisible`，状态行撤下与正文提交属于同一视觉事务；
- 旧正文、工具记录和完成分隔线先提交，再绑定新正文身份；恢复状态槽的首帧直接使用新标题和明细；
- commentary 正文完成后只在正文流已经 idle 且 Turn 仍运行时恢复状态行；final answer 和
  phase 未声明的正文不自行恢复，后续状态只能由明确活动事实请求；
- transport retry 可以暂时覆盖已显示正文，但不释放、替换或重复提交正文；
- retry、supersede 和 replay 的迟到旧事件不得重新取得画面；
- 只有唯一 Turn 终态可以清空 timer、retry、工具和审批 lease 并释放下一轮执行边界；用户问题上屏不受该执行边界限制。

中断和输入必须保持以下语义：

- `/v1/turns/interrupt` 的 `204` 只确认中断已登记，不表示 Turn 已结束；创建竞态中的 404 只能在
  有界窗口内复用同一 `request_id` 重试；
- `Ctrl+C` 由当前交互表面优先处理取消；主输入区有草稿时先清草稿。空草稿时，活动任务
  幂等请求中断并保留执行门，重复按键不升级为退出；只有空闲时单次按键直接退出。
  本地中断提示、活动尾部收起和动画隐藏同步完成，不等待控制回执或输入对账；
  旧轮迟到事件不得恢复活动画面，本地展示变化不得释放远端执行门。
  提交前的本地准备由当前根执行任务拥有，取消须停止其同步 Hook 并完成清理；冻结请求
  开始交付后只请求远端中断。尚未开始远端提交的本地会话继续保留创建意图，不能仅因
  本地轮次已开始就把下一次提交改为续用会话。取消后的 Hook 状态不进入稳定记录，
  无输出的成功 Hook 只使用延迟显示的临时活动行。
  任务启动和收尾期间不得因中断回调未消费而误判为空闲。空草稿 `Ctrl+D` 可以直接结束
  本地观察并退出，不等待远端终态；本地退出不得视为远端终态、启动下一 Turn、重复提交输入
  或自动重投未知输入；
- 活动 Turn 中的 `Esc` 冻结当前 pending steer，立即按 FIFO 合并为用户问题上屏，并从队列
  展示中移除；本地输入账本继续保留消息身份与交付状态。迟到的接收确认归入旧 Turn，并原位
  更新待执行问题；旧轮权威终态及必要对账完成后，才执行可重投输入，不重复上屏。
  Esc 的提交提示立即显示在旧轮内容之后、新问题之前；终态到达时不重复追加提示。
  迟到确认归入旧轮的输入仍放在该提示之前，保持旧轮收尾与新问题的展示顺序。
  TUI Runtime 为已上屏的待执行问题持有前景等待租约，与上屏在同一视觉事务接续动画；
  旧轮的迟到投影和清理不能释放该租约。新轮表面接管时沿用动画相位和从上屏开始的计时，
  正文或审批可直接接管；提交撤销、对账后无可执行输入或启动失败时释放，不遗留活动槽。
  保留 Tab 队列及正在编辑的草稿；归属不明的输入不得自动重投，`Ctrl+C` 不设置自动提交意图；
- 空闲普通文本的 Tab 与 Enter 均提交 Turn；活动 Turn 中 Enter 尝试 steer，Tab 排入下一 Turn；
  排队文本只在出队后解析 slash 或 Shell 语义；
- 本地存在冻结请求时，冷恢复必须 attach 到目标水位并补写正文和终态后再解除执行门。

attach/replay 只归约历史事实，不启动历史工具的瞬时 timer。退出 replay 前必须按 `call_id` 对账客户端工具：
已收到结果的调用只收束投影，仅仍等待结果的调用可由当前进程接管；不确定状态保持 recovery
gate，不得重放副作用。

`OutputSession.close()` 先停止输出资源，再关闭 activity scope；两步均幂等，任一步失败仍继续
另一项。无活动画面的前端使用明确的被动实现，不创建伪状态。

## 工具、审批与 Effect

单个 Turn 的工具分派器拥有顺序执行任务和完成 mailbox；事件消费所有者在等待工具期间继续
处理输入确认、控制和远端终态，并归约工具异常。工具批次完整性、调用去重和 Effect 对账仍
经过原有账本。权威终态或观察结束时回收执行任务，完成本地清理后才交还输入调度。
空终端轮询的等待活动由 Harness 从实际执行开始配对释放，直接调用与嵌套调用共用此路径。

```text
model intent
  -> application tool contract
  -> execution policy
  -> approval when required
  -> durable effect preparation
  -> capability / infrastructure execution
  -> typed result
  -> protocol delivery and reconciliation
```

核心规则：

- 本地工具、provider 内置工具和 hosted tool 是不同边界，不通过字段猜测互换。
- 参数在执行前校验，第三方结果在 adapter 边界转换。
- Approval、Tool Call 和 Effect 各有稳定身份；`request_id` 只承担传输幂等。
- 审批只决定当前动作，不成为平台或服务端的全局安全策略。
- MCP 调用必须校验完整调用身份，并消费正式 Effect identity；缺失时不得本地合成权威事实。
- 外接 MCP 控制以运行实例、工作区和原始配置键定位；连接及工具路由由 infrastructure 的逐服务 owner 维护，资源栈必须在进入它的任务中退出。
- TUI 通过 Harness owner 的类型化快照与控制请求读取和管理外接 MCP；单服务目标、全量目标及取消导航彼此独立。菜单只产生单服务请求，直接命令显式选择全量；前端不读取 SDK 工具组或自行解析配置推断连接状态。
- 配置启用、连接状态和工具数量是不同事实。已观察到断线时撤下该连接的工具；清理未确认时保留资源所有权，不建立重叠连接。
- Harness 通过 MCP owner 的使用范围注入工具来源，根 Turn、子代理、Subscription、Review 与 Hook 共同持有冻结目录。runtime 原子记录逐服务引用并检查交互关闭；有引用时 stop/restart 返回 busy，补启动只进入后续目录。
- 全量 start/force 保留既有连接；本批 required 判定完成后才发布新增目录，失败只回收本批。最终关闭及工作区移交禁止新引用和迟到发布，等待消费者释放；失败资源继续由 Harness owner 持有并重试。
- 可选服务的前台等待预算由既有 runtime 与连接组归约，预算到期后启动任务继续归原 group 所有；重复预热借用同一启动，不重置期限。连接并发上限跨批次共享，关闭收束包括排队与预检任务。后续成功只加入新的工具使用范围。
- `infrastructure.mcp.catalog_cache` 是单 runtime 的内存派生缓存，按工作区、原始服务键、有效配置和 OAuth 凭据代际隔离，受容量、字节数与 TTL 限制。缓存不持有连接或后台任务，退休时清空；配置失效、认证变化和连接失败禁止继续复用。
- 缓存预览不改变连接就绪事实；其使用范围绑定启动 attempt 与完整目录内容版本，并持有同一关闭门禁。缓存移除免审批注解、采用 prompt 且不提供记忆选项，现有权限策略及已获授权仍由审批核心裁决；调用须等待原连接，并验证实时目录及凭据身份，变化时拒绝发送，不迁移或重放调用。SDK 请求排队期间同样检查缓存调用身份；请求异常且发送终态未知时，该约束保持到连接收束。实时目录继续由现有 OAuth 请求边界处理凭据刷新。
- Session grant 只在相同 Session、Environment、server、connector 和 tool 范围内复用。
- 交互审批只拥有待决请求和选择；决定提交后即锁定，终态由结构化事实投影。
- 外接 MCP elicitation 是绑定本地调用的输入交互。`agent.domain.mcp_elicitation` 定义不可变请求和响应，SDK schema 校验及消息分发属于 `infrastructure.mcp`；TUI 只编辑当前请求，既有 `ApprovalCoordinator` 统一持有排队、容量、取消及展示批次。该输入不经过审批核心、grant 或事实存储，不生成 AppServer 审批字段。
- 组合边界仅向具备表单和 URL 展示能力的 runtime 注入交互端。连接内工具调用串行绑定 session、turn、call 和 agent 身份，服务端请求具有独立本地输入 ID；SDK 接收循环继续处理取消和其他响应。等待期限包括排队时间，调用结束或连接关闭收束所属交互；调用异常后关闭连接，禁止迟到答案或自动重放。
- URL 交互由用户明确同意后交给既有浏览器 adapter；表单只接收有界普通字段。交互正文不进入审批历史或客户端协议诊断，SDK 双向消息日志由连接资源栈过滤。
- 外部效果成功但本地提交未知时进入 reconciliation，不伪装成失败或自动重放。
- 不可重放效果不得由接管 actor 自动重试；可重试效果必须有明确幂等保证。
- `/v1/tools/results` 只发送正式协议字段，不携带工作区、Sidecar 或 UI 私有状态。
- CLI JSON 输出使用 ASCII 转义保存完整 Unicode 值，避免 Windows 非 UTF-8 管道因 emoji
  编码失败而中断工具交付；JSON 解码后还原原始文本，此规则独立于线上 NUL 投影。
- 工具结果投递前在既有本地执行账本保存原始结果与冻结请求，普通读取工具也使用此路径。
  取消必须等待已完成结果的落盘收敛。协议 SDK 统一投影可见 NUL，并保持参数和身份不变；
  工具交付层拥有补交重试，明确的服务端 `retryable=false` 优先于 HTTP 状态。
  结果按紧凑 UTF-8 JSON 预算预检：完整信封 16 MiB、普通内容 2 MiB、单个内联图片解码后
  8 MiB；图像编码在冻结请求前完成，补交不改写内容。不可重试交付错误保留原因和追踪标识，
  TUI 停止自动 attach，保持恢复门禁直到显式重试或退出，不合成远端终态。
- 回放先查询远端：已收到或调用已终结则收束；仍等待且本地有确定结果则补交原请求，
  不再次执行工具；未知效果按既有 reconciliation 处理。本地结果随执行账本保留，不能覆盖远端终态。

## 持久化与恢复

| 事实                 | 所有者                                                    | 恢复原则                                  |
|----------------------|-----------------------------------------------------------|-------------------------------------------|
| Run、Command、Event  | `agent.stores.runs`                                       | 幂等写入、单调事件、终态不可离开          |
| Remote Turn request  | `agent.stores.runs`                                       | 网络前冻结，按原坐标 attach/replay        |
| Agent graph、mailbox | `agent.stores.agents`                                     | 活动投递可恢复，消息身份稳定              |
| Session cursor       | `agent.stores.sessions`                                   | 只保存本地会话索引和分支事实              |
| Transcript           | `agent.domain.transcripts` + `infrastructure.persistence` | 值契约与 IO 分离，损坏可观测              |
| Approval             | `agent.stores.approvals`                                  | 首个决定权威，重复请求幂等                |
| Effect               | `agent.stores.effects`                                    | prepared、committed、unknown 等事实可对账 |
| 工具结果证据         | `agent.stores.effects` 的同一执行账本                     | 按 cid、sid、call_id 保存并补交原请求     |

恢复只从持久事实和安全点开始。Redis、当前连接、前端缓存和日志都不是 authority。已提交事件
不得丢失，未确认效果不得重复执行，无法确定的结果必须显式对账。

## 基础设施

`infrastructure/` 按外部变化来源分组：

- `config/`：配置 schema、分层、偏好、信任和路径契约；
- `platform/`：进程、Sandbox、Shell、信号、编码和平台差异；
- `workspace/`：工作区命令、补丁、diff 和运行资源；
- `mcp/`：MCP session、目录、调用和结果适配；
- `persistence/`：Transcript 和会话索引的具体存储；
- `services/`：服务 owner、健康、本地工具服务、Turn 环境和配置宿主；
- `skills/`、`hooks/`、`sidecars/`、`update/`：对应外部资源的适配与生命周期。

外接 MCP 的 `infrastructure.mcp.stdio_transport` 负责解码前的有界协议帧与 SDK 消息转换，
`infrastructure.platform.stdio_process` 复用 SDK 公开的跨平台进程启动和进程树关闭能力。
`ExternalMcpGroup` 的逐连接 owner 在同一任务内进入和退出传输及 session 上下文；HTTP
初始化重试必须在旧尝试完全关闭后重建，共用上层启动期限，不重试已进入目录读取或工具调用的会话。

外接 MCP OAuth 的身份、凭据快照、绝对过期时间和无机密状态位于
`agent.domain.mcp_oauth`，访问契约位于 `agent.ports.mcp_credentials`。
`infrastructure.mcp.oauth_credentials` 拥有凭据版本、恢复和逐目标跨进程事务；
`infrastructure.platform.credential_vault` 只适配系统凭据库，不持有 MCP 连接或发起授权。
显式登录、退出及本地状态读取由 `agent.application.mcp.oauth` 协调存储和
`agent.ports.mcp_oauth` 授权端口；CLI 解析选择、展示结果并提供显式手动输入。
`infrastructure.config.mcp_oauth` 校验 OAuth 配置及显式认证冲突；
`infrastructure.mcp.oauth_adapter` 拥有单次发现、注册和授权码交换的 HTTP 客户端，
`oauth_callback` 拥有该次登录的 loopback 监听、连接任务和一次性回调结果。
平台浏览器启动由 `infrastructure.platform.browser` 适配，均在组合根注入。
显式 `login --manual` 通过 `McpOAuthCallbackInput` 借用一次隐藏输入，不自动启动浏览器；
`frontends.terminal.oauth_input` 拥有输入提示和有界编辑状态，
`infrastructure.platform.hidden_input` 负责平台终端模式、未完成序列的输入上限及恢复。
两种回调入口由同一接收器校验地址、state 和 issuer，只消费一次结果；授权 adapter 在
交换令牌前取消并收束隐藏输入。输入不导航、不回显、不保留历史，所有终态注销
读取监听、丢弃未消费输入并恢复原终端模式；期限继续由登录用例统一管理。
登录在浏览器等待期间释放凭据锁，保存时校验开始授权前读取的 generation；退出登录
留下新版本墓碑，迟到的登录结果不得恢复已删除凭据。只有持久提交完成才能报告登录成功。
查询中的本地凭据状态不代表实时远端认证状态；凭据不进入展示事件、日志或模型上下文。
运行时的 `infrastructure.mcp.oauth_runtime` 为每个适用的 Streamable HTTP 连接创建
HTTPX 认证适配器，组合根注入与 CLI 相同命名空间的凭据存储。每个请求重读当前版本；
显式 Bearer/Header、stdio 和 SSE 不查 OAuth。空记录允许匿名请求，不要求系统凭据库可用；
已有凭据不可读时显式失败。运行时不发起交互登录，不重放 401/403 或跟随认证重定向。
过期刷新在单目标锁内重读、持久标记消费、交换和提交；标记期间没有可重用的旧令牌。
网络结果不确定、崩溃或保存失败留下 `refresh_uncertain`，明确拒绝继续刷新直到重新登录。
已发送的刷新在调用方取消后仍完成有界交换和保存；锁等待可取消。响应只能失效其使用的
凭据版本，不能覆盖并发登录或刷新。`agent.domain.mcp_authorization.McpAuthorizationStatus`
统一配置类型、本地凭据状态、版本和最后请求观察；`McpServiceSnapshot.authorization`
承载该无机密事实。凭据替换或退出后清除旧认证结论，迟到响应不得标记较新凭据。
显式状态查询由既有 runtime 读取本地凭据并按配置身份合并，不额外探测网络。
CLI 与 TUI 共享展示和恢复提示，TUI 不读取凭据存储；本地存在凭据不代表远端认证已通过。
连接 owner 撤下失效目录并释放 SDK 资源，已结束的 owner 会唤醒等待中的工具调用。
认证不会生成工具审批 grant，Turn、子代理、Hook 和 Subscription 继续借用同一目录。
组合边界注入配置根与状态根，凭据命名空间绑定两者、原始配置键和完整服务 URL；恢复的
快照还绑定 issuer、resource 和 client_id，认证适配器消费令牌前必须验证此绑定。

机密只存于系统凭据库的独立不可变记录。状态根下 `mcp/oauth/` 的 SQLite 索引仅保存
generation、片段位置、摘要和清理事实，另一个逐目标 SQLite 事务负责跨进程互斥。
保存先持久登记待写记录，再写机密，最后原子切换活动版本；切换前失败保留旧记录，切换后
清理失败保留恢复线索并报告失败。恢复时清理未提交及已退休记录，不能把缺片或损坏视为
未登录。退出先提交递增版本的墓碑，再清除机密；清理完成才报告成功，迟到写入按旧版本拒绝。
调用方不能在运行中删除锁文件或把索引当作可随意清除的缓存。

凭据事务只允许进入上下文的任务使用，退出关闭锁；同步凭据 IO 在线程中完成后才释放锁，
不遗弃仍会写入的后台线程。刷新用例负责网络期限及取消后的令牌轮换收束。
凭据查询只返回 `McpOAuthCredentialView`，展示使用无机密的认证投影；持有快照不表示
远端认证刚刚通过。令牌、client secret、
授权码和原始后端异常不得进入日志、模型上下文或配置展示。首版仅保存公共客户端信息，
不接受 client secret；系统后端不可用时明确失败，不选择插件或明文文件回退。

本地进程输出以字节进入 `infrastructure.platform` 的统一解码生命周期；stdout 与 stderr
分别持有增量状态，系统读取块不构成字符边界。只有完整字符或 EOF 收束后的文本才能进入
workspace 和 frontend，展示层不得再次猜测进程输出编码。

Sandbox sidecar 的父控制终端隔离由 `infrastructure.platform` 在启动时建立：Windows 使用
无控制台启动，POSIX 使用独立会话；标准输入、协议输出和诊断 stderr 经各自管道传递。
命令中断和关闭经 sidecar 协议交付，交互命令的 PTY 由 sidecar 单独创建，不能依赖前端终端的
进程组信号。正常关闭和父进程退出造成的 IPC 断开均须收束 sidecar 及其命令进程。

进程管理器独立持有后台命令及原始 `cid/sid/turn_id/call_id`。进程退出并收束输出后发布只读
完成快照；模型轮询消耗的增量缓冲与展示缓冲分离。完成事实按进程会话容量有界保留，已退出
会话的资源移除不立即删除完成快照。TUI 按所属会话、进程身份提交一次命令完成记录，普通
历史、transcript 和复制内容使用同一份保留输出；工具等待取消不等于后台进程退出。

`MIND_HOME` 是配置根，拥有 `config.toml`、用户规则和 Hook 配置。`MIND_STATE_HOME` 是运行
状态根，拥有 history、sessions、reports 和本地 SQLite；未设置时才默认使用
`MIND_HOME`。配置文件只要求可读，状态根必须可创建、可写并支持 SQLite 文件锁。显式状态根
失败时必须中止启动，不得回退到其他账本。

客户端统一在状态根的 `runtimes/<组件>/<平台>/<版本>-<摘要前16位>/` 下管理可选运行时。
`tool-service` 与 `cua` 共用清单协议、下载校验、跨进程锁和同卷原子发布流程，
各自拥有版本记录和安装锁。安装器在进程内固定已校验的入口，升级不覆盖正在使用的版本。
客户端构建不打包工具服务。打包入口在确认首次下载或显式升级时查询清单，正常启动复用
已校验的本地版本。源码入口直接启动服务模块，诊断只读查询当前版本。

本地工具服务独立管理日志及工具默认输出。存储根依次取 `HELIX_STORAGE_ROOT`、`HELIX_HOME`
和 `~/.helix`，不从宿主配置根或状态根派生。宿主启动服务时保留显式配置，独立启动
遵循同一规则。服务在根目录下使用 `storage/` 和 `storage/outputs/`，不迁移旧目录。

内置配置宿主只负责配置 HTTP 页面、路由和进程内生命周期；配置事实仍由
`infrastructure.config` 所有。`npm/` 只负责 launcher、平台包、产物同步和发布，不参与 Python
运行时或协议。两者都不得取得本地执行状态所有权。

## JavaScript Sidecar

JavaScript REPL 是本地执行能力，稳定工具名为 `js_repl` 和 `js_repl_reset`。Application 负责
参数、授权和结果投影；Harness 负责会话生命周期；`infrastructure.sidecars.javascript` 负责
进程、私有 IPC 和固化资产；`sidecars/js_repl` 只保存随产品发布的运行时文件。

Sidecar 必须满足：

- 执行端口与会话生命周期端口分离，由组合根注入；
- Provider 按 `session_id` 隔离会话，并冻结工作目录和 `sandbox_mode`；
- 每个安全信封拥有独立 Node 进程，同一会话内执行按 FIFO 串行；
- 权限信封变化、超时、取消、reset、close、EOF 或协议错误均关闭原进程；
- 私有 JSONL 帧在边界完成类型、字段、身份、关联和大小校验；
- 嵌套工具提案必须重新经过工具可见性、schema、审批和 Effect 链；
- Cell 超时只累计没有宿主委托任务的执行时间；工具与审批等待使用各自生命周期，取消会回收
  未完成委托与无人等待的审批，不能留下孤立交互卡；
- Sidecar 私有状态不得进入线上协议、Transcript 元数据或前端状态；
- 固化的 kernel 与 vendor 资产不得重写，构建和测试以固定散列验证完整性；
- wheel、源码分发和独立可执行包均包含完整资产，路径不依赖当前工作目录。

## 原生桌面 Sidecar

桌面能力通过 `agent.ports.desktop` 的具名观察结果、执行端口和生命周期端口接入。
`infrastructure.sidecars.desktop` 独占原生进程启动、私有 IPC 与外部载荷校验；
`sidecars/cua_windows` 保存 Windows 原生实现，`sidecars/cua_macos` 保存 Swift 原生实现。
平台引用不向上泄露原生句柄。
窗口列表、控件树和图片为观察结果，不构成用户授权或线上状态。

组合根创建 `DesktopRuntime`，注入惰性平台工厂并分离执行与生命周期端口。Harness 按 `sid`
持有会话及冻结的工作目录、权限信封；信封变化、reset、取消和关闭后旧引用失效。根会话、
子代理、后台会话隔离引用，进程内桌面操作使用共享 FIFO 锁。原生输入由独立释放守护
进程持有操作级会话互斥锁；父进程异常退出时先释放登记的按下状态，再放开互斥锁。
Application 的单一 `computer` 工具负责严格参数、授权与结果投影，不直接操作平台 API。
`features.computer` 与 `features.js_repl` 默认开启，显式关闭时不注册对应工具。
注册不启动原生进程，首次获准调用才创建资源。组合根把用户状态根下的
`runtimes/cua` 注入惰性工厂；安装 adapter 通过协议客户端查询独立 CUA 清单，复用下载、
进度和跨进程文件锁。原子发布完整版本后才启动进程，安装时间不占原生 IPC 请求时限。

桌面审批复用本地审批队列与事实存储，绑定会话、轮次、调用和参数；本地 `computer` 类别
不扩展线上审批协议。文件系统写权限不构成桌面授权，显式完整权限预设沿用现有授权语义。
JS 通过现有 `host.tool` 重新进入工具可见性、schema、审批和 Effect 链；图像与观察元数据
共同经过既有结果投影，固化 kernel 不变。桌面 reset 与 JS reset 各自清理自己的会话；
根会话结束、子代理关闭和宿主退出由现有 owner 清理两者，adapter 不自行注册工具。

同一实例的请求串行交换。握手验证版本、平台、能力与坐标单位；响应在返回端口前完成
字段、关联、数量、尺寸和类型校验。取消、超时、EOF 或协议错误关闭原生进程，禁止自动
重放请求。窗口与观察引用只属于创建它们的进程；跨进程、跨会话不可复用。
原生会话拥有窗口生命周期跟踪、有界观察缓存及该观察的 UIA / AX 控件引用；不缓存截图副本。
观察校验通过同一端口及串行 IPC
执行，adapter 不复制原生身份或缓存状态。只读校验不构成输入授权，也不保证后续状态不变。
捕获设备由原生会话惰性创建并在关闭时释放，帧池和图像资源由单次捕获拥有。
每次输入只消费一次最新观察。原生层检查窗口身份、位置、DPI 和输入租约。
物理指针与键盘输入保留前台和命中校验。观察已识别键盘焦点时，按键前及文本分段之间
还要核对焦点控件，避免在同一窗口误投。控件定位复核存活、可用性、名称、自动化标识和位置。

只有原生观察明确声明动作的节点才可以接受 `invoke` 或 `set_value`。二者沿用单次审批、
活动与独占租约，原生层在提交前核对控件身份、窗口归属和实际能力，通过 UIA 或 AX 直接调用，
不主动激活窗口、移动指针或自动转为物理输入。可写非密码文本框的原值摘要由观察独占，
内容变化时拒绝覆盖。读回只报告是否与请求文本一致，不跨进程传递原值、摘要或读回正文。
每次提交后都需重新观察应用状态，未确认的操作不得自动重放。

原生会话、单轮桌面活动和单次输入分别管理资源。`TurnContext` 为每轮创建独立的
`DesktopActivity`，直接调用和 JS 嵌套调用共用。首次获准执行时 Harness 登记收尾。
有输入能力的原生进程从首次桌面请求开始在各屏显示柔光和顶部退出提示，并持续跟随指针，
跨观察、模型等待与审批保持。覆盖层不激活、点击穿透并排除捕获。Windows 由活动持有
代理指针与系统光标方案守护，最后一个活动退出后恢复方案。macOS 用穿透光晕跟随前台应用
的系统光标。目标线程的光标显示计数、按下记录和输入互斥锁仅覆盖实际输入。

用户按 Esc 退出当前桌面活动，原生层立即锁停并收起提示，正在执行的动作释放按下状态。
普通鼠标移动、其他按键和代理自身发送的 Esc 不触发退出。停止决定保留到本轮结束，
排队、切换权限或 reset 都不能恢复控制。工具调度排空后，流式执行者在所有退出路径关闭
本轮活动，Harness 通过私有 `end_activity` 释放监听和覆盖层、作废观察，保留进程及窗口
引用。收尾失败则回收进程。前端的相邻调用分组不拥有原生资源。

Windows 发布目录为自包含 x64 运行资产，R2 独立归档保存完整运行库；主 wheel、源码分发和
独立包不携带原生运行库。AppServer 拥有组件发布清单与签名下载地址，客户端拥有本地安装与缓存。
缓存按平台、版本和摘要隔离，完整校验后原子发布；同进程工厂固定已校验版本，升级不覆盖旧目录。
网络不可用时允许复用完整的上次安装；服务端拒绝、清单不匹配或缓存损坏必须显式失败。
缓存与原生会话生命周期分离，退出会话不删除运行库；安装器只回收持锁的私有暂存目录。
macOS 实现遵循同一端口与协议，平台能力、坐标和权限差异留在 adapter 与原生层。
macOS ARM64 运行资产为独立签名 app bundle；安装 adapter 验证 bundle 身份、Mach-O 架构、
Deployment Target、执行位及签名，缓存固定为 `macos-arm64`。TCC 由操作系统决定，不能由
Application 审批替代；权限变化后重建会话以重新握手。原生层在每次观察和输入时再次探测权限。
macOS 观察使用逻辑屏幕点，图片坐标按同次实际像素宽高映射；AX、ScreenCaptureKit、CGEvent
和 AppKit 对象均留在 Swift 进程。输入守护持有用户级文件租约和按下状态，
父进程退出时释放后结束。无法及时取消的系统调用由原生截止时间与宿主进程回收共同终止。

## 可观测性

业务代码只调用 `observability` 的结构化入口，不直接创建标准库 logger，不吞异常，也不以日志
文本作为协议。事件按可用范围携带 session、run、线上坐标、command/effect identity、环节、
结果类别和异常来源；正文、凭据、完整工具输出及未筛选载荷不得进入日志。

可观测性只投影事实，不拥有重试、取消、审批或终态决定。

## 扩展与验收

新增或替换能力时：

1. 先确定状态所有者、生命周期和依赖方向。
2. 判断职责属于 domain、application、harness、adapter 还是 frontend。
3. 优先复用现有端口；只有出现真实可替换边界时才新增端口。
4. 由组合边界注入实现，并删除动态发现、旧字段、旧路径和备用回退。
5. 同步受影响的正式协议、稳定文档和契约测试。

禁止创建无明确所有者的聚合 `core`、`common`、`shared` 或 `utils` 层；禁止前端复制协议
reducer、Run 状态机或 Effect 对账；禁止测试替身扩大生产公开面；禁止让 Sidecar、配置宿主或
npm workspace 取得运行状态所有权。

跨边界变更的准出条件：

- 职责、依赖、状态所有权和关闭顺序可由代码直接确认；
- 新路径覆盖完整用例，被替代路径和回退已经删除；
- Command、Event、Effect、Approval 和线上身份保持稳定；
- 受影响的 CLI、TUI、MCP 和 Subscription 入口使用同一应用语义；
- 协议变更同步更新服务端正式契约、schema、client 和契约测试；
- 持久事实可以驱动恢复，未知 Effect 有明确对账路径；
- 包边界审计、定向行为测试和发布检查按 `AGENTS.md` 通过。
