# Pika · 浮点宇宙

<img src="https://docs.appserverx.com/app-icon.png" alt="客户端图标" width="128" height="128">

在终端里，与 AI 结对编程。

**[Releases](https://github.com/PlaxtonFlarion/SoftwareCenter/releases) · [Assets](https://github.com/PlaxtonFlarion/SoftwareCenter/tree/main/Assets/Client) · [Framix](https://github.com/PlaxtonFlarion/SoftwareCenter/tree/main/Assets/Framix) · [Memrix](https://github.com/PlaxtonFlarion/SoftwareCenter/tree/main/Assets/Memrix)**

---

**阅读导航**

- 第一次使用：先看 [快速开始](#quick-start) → [模型配置](#model-config) → [执行入口](#execution)
- 接入外部工具：看 [工具来源](#tool-sources) 和 [外接 MCP](#external-mcp)
- 开发或维护项目：先看[客户端架构](ARCHITECTURE.md)和[正文目录](docs/README.md)

**专题跳转**

- CLI 与交互：[命令行参考](docs/cli-usage.md) · [交互模式](docs/interactive-mode.md)
- MCP 接入：[MCP Server](docs/mcp-server.md)
- 工程能力：[原生 coding](docs/playbook.nativecoding.md) · [设备与 UI](docs/playbook.device.md) · [多媒体](docs/playbook.media.md)
- 稳定性与维护：[性能实战](docs/playbook.performance.md) · [Hooks](docs/hooks.md) · [维护者指南](docs/maintainer-guide.md)

---

## 🏆 项目简介

在项目目录运行 `pika`，从一个问题开始，比如“这条测试为什么失败了？”你的 AI 搭档可以阅读相关代码、复现问题，再按你的要求修改代码并运行测试。你可以随时查看改动、接着追问，也可以通过脚本或支持 MCP 的应用调用它。

- **可组合**：按当前会话组合 native tools、外部 MCP 和可选本地工具服务
- **可观测**：统一投影模型等待、工具调用、审批、重试和终态
- **可恢复**：会话、运行事件和关键执行事实按职责持久化
- **可扩展**：通过明确的工具契约、权限策略和组合边界接入能力

客户端默认不依赖本地工具服务。设备控制、协议验证、媒体处理和性能采样等扩展能力，需要显式接入对应运行组件。

<a id="quick-start"></a>
## ⭐️ 快速开始

### 安装入口

运行 `pika` 或 `pika resume` 时，终端会检查登录状态。未登录时选择浏览器或设备码登录。登录使用 Preferences → Service 中的域名，留空时使用内置服务。

首次登录后默认在本地执行，需要安装匹配的内核并配置[模型服务](#本地执行)。使用托管内核时，在终端输入 [`/env`](docs/interactive-mode.md#执行环境)，选择 **Cloud**。云端模型由服务器配置，终端无需填写 API Key 或安装客户端证书。

可以从正式发布渠道安装；使用 npm 时执行 `npm install -g @popkita/pika`。安装后确认命令可用：

```shell
pika --version
pika --help
```

源码调试使用 Python 3.11，并从仓库根目录运行：

```shell
python -m pip install -r requirements.txt
python main.py --help
```

### 最小上手

1. 运行 `pika doctor` 检查本地环境，再进入需要处理的项目目录。
2. 运行 `pika`，输入 `/preferences`，配置可用的模型 Provider（模型服务提供方）、模型名称、密钥和服务地址。
3. 在对话中输入“概述当前项目的目录结构和主要入口”，先确认代理看到的是正确的项目。
4. 根据回答继续补充修改目标；需要单独执行一条任务时，可在系统终端运行下面的命令。

```shell
pika exec "概述当前项目的目录结构和主要入口"
```

本地运行不等于离线运行：模型和会话服务仍需要可用的网络连接。原生代码工具无需本地工具服务；设备、接口或媒体能力按需接入，见下文[工具来源](#tool-sources)。

<a id="model-config"></a>
## ⭐️ 模型配置

用户配置默认位于 `~/.pika/config.toml`。`PIKA_HOME` 可以覆盖配置根；运行状态默认仍写入
同一目录，也可以通过 `PIKA_STATE_HOME` 单独指定 history、sessions、reports 和
本地 SQLite 的可写根目录。显式状态根不可用时启动会直接失败，不会静默回退。

客户端不捆绑本地工具服务。首次使用时确认下载，或运行 `pika upgrade helix` 主动安装或升级。
可选组件共用状态根下的 `runtimes/`，工具服务和桌面操作组件分别放在 `tool-service/` 和
`cua/`，不会写入应用安装目录。

本地工具服务默认在 `~/.helix/storage/` 写入日志，在其 `outputs/` 子目录保存默认工具输出。
可以用 `HELIX_HOME` 指定服务根目录，或用优先级更高的 `HELIX_STORAGE_ROOT` 指定存储根目录。
两者都不继承客户端配置或状态目录。旧目录中的文件不会自动迁移。

### 本地执行

CLI、TUI 和 stdio MCP 共用本机 Eidos 执行内核。运行任务无需 AppServer 账户。
使用本地模型时，先启动兼容的模型服务。下面的示例使用回环地址和 Chat Completions 接口。
请将模型名改成服务实际提供的名称。

```toml
model_provider = "local"

[model_providers.local]
name = "local"
kind = "openai"
model = "local-model"
route = "chat_completions"
api_key = ""
base_url = "http://127.0.0.1:11434/v1"
```

还支持 `responses` 和 `messages`。配置外部地址后，输入将直接发给指定模型服务。
用 `pika doctor` 检查当前加载的配置路径及缺失字段。切换 `model_provider` 时，确保对应的
`[model_providers.<名称>]` 包含 `model` 和 `base_url`。需要鉴权的服务在同一段填写 `api_key`。
可选的 `model_context_window` 和 `model_auto_compact_token_limit` 分别指定模型窗口和自动压缩阈值。
请按模型服务实际支持的容量填写，内核还会为输出预留空间。
交互模式可使用 `/preferences` 打开配置页面，或通过 `/provider`、`/model`、`/effort` 分别调整模型和推理强度。
变更在下一轮生效。源码运行可用 `python main.py` 复用本机内核。首次准备内核 时，按[维护者指南](docs/maintainer-guide.md)执行 `python build.py` 即可同时生成本地应用。
本地会话数据默认保存在状态目录的 `kernel/` 下。切换状态目录会切换可访问的历史和操作回执。

<a id="tool-sources"></a>
## ⭐️ 工具来源

```text
CLI / TUI / stdio MCP
         │
       Eidos
         ├── Native tools
         ├── Sky MCP
         ├── Local service MCP
         └── External MCP
```

- **Native tools**：项目检查、受控命令、补丁、图片查看、计划和本地执行能力
- **External MCP**：通过用户配置接入 Playwright、数据库、知识库等第三方服务
- **本地工具服务** 通过 `--helix` 或 `/helix-link` 按需接入。Eidos 直连本机 MCP，服务按 `app` 或 `api` 范围开放设备、协议、媒体和性能工具。升级到 0.3.0 前，先用旧客户端停止旧服务。
- **功能开关** 本地 JavaScript REPL 和桌面能力默认开启，子代理默认关闭。Eidos 直连 Sky MCP，模型通过 `cua_repl.js` 使用桌面 SDK。关闭 JS 会同时停用桌面操作，单独关闭 `computer` 不影响其他脚本。修改 `[features]` 后重启，详见[命令行参考](docs/cli-usage.md#进程级选项)。

命令执行、沙箱和审批策略由内核管理。客户端展示请求并返回你的决定。

这里的“沙箱”限制工具能访问哪些文件和网络；“审批”决定哪些动作需要你确认；“会话”保存连续对话的上下文。工具出现在列表中，只说明可以被选择，不代表它已获得执行权限。

<a id="execution"></a>
## ⭐️ 执行入口

| 场景 | 命令 | 说明 |
|------|------|------|
| 持续交互 | `pika` | 进入 TUI，在同一会话内连续处理任务 |
| 单次执行 | `pika exec "..."` | 非交互执行一次任务，也可使用 `pika e` |
| 恢复会话 | `pika resume` | 通过选择器或会话 ID 恢复历史会话 |
| 会话归档 | `pika archive` / `pika unarchive` | 归档或恢复已有会话 |
| 环境诊断 | `pika doctor` | 只读检查配置、MCP 和本地运行组件 |
| MCP 管理 | `pika mcp` | 管理外部 MCP 服务注册 |
| MCP 服务 | `pika mcp-server` | 通过 stdio 对外暴露 `agent_execute` |
| 本地工具服务升级 | `pika upgrade helix` | 下载或更新工具服务运行组件 |

完整参数、stdin、图片、模型覆盖、补全和多级帮助见[命令行使用参考](docs/cli-usage.md)。

### 沙箱与审批

- 交互模式默认使用 `workspace-write + on-request`
- 非交互执行默认使用 `read-only + never`
- 使用 `-s/--sandbox` 和 `-a/--ask-for-approval` 可覆盖本次进程配置
- 交互模式使用 `/permissions` 在 `Read Only`、`Auto` 和 `Full Access` 间切换

<a id="external-mcp"></a>
## ⭐️ 外接 MCP

可选的 [Perf Engine 与 Cloud Sandbox](docs/cloud.md#云工具) 由 Eidos 直连，默认关闭。

外部 MCP 可以通过 `pika mcp add` 管理，也可以写入 `~/.pika/config.toml`：

```toml
[mcp_servers.playwright]
command = "npx"
args = ["-y", "@playwright/mcp@latest"]
enabled_tools = ["browser_navigate", "browser_snapshot", "browser_take_screenshot"]
disabled_tools = ["browser_take_screenshot"]
```

- `command` 用于 stdio，`url` 用于 Streamable HTTP。同一服务只能配置一种目标。
- `enabled_tools` 和 `disabled_tools` 与 Codex 一致，按原始工具名精确匹配，区分大小写并保留空白，不支持 glob；不要添加 `mcp__服务名__` 前缀
- 未设置 `enabled_tools` 时默认允许全部工具，显式 `[]` 不暴露任何工具；`disabled_tools` 优先于允许列表，空禁用列表不额外排除工具
- `enabled = false` 关闭整个服务。外接连接与工具调度由 Eidos 管理，`/mcp` 临时选择从下一轮生效。

查看实时参数使用：

```shell
pika help mcp add
pika mcp list
```

`responses`、`chat_completions` 和 `messages` 均可调用直接可见的外接 MCP 工具。内核负责模型协议转换，配置和审批仍使用原始服务名与工具名。

远端登录使用 `pika mcp login <name>`。在无浏览器的终端加 `--manual`，按提示隐藏粘贴回调地址。`pika mcp logout <name>` 清除内核保存的本地凭据。
参阅 [CLI OAuth 登录](docs/cli-usage.md#oauth-浏览器登录) 和 [OAuth 验收指南](docs/mcp-oauth-acceptance.md)。

需要把客户端自身提供给 Codex 等 MCP host 时使用：

```shell
codex mcp add local-agent -- pika mcp-server
```

不要在客户端自己的 `[mcp_servers]` 中注册 `pika mcp-server`，否则会递归启动自身。完整说明见 [MCP Server](docs/mcp-server.md)。

<a id="interactive-mode"></a>
## ⭐️ 交互模式

启动 `pika` 进入交互模式。常用入口包括 `/env`、`/new`、`/resume`、`/review`、`/permissions`、`/preferences`、`/tools`、`/mcp`、`/helix-link` 和 `/quit`。完整 slash 命令及运行中行为见[交互模式文档](docs/interactive-mode.md)。

<a id="architecture"></a>
## ⭐️ 项目架构

```text
main.py
  -> composition.py
      -> agent
      -> protocol
      -> infrastructure
      -> observability
  -> frontends
```

- `main.py` 和 `composition.py` 是具体组合边界
- `agent` 持有应用用例、执行编排、端口和持久事实
- `protocol` 持有独立的线上协议 schema 与 client
- `infrastructure` 实现配置、平台、MCP、持久化和可选服务
- `frontends` 负责 CLI、TUI、stdio MCP 和终端展示

架构文档按以下顺序阅读：

- [客户端架构](ARCHITECTURE.md)：客户端内部包边界、依赖方向、状态所有权和生命周期
- [产品背景与能力生态](docs/architecture.md)：产品定位、使用场景和可选能力，不定义架构事实

<a id="build-release"></a>
## ⭐️ 构建与发布

当前发布流程覆盖 Windows 与 macOS，平台启动器位于独立的 `npm/` workspace。正式产物见 [Releases](https://github.com/PlaxtonFlarion/SoftwareCenter/releases)。

## ⭐️ 许可与支持

仓库授权文本见 [LICENSE.md](LICENSE.md)。技术合作与部署支持请联系 `AceKeppel@outlook.com`。

提交代码前请先阅读 [AGENTS.md](AGENTS.md)、
[客户端架构](ARCHITECTURE.md)和[维护者指南](docs/maintainer-guide.md)，并根据影响范围运行定向测试和文档校验。
