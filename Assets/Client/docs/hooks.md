# Hooks 配置

Hook 是在指定事件发生时运行的脚本或 MCP 工具。例如，在工具执行前检查命令，在执行后记录结果。Hook 是否已发现、是否可信、是否启用是三个独立状态；仅把文件写进项目并不会使它执行。

**先完成一个最小 Hook**

1. 在项目中准备可独立运行的检查脚本，例如 `scripts/check_tool.py`。下面的配置只引用脚本，不会替你创建它。
2. 在可信项目的 `.mind/hooks.json` 中保存下方示例，或使用对应的 TOML 配置；同一层选择一种表示。
3. 打开 `/hooks`，查看发现错误、审核脚本内容，再信任并启用该项。
4. 发起一次匹配事件，检查 Hook 输出。若修改脚本或配置，重新核对信任状态。


Hooks 可以写入配置层的 `config.toml`，也可以放在同目录的独立
`hooks.json`。用户层对应 `~/.mind/config.toml` 和 `~/.mind/hooks.json`；可信
项目对应 `.mind/config.toml` 和 `.mind/hooks.json`。同一层同时使用两种表示时会
全部加载并产生 discovery warning，通常应只保留一种。

独立文件只接受 `description` 和 `hooks` 两个根字段，事件结构与 TOML 配置一致：

```json
{
  "description": "Repository hooks",
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "exec_command|apply_patch",
        "hooks": [
          {
            "type": "command",
            "command": "python scripts/check_tool.py",
            "statusMessage": "Checking tool call",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

## 信任与启用状态

当前配置层接入 user、profile、project 和 CLI Hook，这些普通来源默认状态都是
`untrusted`，不会执行；项目配置被加载不等于其中的 Hook 自动可信。普通 Hook
必须先审核并信任当前内容。managed 和 plugin 是预留来源，当前配置解析层不负责
发现或加载这两类 Hook；未来由受控入口注入的 managed Hook 自动可信并始终启用。

信任和启用状态保存在用户 `config.toml`，不使用独立的 `hook-trust.json`：

```toml
[hooks.state."<hook-key>"]
enabled = false
trusted_hash = "sha256:<64 hex>"
```

`trusted_hash` 由 Hook 管理界面写入。用户配置和当前进程的 CLI override 可以提供
Hook state；profile 或 project 配置中的 state 不能为自身授权。`enabled`
与信任相互独立，因此受信任的 Hook 可以单独禁用，内容改变后重新信任也会保留
原有禁用状态。

信任状态有四种：

- `managed`：预留给受控入口注入的配置，始终启用并执行，用户不能修改其状态。
- `trusted`：当前内容摘要与 `trusted_hash` 相同；仅在 `enabled=true` 时执行。
- `modified`：保存过信任摘要，但当前内容已经变化，不执行。
- `untrusted`：没有保存当前 Hook 的信任摘要，不执行。

## 可用事件

| 事件 | 匹配条件 |
| --- | --- |
| `PreModelRequest`、`PostModelRequest` | 每次模型请求前后触发，忽略 `matcher` |
| `PreToolUse`、`PermissionRequest`、`PostToolUse` | 工具名 |
| `PreCompact`、`PostCompact` | 压缩触发原因 |
| `SessionStart`、`SessionEnd` | 会话开始或结束原因 |
| `SubagentStart`、`SubagentStop` | 子 Agent 的类型，例如 `worker` |
| `UserPromptSubmit`、`Stop`、`Interrupt` | 忽略 `matcher` |

模型请求事件会在同一轮中多次触发。子 Agent 事件由内核在实际创建和停止子 Agent 时触发。
`PreToolUse`、`PostToolUse`、`SessionStart`、`UserPromptSubmit` 和 `SubagentStart` 可以返回附加上下文。

## 处理器参数

每个事件包含多个匹配组（MatcherGroup），每组使用一个可选的 `matcher`，并按声明顺序
包含多个命令处理器：

```toml
[[hooks.PreToolUse]]
matcher = "exec_command|apply_patch"
hooks = [
  { type = "command", command = "python scripts/check_tool.py", commandWindows = "py scripts/check_tool.py", statusMessage = "Checking tool call", timeout = 10, async = false, additionalContextLimit = 2500 },
  { type = "command", command = "python scripts/audit_tool.py", async = true },
]
```

处理器字段：

| 字段 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `type` | string | 必填 | `command` 或 `mcp_tool` |
| `command` | string | 必填 | 默认平台执行的 shell 命令 |
| `commandWindows` | string | 无 | Windows 上覆盖 `command`；也接受 `command_windows` |
| `statusMessage` | string | 无 | 命令执行期间显示的临时状态 |
| `timeout` | integer | `600` | 超时秒数；`SessionEnd` 和 `Interrupt` 默认 `1`，超过 `3` 时限制为 `3` |
| `async` | boolean | `false` | 命令 Hook 可请求后台执行 |
| `additionalContextLimit` | integer | `2500` | 限制附加上下文长度 |

## 执行边界

客户端根据当前工作区和信任状态选出可用声明。启动或恢复线程后，适配器通过 `hooks/list` 核对本次声明和摘要，核对失败时停止提交。摘要绑定配置内容，脚本文件需要另行审查。仅在完全了解配置来源时才可使用 `exec --dangerously-bypass-hook-trust`。

Eidos 负责事件匹配、标准输入输出、超时、阻断、后台任务和清理。使用内核实际工具名编写 matcher。TUI 消费开始与完成通知，供模型使用的上下文不作为界面正文显示。

```toml
[[hooks.UserPromptSubmit]]
hooks = [
  { type = "mcp_tool", server = "docs", tool = "ping", input = { value = "check" }, timeout = 10 },
]
```

MCP Hook 依赖已在内核中启用的服务，使用原始服务名与工具名。`SessionEnd` 不支持 MCP Hook。`SessionEnd` 和 `Interrupt` 的超时上限为 3 秒。
