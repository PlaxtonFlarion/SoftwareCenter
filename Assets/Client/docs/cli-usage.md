# 命令行使用参考

> 权威参考：本页维护全部 CLI 命令、选项和组合规则。README 与官网入口页只保留摘要和跳转链接。

这份文档说明当前 CLI 的入口、选项组合和参数边界。交互模式中的 `/` 指令见[交互模式](interactive-mode.md)。

**按目标查找**

| 你要做什么 | 阅读位置 |
| --- | --- |
| 执行一次检查或修改 | [单次执行](#单次执行) |
| 选择目录、模型或权限 | [进程级选项](#进程级选项)、[模型组合](#模型组合) |
| 继续先前的对话 | [恢复会话](#恢复会话) |
| 添加工具服务、配置登录 | [外部 MCP 管理](#外部-mcp-管理) |
| 排查环境、更新组件、设置补全 | [其他命令](#其他命令) |

示例中的 `pika ...` 在系统终端执行，`/model` 等命令在客户端对话中输入。`<目录>`、`<name>` 等尖括号内容是需要替换的占位符，不要连尖括号一起输入。

## 基本结构

```text
pika [OPTIONS] [PROMPT]
pika [OPTIONS] <COMMAND> [ARGS]
```

- 不带子命令时进入交互模式，可附带一条初始提示词。
- 单次非交互任务使用 `pika exec`，也可以使用短别名 `pika e`。
- 使用 `pika <command> --help` 查看某个命令的实时参数；例如 `pika exec --help`。
- 使用 `pika help <command...>` 也可以查看多级命令帮助；例如 `pika help mcp add`。

当前命令如下：

| 命令 | 用途 |
|------|------|
| `pika` | 进入交互模式 |
| `pika exec` / `pika e` | 执行一次非交互任务 |
| `pika resume` | 恢复已有交互会话 |
| `pika archive` | 按会话 ID 或标题归档会话 |
| `pika unarchive` | 按会话 ID 或标题恢复归档会话 |
| `pika agent listen` | 保留的订阅入口，本地执行模式下不可用 |
| `pika upgrade` | 运行组件升级命令组（当前子命令为 `helix`） |
| `pika upgrade helix` | 下载或更新工具服务运行组件 |
| `pika doctor` | 只读诊断本地运行环境 |
| `pika mcp` | 外部 MCP 服务命令组 |
| `pika mcp list/get/add/remove/enable/disable/login/logout/help` | 管理外部 MCP 服务注册与本地 OAuth 凭据 |
| `pika mcp-server` | 通过 stdio 暴露 MCP 服务 |
| `pika completion` | 生成 shell 补全脚本 |
| `pika help [COMMAND...]` | 查看根命令或多级子命令帮助 |

## 进程级选项

配置、沙箱和审批选项都是进程级选项，可以写在子命令之前或之后：

```powershell
pika -p work exec "检查当前项目"
pika exec "检查当前项目" -p work
pika exec "检查当前项目" -c 'model_providers.openai-main.reasoning_effort="high"'
```

| 选项 | 说明 |
|------|------|
| `-c, --config <key=value>` | 按点路径临时覆盖配置；值优先按 TOML 解析，可重复传入 |
| `-p, --profile <PROFILE>` | 在基础配置之上叠加 `~/.pika/<name>.config.toml` |
| `-C, --cd <DIR>` | 为交互、resume、exec 或 agent listen 指定本次工作目录；目录必须存在 |
| `-s, --sandbox <MODE>` | 选择 `read-only`、`workspace-write` 或 `danger-full-access` |
| `-a, --ask-for-approval <POLICY>` | 选择 `untrusted`、`on-request` 或 `never` |
| `-V, --version` | 输出版本号 |
| `-h, --help` | 输出帮助 |

`-c` 只覆盖本次进程。包含数组、字符串或特殊字符的值应按当前 shell 的规则加引号。

## 本地工具

在 `config.toml` 中配置本地 JavaScript REPL、桌面观察和子 Agent 的启动期开关。

```toml
[features]
js_repl = true
computer = true
subagents = false
```

`js_repl` 和 `computer` 默认开启。桌面操作需要两项同时开启。`subagents` 默认关闭。
配置键保留为 `features.js_repl`。工具列表显示 `cua_repl.js` 和 `cua_repl.js_reset`，
模型接口使用 `cua_repl_js` 和 `cua_repl_js_reset`。

脚本调用可以用可选的 `title` 简述本次操作。TUI 在运行时预览代码，结束后在原位置显示结果，
没有输出时只显示状态。省略标题或传入空白标题时，界面使用 `cua_repl.js`。
完整记录保留代码与输出，回放沿用同一标题。以下是带标题的调用及其完成效果。

```json
{"title": "汇总三项费用", "code": "console.log(12 + 18 + 24);"}
```

```text
• 汇总三项费用 · 已完成
  └ 54
```

本地 JS 执行使用 Sky 随包的 Node。宿主从应用根目录查找可信的 `zyra`（Windows 为
`zyra.exe`）。若设置了 `ZYRA_BIN`，宿主只使用该绝对路径，不搜索系统 PATH。
安装器缺失、为空、不可执行或指向符号链接时，客户端隐藏 JS 执行与重置入口，桌面 SDK 也不可用。配置好安装器后重启客户端即可重新检测。

启动时不下载 Sky。首次执行会让 Zyra 先核验 Sky，必要时再尝试安装。
已有运行库通过离线核验后可以直接使用。后台每天最多检查一次，更新在新进程生效。
终端和 MCP 在准备工作区时通过 Zyra 校验或安装 ripgrep，失败时保留系统命令路径。
使用包含可信 Sky 发行源的 Zyra 构建。首次执行前也可运行 `zyra ensure sky --client pika`，通过
`zyra verify sky --client pika` 进行离线核验。自定义安装根目录时，执行这些命令及启动
客户端需使用同一个 `ZYRA_INSTALL_ROOT`。仅开启 JS 不会获得桌面权限。

在 JS 中用 `nodeRepl.write(JSON.stringify(nodeRepl.capabilities))` 查看可用接口。
`dynamicImport`、`hostTool`、`emitImage` 分别对应动态导入、调用宿主工具和输出图片。
这些只读标记只说明接口是否存在。调用 `host.tool` 仍须通过本轮工具目录和审批检查。
Shell、进程交互和图片读取由内核提供，脚本不能通过 `host.tool` 调用这些工具。

在交互终端输入 `!git status` 可以直接运行命令。**仅输入你信任的命令**，这个入口以用户完整权限运行，
不受模型命令的沙箱和审批策略限制。命令由内核在当前会话执行，结果未知时客户端不会自动重试。

JavaScript 单元报错或超时时，工具会向模型返回错误码和有长度限制的首行说明。进程退出或协议异常时只返回错误码，避免传出宿主诊断信息。

`computer` 控制脚本内的桌面 SDK。模型通过 `cua_repl_js` 调用 `computer.listWindows()` 等方法，
每次操作都经过宿主授权。源码和安装版均在首次获准调用时按平台获取运行库，无需自行编译。
详见[原生桌面 Sidecar](desktop-sidecar.md#在客户端中启用)。

关闭 `computer` 保留其他 JS 能力。关闭 `js_repl` 会同时关闭脚本执行、重置和桌面操作。关闭 `subagents`
会禁止内核创建子线程。协作工具由内核注册，`[agents]` 的 `max_concurrent_threads_per_session`
和 `max_depth` 分别限制并发及深度。Eidos 管理分支上下文。旧配置中的
`default_fork_turns` 和 `max_fork_context_chars` 会触发停用提示，可直接删除。

## 交互模式

```powershell
pika
pika "先检查当前项目结构"
pika -m gpt-5.5 "先检查当前项目结构"
pika -i .\screen.png "分析这张截图"
pika -H api "检查接口"
```

根命令支持：

| 选项 | 说明 |
|------|------|
| `-m, --model <MODEL>` | 为本次运行覆盖主模型 |
| `-i, --image <FILE>` | 添加初始图片；可重复，也可用逗号分隔多个路径 |
| `-H, --helix [PROFILE]` | 接入本地工具服务；省略 profile 时使用 `app`，也可选择 `api` |

`-m` 是本次运行的临时覆盖，不会写入持久配置。需要在交互会话中持久修改模型时，使用 `/model` 或 `/preferences`。

输入 `@` 和路径片段可以搜索工作区文件。索引建立期间即可选择已找到的文件，连续输入会更新候选。
用左右键切换筛选条件，上下键选择候选，按 `Tab` 或 `Enter` 插入，按 `Esc` 关闭。
用 `$技能名` 引用技能，项目技能与用户或内置技能同名时优先使用项目版本。

模型提问时，用上下键移动高亮，按 `Enter` 确认当前选项，也可按数字键直接选择。
按 `Tab` 可给选项添加备注，选择 `None of the above` 可自填答案。编辑时按 `Enter` 保存，
按 `Tab` 或 `Esc` 放弃本次编辑并返回选项。每条备注或自填答案最多 4096 个字符，
插入内容超出剩余空间时，页脚会提示截断，光标后的原文保留。

多题可用左右键切换。移动高亮后直接切题会保留原先确认的答案。提交时需确认跳过的题目。
在选项页按 `Esc` 取消整组问答。窗口较窄时优先显示当前选项，长选项名称会在中间省略，
确认后仍按完整名称提交。
非交互执行不会向模型提供这项提问工具。MCP 工具审批中，拒绝与取消分别处理，取消只影响当前调用。

任务进行中，底栏会随内核报告更新上下文用量。手动压缩后若尚无新计数，界面会暂时隐藏旧占比。
内核明确拒收时，正文和附件会回到编辑框。若已开始编辑下一条消息，原输入会单独列为未发送草稿，
可在编辑框为空时按默认快捷键 `Alt+↑` 取回。
有追加消息排队时，按 `Esc` 中断当前任务。客户端只会接着发送内核确认尚未处理的消息。
若显示待核对，客户端会尝试从当前线程恢复已确认的结果，
不会自动重发可能已经执行的请求。

## 单次执行

```powershell
pika exec [OPTIONS] [PROMPT]
pika e [OPTIONS] [PROMPT]
```

常用示例：

```powershell
# 非交互运行默认使用 read-only 和 never
pika exec "检查当前项目并给出结论"

# 选择沙箱、审批策略和本次模型
pika exec -s workspace-write -a on-request -m gpt-5.5 "修复测试失败"

# 输出 newline-delimited JSON 事件
pika exec --json "检查当前项目"

# 本次运行启动或复用本地工具服务；省略 profile 时使用 app
pika exec --helix "检查设备状态"

# 接入本地工具服务并使用 api 工具过滤器
pika exec --helix api "检查接口状态"
```

`exec` 选项：

| 选项 | 说明 |
|------|------|
| `--json` | 输出 JSONL 事件流。内核文件变更使用 `file_change`，外接 MCP 调用使用 `mcp_tool_call` |
| `--dangerously-bypass-hook-trust` | 本次执行跳过已启用 Hook 的当前内容信任检查 |
| `-H, --helix [PROFILE]` | 启动或复用本地工具服务；profile 可选 `app` 或 `api`，默认 `app` |
| `-i, --image <FILE>` | 添加图片附件 |
| `-m, --model <MODEL>` | 临时覆盖本次请求使用的主模型 |

### 图片组合

图片选项可以写在 `exec` 前，也可以写在 `exec` 的 prompt 前后：

```powershell
pika -i .\overview.png exec "分析图片"
pika exec -i .\overview.png "分析图片"
pika exec "分析图片" -i .\overview.png
```

多张图片可以重复传入选项，也可以使用逗号分隔：

```powershell
pika exec "比较两张图片" -i .\before.png -i .\after.png
pika exec "比较两张图片" --image ".\before.png,.\after.png"
```

根命令和 `exec` 子命令都提供图片时，会按命令行顺序合并，不会互相覆盖：

```powershell
pika -i .\overview.png exec -i .\detail.png "结合全图和细节图分析"
```

路径包含空格或其他特殊字符时应加引号：

```powershell
pika exec "这是什么图" --image "C:\Users\Administrator\Downloads\公司文档\18891368635813248.png"
```

### 模型组合

模型可以放在根命令或 `exec` 子命令：

```powershell
pika -m gpt-5.5 exec "检查当前项目"
pika exec "检查当前项目" -m gpt-5.5
```

两处都传入时，离具体命令更近的 `exec --model` 优先。模型覆盖只作用于本次执行，不写入 `config.toml`。

### 标准输入组合

显式 prompt 可以和管道输入同时使用。管道内容会作为 `<stdin>...</stdin>` 上下文附加到 prompt：

```powershell
Get-Content .\build.log | pika exec "总结失败原因"
git diff | pika exec "审查这些改动"
```

使用 `-` 可以明确要求从标准输入读取完整 prompt；省略 prompt 时，非交互标准输入也会被读取：

```powershell
Get-Content .\task.txt | pika exec -
Get-Content .\task.txt | pika exec
```

## 恢复会话

```powershell
pika resume
pika resume --last
pika resume <SESSION_ID> "继续检查剩余问题"
pika resume --helix api
```

| 选项 | 说明 |
|------|------|
| `--last` | 不打开选择器，直接恢复最近会话 |
| `--all` | 显示所有工作目录的会话 |
| `--include-non-interactive` | 同时显示由非交互命令创建的会话 |
| `-i, --image <FILE>` | 为恢复后的首条消息添加图片 |
| `-m, --model <MODEL>` | 临时覆盖恢复会话使用的主模型 |
| `-H, --helix [PROFILE]` | 恢复时接入本地工具服务；省略 profile 时使用 `app` |

根命令上的 `-i/--image` 和 `-m/--model` 同样会传播给 `resume`；子命令模型优先，图片按顺序合并。

当历史会话的工作目录与活动目录不同，CLI 恢复及应用内 `/resume` 都显示四项选择：
使用会话目录、使用当前目录、始终使用会话目录、始终使用当前目录。默认选中会话目录；
Enter 确认，数字直接选择，Esc 使用会话目录，Ctrl+C/Ctrl+D 退出。
菜单使用透明背景，选中项使用终端主题的强调色，无彩色模式保留箭头与加粗；长路径随窗口宽度换行。
底部提示跟随实际确认键绑定。活动目录与启动目录不同时，“始终使用当前目录”会显示
将采用的启动目录，避免与单次“使用当前目录”混淆。

“始终”保存用户配置 `tui.resume_cwd = "session"` 或 `"current"`，不保存固定目录。
单次 Current 使用活动目录，记忆 Current 使用本次启动目录。显式 `-C/--cd` 优先于记忆策略：

```powershell
pika resume <SESSION_ID> --cd D:\Projects\Current
pika -c 'tui.resume_cwd="session"' resume --last --all
```

未配置策略且历史没有目录元数据时沿用活动目录；明确使用 Session 却缺少元数据时报告错误。
目标目录必须存在，目标项目配置按其信任状态重新解析，Profile 和 CLI 覆盖继续生效。
选择相同活动会话时保持当前画面与草稿。未完成的轮次必须在原目录继续，
不能套用另一工作区的工具。报错会显示所需目录。
工作区切换会重新加载项目 Skills 和外部 MCP。stdio MCP 未指定 `cwd` 时使用活动工作区；
相对 `cwd` 相对于活动工作区解析，带路径的相对 `command` 相对于该 MCP 目录解析。

指定会话 ID 时按 ID 查找，不按当前工作区或会话来源过滤。普通选择器默认显示当前工作区，
可以切换到 All 查看其他工作区；`--all` 直接以 All 打开。`--last` 默认只查当前工作区，
与 `--all` 一起使用时查找所有工作区的最近会话。

## 会话归档

```powershell
pika archive <SESSION_ID_OR_TITLE>
pika unarchive <SESSION_ID_OR_TITLE>
```

`archive` 将匹配到的会话标记为 archived，`unarchive` 将其恢复为 active。目标可以是会话 ID，
也可以是精确的历史标题；两个命令都只执行一次状态变更后退出，不启动交互会话。

## 外部 MCP 管理

### 查询和启停

```powershell
pika mcp list
pika mcp list --json
pika mcp get playwright
pika mcp get playwright --json
pika mcp enable playwright
pika mcp disable playwright
pika mcp remove playwright
pika mcp help
pika mcp help add
```

### 添加远端服务

```powershell
pika mcp add dbhub --url https://example.com/mcp
pika mcp add dbhub --url https://example.com/mcp `
  --bearer-token-env-var DBHUB_TOKEN `
  --env-http-header "X-Tenant=DBHUB_TENANT" `
  --required
```

远端服务可以重复使用 `--header`、`--env-http-header`、`--enabled-tool` 和 `--disabled-tool`。`--startup-timeout-sec` 控制启动和工具发现超时，`--tool-timeout-sec` 控制工具调用超时。

`mcp add` 的选项边界如下：

| 选项 | 适用服务 | 说明 |
|------|----------|------|
| `--url <URL>` | 远端 | 注册 streamable HTTP MCP 服务 |
| `--bearer-token-env-var <ENV_VAR>` | 远端 | 从环境变量读取 bearer token |
| `--header <KEY=VALUE>` | 远端 | 添加 HTTP header，可重复 |
| `--env-http-header <HEADER=ENV_VAR>` | 远端 | 从环境变量读取 HTTP header，可重复 |
| `--env <KEY=VALUE>` | stdio | 设置子进程环境变量，可重复 |
| `--cwd <DIR>` | stdio | 设置子进程工作目录 |
| `--disabled` | 两者 | 注册但不在启动时启用 |
| `--required` | 两者 | 初始化失败时让启动失败 |
| `--enabled-tool <NAME>` | 两者 | 只暴露指定原始工具名，精确匹配，可重复；写入 `enabled_tools` |
| `--disabled-tool <NAME>` | 两者 | 禁用指定原始工具名，优先于允许列表，可重复；写入 `disabled_tools` |
| `--approval-mode <MODE>` | 两者 | 设置 `auto`、`prompt`、`writes` 或 `approve` 工具审批模式 |
| `--startup-timeout-sec <SECONDS>` | 两者 | 启动和工具发现超时 |
| `--tool-timeout-sec <SECONDS>` | 两者 | 工具请求超时 |

例如，只使用一个服务中的两个工具：

```shell
pika mcp add docs --url https://example.com/mcp --enabled-tool search --enabled-tool fetch
```

对应 TOML 配置：

```toml
[mcp_servers.docs]
url = "https://example.com/mcp"
enabled_tools = ["search", "fetch"]
```

`enabled_tools` / `disabled_tools` 与 Codex 使用相同字段和精确匹配语义：区分大小写，保留名称空白，
不解释 glob，不添加 `mcp__服务名__` 前缀。未设置允许列表时允许全部工具；显式
`enabled_tools = []` 不暴露任何工具；禁用列表优先，`disabled_tools = []` 不额外排除工具。
服务仍会连接并发现工具，整个服务的启动由 `enabled` 控制。逐工具 `approval_mode` 只控制审批。

### OAuth 浏览器登录

```shell
pika mcp login docs
```

使用 Streamable HTTP 服务，不要同时配置 Bearer 或 Authorization 请求头。客户端将登录请求交给 Eidos 并打开授权页。浏览器没有自动打开时，可自行访问终端显示的授权地址。等待终端确认完成，勿分享该地址或浏览器回调。

服务名请使用字母、数字、下划线或连字符。当前登录入口不接受查询参数或自定义客户端元数据 URL。旧版宿主凭据不会自动导入，请重新登录。

在远程终端上执行 `pika mcp login docs --manual`，自行打开授权地址。授权后把浏览器地址栏里的完整跳转地址粘贴到隐藏输入框，按 Enter 提交。回调页面打不开时仍可粘贴。回环已完成时无需再输入。仅交互终端支持手动输入，按 Ctrl+C 可取消。登录结果以终端最终提示为准。

`pika mcp logout docs` 清除该服务在当前内核主目录中的 OAuth 凭据。重复执行会提示没有本地凭据。该命令保留配置、显式请求头和提供方授权。需要撤销远端授权时，请到提供方账户设置中操作。
`mcp list` 和 `mcp get` 读取配置，实际认证状态见运行一轮后的 `/mcp`。

### 添加 stdio 服务

stdio 子进程命令必须放在 `--` 之后：

```powershell
pika mcp add playwright -- npx -y @playwright/mcp@latest
pika mcp add local-tools --env "TOKEN=value" --cwd "D:\tools" -- python server.py
```

`--` 会结束客户端自身的选项解析，后面的参数全部原样传给子进程。因此子进程自己的 `--model`、`--image` 等参数不会被客户端消费：

```powershell
pika mcp add demo -- server --model child-model
```

远端 URL 与 stdio 命令不能同时使用。`--env` 和 `--cwd` 只用于 stdio 服务；HTTP header 和 bearer token 选项只用于远端服务。

stdio 服务必须使用非交互启动命令，例如 `npx -y @playwright/mcp`。标准输出只写协议消息，诊断信息写入标准错误。远端使用 Streamable HTTP，旧版独立 SSE 传输不受支持。

### 工具可见性与审批

客户端每轮检查配置，Eidos 在同一会话内复用连接并管理发现与调用。查看工具目录请用 `/tools`，查看最近的服务状态请用 `/mcp`。关闭的服务不会触发 OAuth 参数检查。临时启用时会重新检查，当前内核不支持自定义 `oauth.client_metadata_url`。
`responses` 使用命名空间工具。`chat_completions` 和 `messages` 由内核将直接可见的 MCP 工具映射为普通函数。过滤和审批仍按原始服务名与工具名配置，延迟加载的工具不会因此直接可见。
旧配置中的 `optional_startup_wait_sec` 会触发停用提示，可直接删除。

需要审批时，交互界面显示服务、工具和参数。确认仅对当次调用生效。非交互运行不会自动同意审批请求。普通输入表单只能在对应轮次内回答。URL 类型的交互请求会被拒绝。

## 其他命令

`doctor` 会列出已停用或被忽略的配置项，并检查全部内置命令行工具。在 macOS 上还会报告缺失执行位或仍携带
`com.apple.quarantine` 的工具，但不会实际启动这些程序。

```powershell
# 只读诊断；JSON 形式适合脚本消费
pika doctor
pika doctor --json

# 更新工具服务运行组件
pika upgrade helix

# 通过 stdio 向 MCP host 暴露服务
pika mcp-server

# 生成补全脚本
pika completion powershell
pika completion bash
pika completion zsh
pika completion fish
pika completion elvish

# 查看根命令或多级子命令帮助
pika help
pika help mcp add
```

`pika mcp-server` 的 host 配置和生命周期见 [MCP Server](mcp-server.md)。

## 组合规则速查

- `-c/--config` 和 `-p/--profile` 是进程级选项，可以跨命令层级提取。
- 根命令的图片和模型会传播给 `exec` 与 `resume`。
- 图片会合并；具体子命令上的模型会覆盖根模型。
- 不传 `--helix` 时不连接本地工具服务；传入但省略 profile 时使用 `app`。
- `exec` 的显式 prompt 可以和非交互 stdin 同时使用。
- `mcp add ... -- <COMMAND>` 中 `--` 之后的参数只属于 stdio 子进程。
- 遇到组合疑问时，以 `pika --help` 和 `pika <command> --help` 的当前输出为准。
