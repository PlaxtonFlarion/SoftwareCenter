# 订阅模式

远程任务在本机 Eidos 执行。用 `pika agent listen` 或 `/listen start` 接收任务，
在 `/mailbox` 中选择 **Run**。自动执行默认关闭。[本地执行](../README.md#本地执行)
和[云工具](#云工具)都可以在未启动订阅的情况下使用。

## 部署配置

准备好本地 Eidos 和可用的模型。监听器只接受本地内核，设置了 `EIDOS_SERVER_URL` 时请先取消。
模型地址、模型密钥和推理配置留在客户端，订阅握手只发送设备与版本信息。
在 `/preferences` 的 **Service** 中设置部署的 HTTPS 服务源，默认使用 `https://api.appserverx.com`。
部署环境变量 `RUNTIME_SERVICE_DOMAIN` 优先于用户配置 `service.domain`。订阅与云工具使用同一服务源。
服务源不能带路径、用户名、查询参数或片段。仅本机回环地址支持 HTTP。
网页入口及 WebSocket 必须与服务源的主机和端口一致。

| 客户端环境变量 | AppServer 配置 | 用途 |
| --- | --- | --- |
| `AGENT_CLIENT_TOKEN` | `AGENT_CLIENT_SECRET` | 订阅会话开通与恢复，监听时必需 |
| `RUNTIME_SERVICE_SECRET` | `SHARED_SECRET` | 仅启用请求签名的部署需要 |

客户端缺少对应凭据时会停止该类请求。不要将管理员令牌、长期密钥或媒体票据写入客户端分发包。
本地运行记录首次打开时会在事务内按已保存请求重建会话与审查索引。请求无效时整个事务回滚。
此操作仅处理本地数据库，不升级旧会话或旧事件。

## 云工具

本地配置页 **Tools** 下的 **Perf Engine** 和 **Sandbox Cloud** 默认关闭，按需勾选并保存。
也可编辑用户配置 `~/.pika/config.toml`，项目配置不能开启这两个开关。

```toml
[hosted_tools.groups]
perf_engine = true
sandbox_cloud = true
```

1. 通过 `/web connect` 取得设备主密钥，用它作为 Bearer 凭据调用 `POST /v1/agent/keys`。
   例如传入 `{"caller_tag":"pika-cloud","scopes":["cloud.perf","cloud.sandbox"],"expire_sec":86400}`。
   只申请所需组，不混入 `tasks.*` 权限。
2. 仅把响应的 `key_id` 提供给运营方。运营方须单独授权压测项目和模板、沙箱及联网范围。
   未开通时 `/mcp` 返回 403。撤销时由设备持有者调用 `DELETE /v1/agent/keys/{key_id}`。
3. 将返回的 `token` 通过环境变量 `PIKA_CLOUD_TOKEN` 注入启动客户端的进程。
   设备主密钥、订阅凭据和模型密钥均不能代替云工具子密钥。不要把令牌写入 TOML 或链接。
4. 启动客户端，在 `/mcp` 检查 `cloud` 服务。启用工具组时请勿手动注册同名服务。
   Eidos 通过 Streamable HTTP 直连该服务源的 `/mcp`，无需保持监听。

| 开关 | 可见工具 |
| --- | --- |
| Perf Engine | `perf_cloud_start`、`perf_cloud_status`、`perf_cloud_result`、`perf_cloud_cancel` |
| Sandbox Cloud | `sandbox_cloud_start`、`sandbox_cloud_status`、`sandbox_cloud_terminate` |

创建、取消和终止操作配置为请求审批。创建时使用唯一的 `request_id`，
遇到网络超时要用原标识和原参数重试，以免重复启动资源。

## 先判断是不是这页的范围

适用于已有远端任务来源、需要持续接收任务的场景。只在本地输入目标时，直接使用[交互模式](interactive-mode.md)，无需启动监听器。开始前确认订阅服务地址与认证配置可用。

## 怎么读这页

**最短操作路径**：运行 `pika agent listen` → 用 `/listen status` 确认 ready → 用 `/mailbox` 查看新消息 → 选择消息并 Run → 检查执行结果。

停止接收新消息用 `/listen stop`。停止监听会保留本进程中的待处理消息；退出进程会丢失临时收件箱，Auto-run 也不会带到下次启动。协议接入者继续阅读[协议时序](#协议时序)与[恢复与重连](#恢复与重连)。

## 在 Web 中操作设备

1. 在客户端执行 `/listen start`，或从终端运行 `pika agent listen`。
2. 输入 `/web connect` 打开本机连接中心（默认 `http://127.0.0.1:37300/agent`）。连接成功后会显示设备 API Key；支持显示、隐藏和复制。尚未取得密钥时页面提供启动命令与连接状态。
3. 点击打开网页版的按钮，把密钥粘贴到连接窗口。之后在客户端使用 `/web` 可直达当前服务端的 `/chat` 对话页。
4. 在 `/mailbox` 开启 Auto-run 后，Web 提交的任务会自动开始；未开启时仍需在客户端选择 Run。

客户端主动连接 AppServer 的订阅服务；浏览器只访问同一 AppServer，无需暴露用户电脑的入站端口。
公司内网部署要求浏览器与客户端均能访问该部署。服务器可访问公网本身不代表外部浏览器能访问公司内网。
客户端与服务端必须同步使用当前协议。`/web` 使用服务端在开通或重连时返回的 `web_url`。
`/chat` 链接可以携带 `brand_name`、`brand_icon`、`welcome_text` 和 `page_title`，
每个参数最多出现一次且值不能为空。客户端保留原始链接，拒绝其他查询参数和 URL 片段。
没有地址时客户端会提示检查监听。`/web connect` 的地址来自本机配置服务。

设备 API Key 由 AppServer 签发、客户端展示；订阅重连复用有效密钥。密钥换取浏览器 HttpOnly 会话，
不放入 URL 或浏览器本地存储。页面每 3 秒读取本机状态，客户端持续同步并重试暂时不可用的配置服务；
长时间没有更新时显示状态待确认。

订阅服务保留消息与交付状态，客户端和本地 Eidos 管理执行会话。Web 新建会话时不继承客户端之前的对话历史。
继续对话沿用原 cid/sid，并为新一轮分配独立 turn_id。Web 可查看实时进展、
折叠工具步骤、上传图片或文件、提交停止请求和当前审批决定。附件沿用现行图片与文件协议，
可以只发送附件；原生音视频不属于当前输入协议。权限仍由客户端控制；特殊结构化输入或超长确认内容
会提示回客户端处理。停止正在运行的任务时，客户端向本地内核提交中断请求，
等待执行终态后再回报结果。中断请求已接收不代表任务已停止。若任务先完成，仍显示完成。
尚未开始的任务可直接取消。审批送出后也需等待客户端确认，不把提交成功显示为执行成功。
审批协调器同步有界已处理记录，服务端将确认结果保存在对应消息中，刷新页面后仍可查看。
客户端临时收件箱仍不跨进程保存；退出客户端后的未结算任务不能保证自动继续。

## 模式定位
`agent listen` 会启动普通 TUI，并在同一进程内开启远端请求监听器。

- `exec` 或交互会话：本地主动发起请求，再等待本轮执行结束
- `agent listen`：保持普通 TUI 交互，同时通过长链路接收服务端下发的任务
- `/listen`：打开带当前状态的监听器菜单，选择启动或停止
- `/listen start|stop|status`：直接启动、停止或输出同一个监听器的状态
- `/mailbox`：查看消息摘要，运行、删除或展开单条消息，并管理会话级 Auto-run

入口关系：
- CLI 参数层面，`agent listen` 与 `exec` 是同级互斥入口
- 运行时层面，listener 作为 TUI 会话拥有的后台任务启动和停止

一句话理解：

- `exec` 和交互会话是本地主动请求
- `agent` 是本地订阅，等待服务端推任务

## 启动流程
当执行：

```text
pika agent listen
```

本地会按下面的顺序进入监听模式：

1. 启动普通 TUI
2. 构造 `AgentConfig`
3. 生成稳定 `device_id`
4. 调用 `/v1/agents/open`
5. 从响应中提取 `session_id / ws_token / resume_token / ws_url`
6. 建立 `/v1/agents/ws` 长链路并发送 `hello`
7. 把服务端请求加入当前进程的临时收件箱

收件箱数量显示在现有单行 footer 中，不增加画布高度。`/listen` 菜单把 `ready`、
`starting` 或 `stopped` 放在标题行，菜单项只负责选择启动或停止。启动会在活动状态区
显示进度，直到收到服务端 `ready`，随后把稳定结果写入正文；停止使用相同的前台状态
交接。单条连接 15 秒内没有收到 `ready` 会主动关闭并进入现有重连流程；通过
`/listen start` 启动时，整体等待 30 秒仍未 ready 会停止本次监听并展示失败结果，
不会让 spinner 无限保留。停止监听只关闭传输，当前进程的待处理消息仍然保留。

`/mailbox` 的一级菜单把待处理数量、Auto-run 和监听状态放在标题行。选择消息后进入
`Run / Delete / Detail` 二级菜单；Detail 使用同一个 TUI Application 切换到全屏只读
正文，关闭后返回该消息的操作菜单。Delete 只删除本地内存消息和连接上下文，不向
服务端发送删除或拒绝事件。

启动时本地会带上这些身份信息：
- `agent_id`
- `device_id`
- `client_version`
- `platform`
- `arch`
- `hostname`

其中：
- `device_id` 是根据主机名、网卡地址、系统和架构做稳定摘要，不是随机临时值
- 服务端如果认为当前 `agent + device` 已有未释放会话，`open` 可能返回 `409`

## 协议时序
高层时序可以理解成：

```text
pika agent listen
  ↓
POST /v1/agents/open
  ↓
session_id / ws_token / resume_token
  ↓
connect /v1/agents/ws
  ↓
hello
  ↓
ready
  ↓
ping / pong
  ↓
task.dispatch
  ↓
加入本地临时收件箱
  ↓
task.received
```

几个关键消息：

- `hello`：本地首次握手，声明当前客户端版本和设备身份
- `ready`：服务端确认长链路已进入可用状态，并返回心跳与恢复相关参数
- `ping / pong`：链路保活
- `task.dispatch`：服务端正式下发任务
- `task.received` 表示任务已入箱。执行结果由 `task.completed`、`task.failed` 或 `task.cancelled` 报告
- `resume`：断线后告诉服务端，本地已经确认到哪个 `seq`
- `replay.batch`：服务端补发断线期间的历史消息

## 任务下发
订阅链路只接收和保存服务端任务，不在 WebSocket handler 中直接启动模型轮次。

任务正文、附件和可选的意图摘要、metadata 一起保存在内存中。
默认不会因为收到消息或执行 `/listen` 命令自动运行任务。用户可以从 `/mailbox`
手动 Run，或在该菜单中启用 Auto-run。

关键约束：
- 正文和有效附件至少有一项。图片使用内联 `data_url`，文本附件使用 `text`，不自动下载远端 URL
- 意图摘要可以为空
- 本地会先完成内存入箱，再发送 `task.received`，避免确认后未能保存消息
- `task.received.payload.disposition` 为 `queued` 或 `auto_run`；前者让调用方立即得到已入箱结果，后者让调用方继续等待任务启动和报告链接
- 收件箱只在当前进程内有效，退出或重新打开应用后不恢复
- Auto-run 只在当前 TUI 会话有效，不写入配置；退出后恢复为关闭
- Auto-run 只在监听器 ready 时工作，并通过 TUI 主循环一次执行一条，不在 WS 回调中并发模型轮次
- 已运行或删除的消息会从进程内收件箱释放，不保留本地历史副本

### 本地执行与回执

执行时复用本地轮次、权限和审批。每个 `call_id` 绑定一次提交。
客户端先发送 `task.started`，再以 `task.event` 回传正文增量和工具步骤。
进度按任务从 1 连续编号，工具步骤只携带工具名称和步骤 ID，省略参数、执行输出和思考内容。
成功时 `task.completed.payload.result` 携带完整答复，UTF-8 上限为 4 MiB。

服务端用 `task.control` 转发取消、审批和追加请求。追加内容只有在内核记录后才以
`task.input` 确认为 `committed`。明确拒收可重试，状态不明时返回 `uncertain`，不会自动再次提交。

## 恢复与重连
监听器会处理网络断开，并尝试恢复同一个订阅会话。订阅连接恢复与模型任务恢复是两件事：恢复连接不会把“已收到任务”变成“任务已完成”。

### 正常恢复
当 WS 因网络、超时或服务端抖动断开后，本地会：

1. 保留 `session_id / resume_token / last_acked_seq` 和任务去重记录，清除已使用的 `ws_token`
2. 立即清除当前连接的 ready 状态，避免 Auto-run 使用失效连接
3. 调用 `/v1/agents/resume`；首次握手失败或 ready 超时也先恢复，不重复使用旧握手令牌
4. 如果服务端返回 `resumable=true`，同时更新 `ws_token / resume_token`，复用原会话
5. 新连接建立后，把尚未处理的本地消息重新绑定到当前连接
6. 重连 WS 后发送 `resume`，尚未确认首条任务时也要发送水位 0
7. 核对 `resume.result` 和 `replay.batch`。只接受同一会话中紧随已确认水位的连续任务

只有 `task.dispatch` 和 `task.control` 分配任务序号。握手、心跳、回执和批次外层都使用
`seq=null`，处理完成后按批次内最后一条任务推进水位。空批次保持原水位。
恢复期间监听器会等待整个回放批次完成，再通知宿主订阅已就绪。
首次开通使用 `data.session.session_id`，恢复使用 `data.session_id`，并核对原设备身份或原会话身份。

正常退出、TUI 异常退出和 Ctrl+C 都会取消订阅 Supervisor。WS 由异步上下文管理，
Supervisor 退出时会等待连接上下文关闭；最终 Controller 清理还会再次执行幂等的
Listener 停止，避免后台长链路遗留到进程退出之后。

### 恢复失败后的回退
如果服务端认为会话已不可恢复：

1. 本地把状态标记为 `Resume Expired`
2. 再次调用 `/v1/agents/open`
3. 打开一个全新的订阅会话

同一进程恢复原会话后，客户端按原顺序补发未获 ACK 的进度与终态，复用原消息 ID。
若改为新会话，清除旧会话的待处理消息与未确认回执，防止串入新会话。

握手令牌只在发起一次连接时使用，客户端在握手开始时移除缓存引用。服务端在升级连接前
以 HTTP 401 拒绝过期或无效令牌，客户端随后先恢复会话，不循环重试该令牌。
恢复接口明确返回令牌失效、身份绑定不匹配或会话不存在时，清除本地恢复令牌并重新 open；
缺少恢复令牌也直接 open。新会话保留进程内任务去重集合，不自动重新执行已接收任务。
`resume_token` 默认有效期一小时，长期在线后若恢复令牌已过期，同样进入上述重开流程。

恢复请求遇到网络错误、超时、429 或 5xx 时保留会话与确认状态，按 2、4、8、16、30 秒
退避重试，后续间隔不超过 30 秒；拿到新令牌前不建立下一条 WS。客户端身份凭据无效、
其他不可恢复的 4xx、TLS 校验失败和协议解析错误会终止本轮监听。恢复等待和网络操作
随 Supervisor 取消退出，不保留并行的重连任务。

## 去重与确认
`agent` 模式同时维护两类确认信息：

- 已确认的服务端消息序号：用于断线恢复
- 已接收的任务消息标识：避免重放时重复入箱

因此要注意：
- `task.received` 解决的是“服务端知道你收到了”
- 本地去重缓存解决的是“本地不要把同一条任务加入收件箱两次”
- 它们不是一回事，不能混为“任务成功回执”

## 常见排障

### `/v1/agents/open` 返回 409
通常表示服务端仍认为同一个 `agent` 持有旧会话。

排查建议：
- 先确认是否已有另一台同标识实例在线
- 看服务端是否还保留旧会话
- 本地实现会等待 5 秒后继续重试，不会立刻退出

### 一直在重连
优先看这几类问题：
- 服务端地址或 `ws_url` 是否正确
- `X-Agent-Token` 对应的 client secret 是否匹配
- 网络是否允许 HTTP 成功但 WS 被拦截
- 服务端是否在 `ready` 前主动断链

### 可以连上但不执行任务
Auto-run 默认为关闭；需要自动消费时，从 `/mailbox` 开启。若消息没有出现在 footer
计数中，或启用 Auto-run 后仍未运行，再继续确认：

优先确认：
- 是否收到了 `task.dispatch`
- 下发的 `payload.message` 是否包含正文，或 `payload.attachments` 是否包含有效图片或文件
- 消息是否因为缺少必要的任务标识或会话标识被本地丢弃
- Listener 是否已经进入 ready

### 怀疑任务被重复执行
优先检查：
- 服务端是否重复投递了相同任务消息标识
- 本地日志里是否出现 `task.dispatch replay skipped`
- 断线恢复后是否发生了 `replay.batch`

## 和其他文档的关系
- [交互模式](interactive-mode.md)：查看 `/listen`、`/mailbox` 和普通对话操作。
- [产品背景与能力生态](architecture.md)：了解订阅、模型服务和工具的关系。
- [客户端架构](../ARCHITECTURE.md)：核对本地与远端的状态归属。
