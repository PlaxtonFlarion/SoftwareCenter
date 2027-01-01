# 交互模式

> 权威参考：本页维护全部 REPL slash 命令、参数和行为。README 与官网入口页只保留摘要和跳转链接。

运行 `pika` 后，会进入可持续对话的终端界面（TUI，也称 REPL）。普通文本用于描述任务，以 `/` 开头的命令用于管理模型、会话和工具。你可以在同一会话中反复补充要求，不必每次重新启动程序。

首次使用时，按提示登录，再通过 `/preferences` 配置本地模型。可以先输入一个只读检查目标，查看回复与工具记录，再提出具体修改。遇到审批时，先核对动作及目标，再决定是否允许。

## 先判断是不是这页的范围

本页面向持续对话、交互审批和会话管理。脚本或单次任务见[命令行参考](cli-usage.md#单次执行)。

## 怎么读这页

| 当前目标 | 常用入口 |
| --- | --- |
| 切换本地或云端、登录或退出 | [`/env`](#执行环境) |
| 切换模型或权限 | `/provider`、`/model`、`/effort`、`/permissions` |
| 新建、恢复或分叉对话 | `/new`、`/resume`、`/fork` |
| 看工具参数和完整输出 | `Ctrl+T` 打开完整记录 |
| 检查连接与可用能力 | `/mcp`、`/tools`、`/skills`、`/hooks` |
| 查某条命令的完整行为 | [指令索引](#指令索引) |

下文的 Turn 指一次任务从提交到结束的完整轮次；Session 指承载多轮任务的会话。中断请求发出后仍需等待本轮确认结束。

## 执行环境

`pika` 和 `pika resume` 启动时都会检查登录状态。有效凭据会自动复用，临近过期时自动续期。没有可用凭据时，选择以下方式登录。等待授权时按 Esc 取消本次请求并返回登录方式列表。在登录方式列表或重试页按 Esc 或选择 **Quit** 退出启动。如果 IDE 拦截了 Esc，点回运行窗口后可按 Ctrl+C。在重试页也可以直接按数字 2 退出。

- **Sign in with browser** 在本机浏览器授权。授权成功后可关闭浏览器，回到终端。
- **Sign in with device code** 在手机或另一台电脑打开终端显示的链接，输入短码并确认。终端自动继续，适用于 SSH 或无浏览器环境。

登录和 Cloud 都使用 **Preferences → Service** 的域名。`service.domain` 留空时使用内置服务。需要自定义时，可打开登录页显示的 Preferences 链接或在终端输入 `/preferences`，保存受信任的 HTTPS 域名，例如 `https://agent.example.com:8443`。地址不能带路径、查询参数或凭据。

登录前，客户端会检查该地址能否公开提供 Eidos 终端授权信息。如果显示 **Terminal sign-in unavailable** 和 HTTP 401，说明网关在用户登录前就要求凭据。请核对部署方提供的终端网关域名和端口，修正配置后选择 **Retry**。

首次登录后默认使用 **Local**，以后恢复上次的执行位置。终端底栏显示当前环境。等任务和消息队列清空后输入 `/env`，用方向键选择，按 Enter 确认，Esc 取消。

| 选项 | 执行位置 |
| --- | --- |
| **Local** | 本机 Eidos，使用本地工作区、模型与工具配置 |
| **Cloud** | 由 AppServer 托管的 Eidos，使用服务器的工作区、模型、权限与工具 |

选择 **Cloud** 后，终端复用当前服务的登录并显示 **Starting cloud environment…**。如果服务器正在唤醒，终端在 90 秒内自动重试握手。按 Esc 可取消等待，保留当前环境和草稿。取消等待不会注销已完成的登录。运行中的普通对话断线时，终端会尝试重新连接原线程并核对当前轮次，不重复提交任务。

连接验证通过后才记住选择。变更服务域名后，重启终端或用 `/env` → **Cloud** → **Reconnect** 按新域名检查登录。网络中断时不会自动转到本地执行。

切换执行位置或服务器会开启新对话。可在原环境用 `/resume` 找回历史。客户端按服务地址分开保存登录凭据、会话索引、转录和线程绑定。切回 **Local** 会保留登录；在 **Cloud** 中选择 **Sign out** 会撤销当前服务器的授权并切回本地。

云端只接收主动提交的任务和附件。不会自动上传本机项目、历史对话、模型密钥或本地工具配置。请留意底栏，云端的 `!` 命令在服务器执行。本机模型、权限、扩展和 Git 工作区相关菜单仅在 **Local** 可用。

## 启动与提示
进入交互模式后，客户端会持续读取输入，按轮次处理任务。

- 每轮输入框持续接收目标或 `/` 命令
- 会话会生成 `cid / sid`，用于链路追踪与调用元数据

终端窗口缩放后，界面会自动重排，无需按键触发；输入草稿和审批卡当前选项保持不变。

`/` 命令补全最多展示八个候选，换行计入实际高度。菜单优先展示当前选中项、输入框和校验提示。
空间充足时说明按列换行，窄屏下可移到选项下方，空间不足时会缩短文案或收起说明。
上下切换会让列表跟随选中项滚动。审批菜单在窄屏下仍区分本轮、严格审查和整个会话。

在普通多级菜单中，按 Esc 返回上一级并保留原选中项，在最外层按 Esc 关闭菜单。
例如，在 `/export` 编辑文件名时按 Esc 会返回导出方式列表，不会写入文件。
在 `/skills` 的启用管理页按 Esc 会返回技能菜单，已保存的开关设置继续生效。

输入 `@` 后可以搜索文件。结果更新后按 `Enter` 或 `Tab` 插入当前候选。
查询尚未返回或没有匹配项时，这两个键会保留草稿。要按原文发送，先按 `Esc` 关闭补全。
长文件名和目录优先展示有区别的部分，窗口只能容纳一项时会显示当前序号和总数。

一句话理解：

- REPL 是连续交互入口
- 工具范围由本地 runtime、外接 MCP 和本地工具服务连接状态共同决定

### 上下文余量

Turn 运行中且输入框有待排队草稿时，底部左侧显示 `tab to queue message`，右侧显示淡色的
`N% context left`，表示最近一次实际执行模型的上下文余量。空输入、空闲状态和 Turn 结束后
恢复普通状态栏，不显示右侧用量；快照仍保存在会话中。
客户端根据 Eidos 报告的有效窗口和最近用量计算余量，显示基线为 12,000 token。
该数值用于估算上下文预算，不能用于计费。客户端不会根据压缩事件推算用量，收到新用量报告后才更新快照。

新会话首次执行前可以显示 `100% context left`。执行后缺少可靠计数时隐藏用量。
窗口未知但累计用量可靠时可显示 `250K used`。切换会话或创建分支时只读取目标会话的本地记录。
窄窗口优先保留排队操作提示。计算方式见[上下文用量客户端契约](context-usage-protocol.md)。

### 完整记录与按键配置

内核明确通知模型请求将重试时，界面显示 `Retrying`，保留已完成的消息和工具结果。中断的正文片段会标记为失效。使用 JSONL 输出时，`response.superseded` 列出失效条目的 ID，重试成功后的正文使用新 ID。

普通工具在同一条记录中从 `Calling` 更新为 `Called`，失败、拒绝和取消会注明状态。
执行时仅指示符转动，人工审批期间暂停；工具返回结果后，模型等待由独立的回合提示承接。
中断时尚未收到结果的调用标记为结果未确认。完整参数和输出保留在会话记录中，恢复会话后
仍可查看；Shell 输出、补丁差异和 JavaScript 源码保持各自的展示形式。

前台命令执行时只在当前命令下预览最新一行。命令结束后，结果在原位置替换预览。
并行命令按各自的调用标识更新，按 `Ctrl+T` 可查看内核返回的完整输出。

`Ctrl+T` 打开完整会话记录。按键可以在用户 `config.toml` 或 Profile 中覆盖，
配置在下次启动时生效：

```toml
[tui]
raw_output_mode = false
scrollback_reflow_line_limit = 10000

[tui.keymap.global]
open_transcript = "f12"
toggle_raw_output = "alt-r"

[tui.keymap.chat]
interrupt_turn = "esc"
edit_queued_message = ["alt-up", "shift-left"]

[tui.keymap.composer]
submit = "enter"
queue = "tab"
toggle_shortcuts = "?"

[tui.keymap.editor]
insert_newline = ["ctrl-j", "alt-enter"]
move_word_left = ["alt-b", "ctrl-left"]

[tui.keymap.pager]
scroll_down = ["down", "n"]
page_down = ["page-down", "space"]
close = ["q", "ctrl-c"]

[tui.keymap.list]
accept = "enter"
cancel = "esc"

[tui.keymap.approval]
accept_once = "y"
decline = ["esc", "n"]
```

可配置上下文为 `global`、`chat`、`composer`、`editor`、`pager`、`list` 和
`approval`。`?` 打开的只读 Keyboard shortcuts 页面显示当前进程实际使用的完整映射；
运行时映射是启动快照，修改用户配置或 Profile 后在下一次启动生效。

值可以是单个按键字符串或字符串数组；数组中的项目是同一动作的替代键，空数组表示显式解绑。
两键 chord 写在同一个字符串中，例如 `"ctrl-x ctrl-t"`；等待窗口为 1 秒，期间按 `Esc`
取消。支持组合修饰键、`f1` 到 `f24`，以及方向键、Home/End、PageUp/PageDown 等命名键。
上下文配置优先于合法的 `global` 回退，之后才使用内置默认值；Profile 按动作合并，显式空数组
不会被用户层默认值补回。

启动校验会拒绝同一或重叠上下文中的重复绑定、chord 前缀遮蔽、固定取消/退出键覆盖、
可能成为 AltGr 文本输入的 `Ctrl+Alt+字符`，以及会吞掉普通输入的 printable key。
TUI 在 raw mode 生命周期内按 Codex 的策略启用增强键盘协议，使 `Ctrl+M/Enter`、
`Ctrl+I/Tab`、`Ctrl+H/Backspace`、Shift 修饰键和 chord 第二键的 Alt 修饰保持独立；
退出或临时进入 cooked mode 时会成对恢复终端状态。iTerm2、Ghostty 和 tmux xterm 使用不报告
Release 的兼容模式，tmux csi-u 同时启用 modifyOtherKeys 2；WSL 的 VS Code 终端默认禁用，
可用 `PIKA_TUI_DISABLE_KEYBOARD_ENHANCEMENT=false` 显式覆盖。其他不支持增强协议的终端继续
使用可区分的旧式按键，增强协议专属别名不会错误触发其他动作。
菜单、审批、排队提示、footer 和帮助页均从同一运行时映射生成快捷键标签。

各上下文可配置的动作名如下：

- `global`：`open_transcript`、`copy_last_response`、`toggle_raw_output`、`clear_terminal`、
  `transcript_page_up`、`transcript_page_down`，以及供 `composer` 使用的
  `submit`、`queue`、`toggle_shortcuts` 回退。
- `chat`：`interrupt_turn`、`edit_queued_message`。
- `composer`：`submit`、`queue`、`enter_shell_mode`、`previous_completion`、
  `toggle_shortcuts`、`history_search_previous`、`history_search_next`。
- `editor`：`delete_line`、`delete_backward`、`delete_forward`、
  `delete_word_backward`、四向移动、`insert_newline`、
  行首/行尾、单词左右移动、`delete_word_forward`、`delete_to_line_end`、`yank`。
- `pager`：上下滚动、整页/半页滚动、首尾跳转与关闭动作。
- `list`：确认、toggle、alternate、上下/左右/翻页/首尾移动、查询删除与取消动作。
- `approval`：详情展开、当前项确认、上下移动及各类正式审批 decision 动作。

`Ctrl+C`、`Ctrl+D`、补全取消、Shell 模式取消和菜单中断等安全生命周期入口固定，不提供
配置字段；它们仍显示在只读快捷键页中。

Ctrl+Z 不属于可配置编辑动作：Unix 上由终端 adapter 在 UI 分派前接管，挂起当前进程组并在
`fg` 后恢复 raw mode 与画面；不支持 POSIX job control 的平台会消费该按键而不修改草稿。

`Ctrl+C` 优先取消当前审批、菜单或历史搜索；主输入框有草稿时先清草稿。
空草稿且空闲时，单次按键直接退出。任务运行或中断尚未完成时，按键只请求中断，
连续按键不会升级为退出，也不切换底栏为退出确认。内嵌 Shell 优先取消当前命令。
空草稿按 `Ctrl+D` 可以直接退出，即使内核尚未确认中断。

对话执行期间，空草稿首次按 `Ctrl+C` 会立即显示 `Conversation interrupted`，同步撤下旧轮
正文尾部和 Thinking、工具调用、重试等动画。迟到的正文不会重新显示旧轮活动。
中断请求与回执核对在后台继续。此期间输入的新问题先排队，收尾后连同未消费输入恢复到编辑框，
再次按 Enter 才发送。只有内核确认终态后，退出摘要才会将本轮标为已停止。

使用内置服务时无需配置 `service.domain`。登录、续期以及所选模型和外部工具可能需要网络。
结果未确认时，客户端保留请求身份以便核对，不会自动重发。

活动 Turn 中按 `Esc` 请求中断，即时输入立即按顺序合并为一个用户问题上屏，不再留在队列
中等待；画面顺序为旧轮内容、中断提交提示、新问题、等待动画，提示只显示一次。
等待动画从问题上屏持续到新轮接管，计时不中途归零；正文或
审批出现时按正常规则撤下。后台确认旧轮结束和消息归属后再执行新问题；若旧轮已经接收
部分输入，会更新待执行问题，避免重复发送。Tab 排队消息和正在编辑的草稿保留。
`Ctrl+C` 中断后则把未消费输入恢复到编辑框，不自动发起新 Turn。

`scrollback_reflow_line_limit` 限制终端尺寸变化时从稳定记录中重新输出的逻辑行数，
默认是 `10000`，值必须是正整数。项目级配置不能覆盖 TUI 配置。
`raw_output_mode` 决定启动时主 transcript 使用 rich 还是 raw 投影；默认关闭。主界面按
`Alt+R` 可临时切换且不插入提示，`/raw [on|off]` 会切换并显示结果。完整记录页只负责阅读和
历史回溯，不维护第二套 raw、搜索或导出状态。

空输入时连续按两次 `Esc` 可以直接选择最近的用户消息；在完整记录中使用
`Esc/Left` 向前选择、`Right` 向后选择，按 `Enter` 从选中消息前创建分支并恢复输入。
主输入框使用 `Ctrl+J`、`Ctrl+M`、`Shift+Enter` 或 `Alt+Enter` 插入换行；
`Ctrl+O` 直接复制最近一次完整 assistant 回复，不修改当前草稿。

## 指令索引
- `/env`：选择 Local 或 Cloud，重新连接或退出云端登录
- `/new [title]`：开始新对话，重置 `cid / sid`，可选保存会话标题，保留模型和本地配置
- `/resume`：从最近 24 小时内的本地会话游标中恢复对话
- `/archive`：归档当前会话并退出前台；执行前会请求确认
- `/delete`：永久删除当前会话及其子会话并退出前台；菜单默认取消，确认绑定当前身份
- `/fork`：复制当前对话上下文并切换到新的会话分支
- `/permissions`：在 `Read Only`、`Auto`、`Full Access` 三个权限预设间切换；分别对应 `read-only + on-request`、`workspace-write + on-request`、`danger-full-access + never`
- `/model <model-id>`：持久化主模型 ID；写入当前 Provider Profile，下一轮模型请求生效
- `/provider`：切换当前使用的模型 Provider Profile
- `/effort`：设置主模型推理强度
- `/preferences`：打开本地 Preferences 页面，用于维护模型、密钥、Base URL 和服务域名配置
- `/compact`：压缩当前对话上下文，减少后续请求携带的历史体积
- `/tools`：查看内核最近发现的 MCP 工具
- `/hooks`：查看、信任和启停生命周期 Hooks
- `/review [instructions]`：审查当前 Git 工作区、相对基础分支的改动或指定提交
- `/agent`：查看和管理当前会话的子 Agent 线程
- `/diff`：查看当前 Git 工作区差异（包含未跟踪且未被忽略的文件）
- `/copy`：从最近一次助手回复中选择整体、围栏代码或引用并复制
- `/export [path]`：把完整本地会话记录导出为 Markdown；省略路径时选择复制到剪贴板或编辑文件名，已存在文件不会被覆盖
- `/raw [on|off]`：切换主 transcript 的 raw/rich 投影；省略参数时反转当前模式
- `/ps`：查看运行中的后台终端
- `/stop`：停止全部后台终端
- `/mcp [start|force|stop|restart|status]`：管理外部 MCP 服务

- `/helix-link`：启动或复用本地工具服务，并将 MCP 接入当前会话
- `/helix-mode`：在已连接本地工具服务的会话中选择 `app / api` 工具过滤器
- `/helix-unlink`：从当前会话移除本地 MCP，不停止本地工具服务
- `/helix-home`：在已连接本地工具服务的会话中打开首页
- `/helix-stop`：停止本地工具服务
- `/skills`：打开 Skills 列表，可查看并启用或禁用当前可用 Skill
- `/shutdown`：退出前台并停止本地运行时
- `/quit`、`/q`、`/exit`、`quit`、`exit`：安全退出

原生 coding 专项用法见 [原生 coding 链路](playbook.nativecoding.md)。

## `/new` 指令
- `/new` 或 `/new <title>`：开始一个新的模型对话，并为后续请求生成新的 `cid / sid`；提供标题时保存为当前会话标题
- 该指令不会发送给模型，也不会重启本地后台服务
- 当前偏好配置会保留
- 适合在同一个 REPL 里结束上一段上下文、开启独立问题时使用

## `/resume` 指令
- `/resume`：打开最近 24 小时内的本地会话游标列表，并把当前会话恢复到选中的 `cid / sid`
- 恢复列表按工作区和会话来源筛选
- 在列表中按 `Ctrl+T` 从末尾预览所选会话，用 `↑/↓` 逐行滚动，用 `PgUp/PgDn` 翻页。
- 客户端从本地记录恢复消息、标题和用量。继续发送时，Eidos 按工作区和会话绑定恢复内核线程。
- 菜单中使用 `↑/↓` 滚动，`PgUp/PgDn` 跳转，`Enter` 选择，`q` 取消
- 适合重启 REPL 后接回某一段对话；如果要开启新上下文，继续使用 `/new`

## `/archive`、`/delete` 与 `/fork` 指令
- `/archive`：归档当前会话。确认后会写入归档状态并退出前台；没有已建立的会话时会提示失败。
- `/delete`：永久删除当前会话及其子会话。菜单默认选择取消，展示不可撤销警告与子会话范围；确认后再次核对打开菜单时的身份，内核线程与本地记录都删除后才退出。
- `/delete recover <请求ID>`：按失败提示中的原请求 ID 查询并继续清理，可在重启后使用。恢复不会重新提交删除；结果未知时目标不能继续发送或恢复。只有内核明确拒绝最初提交，才允许重新操作该会话。线程已删除但历史清理失败时，也使用此命令；已删除身份不会出现在退出恢复提示中。恢复其他会话完成后保留当前会话。
- `/fork` 通过 Eidos 的 `thread/fork` 创建独立线程，保留分支边界前的上下文和工具记录。界面复制对应的用户和助手消息，切换到新的 `cid / sid`。只有尚未绑定内核线程的历史会话才在首次发送时导入本地消息。
- 在 Resume picker 中归档其他会话不需要退出；当前会话必须回到 REPL 使用 `/archive`。

## `/provider`、`/model` 与 `/preferences`
- `/provider`：打开二级选单，动态加载本地 `config.toml` 中的 Provider Profile
- Provider 选择写入本地 `config.toml` 的顶层 `model_provider`
- `/model <model-id>`：更新当前 Provider Profile 的模型 ID
- 输入 `/model` 并按 Enter 后，输入框会等待模型 ID。尚未输入 ID 时按 Esc 可取消，再输入其他命令不会修改模型。
- 模型写入目标是 `model_providers.<profile-id>.model`
- 写入成功后会刷新当前进程中的偏好缓存；REPL 每轮请求前也会重新读取配置，所以下一轮模型请求会使用新模型
- 正在进行中的一轮不会中途切换模型；需要等下一轮输入
- `/preferences`：打开本地配置页面，通过短卡片和编辑弹窗维护多个 Provider Profile

`config.toml` 使用独立 Profile 配置：

```toml
model_provider = "openai-main"

[model_providers.openai-main]
name = "openai-main"
kind = "openai"
model = "gpt-5.2"
route = "responses"
reasoning_effort = "high"
model_context_window = 128000
model_auto_compact_token_limit = 90000
api_key = "..."
base_url = ""
```

`model_context_window` 和 `model_auto_compact_token_limit` 的单位是 token；上面的数字是配置示例，
应按实际模型与接入服务的容量填写，也可在 `/preferences` 的 Provider 编辑页设置。
每次执行时会冻结当轮配置。对配置了服务地址的自定义模型，客户端将窗口和自动压缩阈值传给
Eidos，未填写的参数沿用内核的模型配置与默认规则。Eidos 根据上下文预算决定何时自动压缩。

对设置了 `base_url` 的模型，可在同一配置段或 `/preferences` 的 Provider → Capacity 中声明能力。

- `apply_patch` 默认开启。Responses 使用原生补丁工具，Chat Completions 和 Messages 使用普通函数。服务不支持时可设为 `false`。
- `image_input` 省略时沿用协议默认值。Responses 参考模型目录，Chat Completions 和 Messages 默认关闭。确认模型能接收图片后，可设为 `true`。

切换模型或更改能力后，客户端会在下一轮用新配置恢复原会话。工具仍受功能开关、权限和审批策略约束。

## `/effort`
- `/effort`：打开二级菜单设置推理强度，可选 `low / medium / high / xhigh`
- 写入目标是当前 `model_providers.<profile-id>.reasoning_effort`
- 保存后从下一轮生效，正在执行的轮次保持原设置。使用 `chat_completions` 时，内核通过请求中的 `reasoning_effort` 字段发送所选强度。可用档位取决于模型和服务商。

## `/permissions`
- 多个请求同时等待时，按 Tab 暂缓当前审批并切到下一项。切换不会作出决定，可通过 `tui.keymap.approval.next_request` 改键。直属子线程的请求会显示来源。
- MCP 审批可按 Ctrl+A 查看参数详情，按 Q 返回并保留当前选项。可选授权范围由内核提供。
- MCP 表单只有一个必答的是非题或单选题时，按数字键或 Enter 直接提交，Esc 取消。多字段表单保留提交前的检查步骤。[内置桌面操作](desktop-sidecar.md#确认与取消)可以按本轮授权。
- 自动审查拒绝操作后，若内核提供了完整裁决，交互界面会询问是否人工批准。默认维持拒绝。确认批准会把决定写回原线程，不会自动重跑操作。
- 内核确认命令审批被拒绝后，终端和恢复的历史会显示 `Command declined`。JSONL 保留内核返回的 `declined` 状态，退出码为空。非交互模式无法发起审批时，内核可能返回 `failed`，命令不会执行。
- 补丁审批时按 `d` 拒绝变更并继续当前轮次。按 Esc 会中断本轮，尚未执行的补丁显示 `declined`。如果在沙箱重试审批时中断，内核会返回 `failed`，请检查实际文件。只有未收到文件变更终态时才会显示 `Result unconfirmed`。
- `/permissions` 中的 `Ask for approval` 和 `Approve for me` 均使用 `workspace-write + on-request`，分别交给用户和内核自动审查。Windows 菜单另提供 `Read Only`（`read-only + on-request`）。
- `Full Access` 需要二次确认，确认后当前会话使用 `danger-full-access + never`。取消会返回上级菜单，原权限保持不变。
- `network_access` 约束只读和工作区写入沙箱。`Full Access` 不隔离网络，即使配置为 `restricted` 也允许联网。需要阻止网络访问时请选择受限沙箱。

## `/hooks`、`/agent` 与 `/skills`
- `/hooks`：打开生命周期 Hook 管理界面，可查看发现结果、审核当前内容、切换启用状态。
  Hook 的来源、信任摘要和事件边界见 [Hooks 配置](hooks.md)。
- `/agent`：查看当前会话的子线程及内核返回的活动记录。父轮次仍在运行时可请求中断直属子线程。完成后，客户端核对父子关系，并按 `agentThreadId` 和 `agentTurnId` 定位子轮次，只将匹配的回复写入历史。读取失败时只补读一次，仍无法确认时保留内核报告的状态。
  会话结束后只显示已有记录，缺少终态时显示 `unknown`。
- `/skills` 从 Eidos 刷新当前工作区的技能目录，可把选中的技能写入输入框。打开列表后直接按 Esc 会清除自动插入的 `@`，手动输入的内容会保留。
- 切换技能启用状态会同步刷新补全，下一轮由内核加载技能。设置启用或禁用列表后，每轮提交前会重新检查技能路径，新增技能同样遵守筛选规则。禁用列表优先于启用列表。内核不可用时目录为空。

输入 `$` 后，按 `Enter` 或 `Tab` 把选中的 Skill 写入草稿，这一步不会发送消息。
已选 Skill 按整体编辑：左右键跨过整个 token，退格先删除末尾空格，再次退格删除包含 `$`
的整个 Skill；`Delete` 从 token 前方整体删除。手工输入但尚未确认的查询仍可逐字编辑。
删除后重新输入 `$` 可以再次选择 Skill；草稿中的多个已选 Skill 各自保持独立范围。

## `/review`
- 裸 `/review` 打开 `Select a review preset` 菜单，可选择相对基础分支、未提交改动、指定提交或自定义审查指令。
- 选中基础分支或提交后即可输入筛选词，目录加载期间的输入会保留。`Esc` 返回上一级，选择成功后关闭整组 Review 菜单。
- `/review <instructions>` 直接使用去除首尾空白后的自定义指令，不打开预设菜单；自定义菜单支持多行输入，空白内容不会提交。
- 选定目标后，客户端冻结 Git 目标和工作区快照并持久化审查请求。校验失败时不会启动审查。
- 审查由本地 Eidos 在只读模式下执行，禁止提权，不接入本机工具服务。审查期间的普通输入留给下一轮。
- 恢复时先核对原请求的执行回执。已提交但结果未知的审查不会自动重发。

## `/copy`
- `/copy`：打开复制选择器；第一项为整体回复，其后按源码顺序列出围栏代码和顶层引用
- `Ctrl+O`：不打开选择器，直接复制整体回复；换行键与 Codex 一致，为
  `Ctrl+J`、`Ctrl+M`、`Shift+Enter` 和 `Alt+Enter`
- 一轮中如果先输出 assistant 文本、再调用工具、再继续输出 assistant 文本，复制内容只取最后一次 assistant 输出
- commentary 和 Thinking 不成为复制快照；只有已完成的 `final_answer` 或未声明 phase
  的兼容文本 Item 会替换最近回复，恢复会话后从 Transcript 重建同一快照
- 代码块和引用保留可复制 Markdown 源内容；整体回复按 Codex 的可见 Markdown
  规则统一换行并移除行尾空白，不包含终端颜色、工具输出、Sources footer 或耗时 footer
- 流式期间打开选择器会冻结当时的回复快照；选择器关闭前，后续输入继续留在输入屏障后
- 如果还没有可复制回复，会提示 `No agent response to copy`
- 该指令不会发送给模型，也不会修改对话上下文

<a id="tool-service-commands"></a>

## 本地工具服务指令
连接本地工具服务时，宿主和服务均保留原有 PATH。Android 设备操作需要系统已安装
Android SDK Platform-Tools，启动客户端前可用 `adb version` 检查。其他功能可独立启动。

本地工具服务从 0.3.0 起支持按范围授权。旧版请先运行 `pika upgrade helix`。链接、切换范围和解除链接在下一轮本地任务生效，云端任务不接入本机服务。

- `/helix-link`：检查或下载 runtime asset，启动或复用本地工具服务，并以默认 `app` 过滤器接入当前会话
- `/helix-mode`：仅在本地工具服务已连接时选择 `app / api` 工具过滤器，不启动或接入服务
- `/helix-unlink`：只从当前会话移除本地 MCP，不停止本地工具服务；需要时可再次使用 `/helix-link` 接入
- `/helix-home`：仅在本地工具服务已连接时打开首页，不启动或接入服务
- `/helix-stop`：停止本地工具服务；原生工具和已连接 external MCP tools 仍可用
- `/helix-mode` 或 `/helix-home` 发现 runtime asset 缺失时会先显示确认菜单；确认后只下载，完成后需要重新打开应用，取消后不下载
- runtime asset 已存在但本地工具服务未连接时，`/helix-mode` 和 `/helix-home` 会直接提示未连接
- 接入失败时保留当前会话和已有工具目录
- 这些指令是本地控制命令，不会发送给模型，也不会作为 MCP 工具调用

## `/shutdown`
- `/shutdown`：退出前台客户端，并停止本地运行时
- 该指令会在退出清理阶段释放本地运行时监听端口
- 普通 `/quit`、`/q`、`/exit`、`quit`、`exit` 和 `Ctrl+C` 仍只退出前台，不主动停止本地运行时

## `/compact`
- `/compact` 对当前会话绑定的 Eidos 线程执行压缩，不作为聊天输入发送。没有可压缩的历史时会提示失败。
- 手动压缩开始后显示 `Context compacting`。内核线程恢复空闲后，客户端读取新增的压缩记录，按其终态确认结果。仅收到提交回执不会显示成功。
- 自动压缩随当前轮次进行，按内核条目标识去重。按 Esc 可请求中断所属轮次。
- 手动压缩时按 Esc 只停止等待。提交后如果连接中断、超时或缺少确认记录，结果保持未知，客户端不会自动重提。
- 成功后显示 `• Context compacted`。有可靠耗时时追加整秒耗时。已确认的完成记录会保留，即使后续 Hook 阻止继续执行。
- 适合长会话、工具调用较多或上下文体积变大后继续留在同一段会话里使用

## `/tools`
- `/tools` 只读最近一次内核返回的 MCP 目录，包含本地工具服务、桌面组件和外接服务。首次连接或切换范围后，完成一轮本地对话再查看。
- 该命令不会启动服务、调用工具或向模型发送消息。Shell、补丁和计划等内核原生能力不在此列表中。

## 目标、队列与时间线

- `/goal run 20000 补齐导入模块的测试` 会启动持续目标，内核可连续执行多轮。数字是令牌预算，内核按实际用量决定何时停止，单次请求可能超过剩余预算。目标只接受文本。
- 预算耗尽时，界面显示一次目标停止原因 `budgetLimited`，退出摘要保留内核已确认的累计用量。此时目标尚未完成，可通过 `/goal` 查看状态。
- `/goal` 查看目标和累计用量，`/goal pause` 请求暂停，`/goal clear` 清除已保存的目标。开始不同目标前先清除已有目标。
- `/queue` 查看当前内核线程待处理的输入。编辑器中的草稿和本地待发输入单独保留，查看队列不会发送消息。
- `/timeline` 显示最近 25 个内核事件的位置、轮次和类型，省略工具参数和消息正文。

## `/ps` 与 `/stop`
- 轮次结束时，内核确认仍在后台的命令显示 `Started in background`。这只表示命令已转入后台，当前状态以 `/ps` 为准。无法核对进程且缺少退出结果时显示 `Result unconfirmed`。
- `/ps` 查询当前内核线程的后台命令，不会创建新进程。
- `/stop` 停止当前线程的后台终端，保留当前会话和客户端进程。内核终端停止前会复核所属线程与进程标识。

## `/diff`
- `/diff`：异步计算当前工作目录的 Git 工作区差异，并在全屏 `D I F F` pager 中展示
- 包含未 staged 的 tracked 修改和未跟踪且未被忽略的文件；不包含 staged-only 修改
- 不调用模型；Git helper、hook、filter、textconv 和 external diff 会按受控命令策略隔离
- 空 diff 在 pager 中显示 `No changes detected.`；非 Git 目录和 Git 执行失败分别展示明确状态
- 退出 pager 后恢复原输入和主 TUI。当前轮的文件变更由 Eidos 返回，按工具调用展示。

## `/mcp`

输入 `/mcp` 选择单个外接服务。直接输入 `/mcp <动作>` 会应用于所有服务。

| 动作 | 效果 |
| --- | --- |
| `status` | 查看配置及上轮内核返回的连接、工具和认证状态 |
| `start` | 下一轮使用配置中启用的服务 |
| `restart` | 下一轮重建内核连接并恢复原线程，当前工作区各会话中的其他已启用服务也会随连接重新启动 |
| `force` | 临时选中服务，包括配置中禁用的服务 |
| `stop` | 后续轮次排除此服务 |

菜单不主动连接服务，也不会中断在途调用。临时选择不会改写配置，切换工作区后清空。
`pending` 表示等待内核报告，`starting` 和 `ready` 表示内核最近报告的启动状态。轮次结束后还会刷新工具和认证状态。三种模型路由均支持直接可见的 MCP 函数，实际可用范围由模型工具能力、服务筛选和执行权限决定。

## 退出
任意时刻输入以下任一指令即可退出：
```text
/quit
/q
/exit
quit
exit
```

空输入的 Ctrl+D 和空闲时的单次 Ctrl+C 退出使用同一收尾流程；清除草稿、中断任务或取消菜单不会打印退出摘要。
收尾成功后，可靠的非零累计用量与恢复指引分别显示，保留前导方格：

```text
■ Token usage: total=2,701 input=2,687 (+ 14,976 cached) output=14
■ To continue this session, run:
  pika resume <sid>
```

上例数字仅说明排版，实际计数来自 Eidos 的累计用量报告。若仍有未确认的任务或手动压缩，
退出时会提示 `Work may still be running.`。已有完整计数时使用 `Token usage so far:`，
计数不完整时省略用量行。`/delete` 完整成功后只保留适用用量，
`/archive` 成功显示归档提示，未决删除则保留 `/delete recover <request_id>` 指引。
退出与删除等待不增加动画、不清除历史滚屏。完整口径见[退出摘要契约](context-usage-protocol.md#退出摘要契约)。

## 输入约束
- REPL 当前支持单行和多行输入
- 多行输入适合临时探索、长提示和分段目标描述
- 重复任务应固定输入与验收条件，并由外部脚本或调度系统发起独立请求
