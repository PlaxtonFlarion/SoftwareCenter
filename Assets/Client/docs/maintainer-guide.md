# 维护者指南

这份文档面向维护者和二次开发者，不面向普通使用者。  
主 README 负责上手入口；这里负责解释维护时需要同时关注的代码、文档和同步链路。

**先按变更类型确定范围**

| 变更 | 同步检查 |
| --- | --- |
| CLI 参数或对话命令 | 实现、对应定向测试、CLI/交互参考与入口摘要 |
| 工具输入、默认值或可用范围 | 工具 schema、注册/过滤策略、专题示例 |
| 状态所有者、依赖或生命周期 | 客户端架构与架构边界审计 |
| 正文说明、导航或网站入口 | 正文事实源、发布清单、构建后的链接与页面 |

用户文档应先回答“何时使用、需要准备什么、怎么操作、如何确认结果”，再提供参数与实现细节。首次出现的缩写应解释含义；命令块要区分可直接执行的命令和需要替换参数的示意。

## 本地构建与发行入口

在客户端仓库根目录激活虚拟环境，执行一次 `python -m pip install -r requirements.txt`。日常开发使用 `python main.py`。macOS ARM64 和 Windows x64 分别在本机打包。

| 命令 | 本机产物 |
| --- | --- |
| `python build.py` | 正式客户端、系统安装包、npm 平台包和主包，另生成内核、Sky、RG 的 R2 上传目录 |
| `python build.py runtimes` | 工具服务和 CUA 的 R2 上传目录，可在本机开启自动上传 |

默认只生成本地文件，构建时会访问公开下载源，核对现有版本和签名。只有开启[可选运行库自动上传](#r2-自动上传)才需要 R2 凭据。客户端运行库和 npm 包仍需手动发布。两组可以分别构建，首次分发客户端前须完成各平台的运行库上传。

## 统一客户端发布

在两个平台使用同一提交和 `metadata/const.py` 中相同的 `APP_VERSION`。同级目录保留 `../Eidos`、`../Zyra`。准备 Git、Node.js 24.22 以上的 24.x、npm、Rust 工具链及本机编译工具。Windows 还需能运行 `ISCC.exe` 的 Inno Setup，macOS 使用系统磁盘工具，安装了 `create-dmg` 时会采用定制背景。

运行 `python build.py`。脚本复用通过校验的内核，必要时从源码编译。构建在临时目录检出 `tools/sky_source.py` 中 `SKY_REVISION` 指定的 Sky 提交，核对提交与工作区后按锁文件安装依赖、构建并测试。维护者需要对 Sky 仓库有读取权限。搜索工具从 `.cache/runtime-rg/` 复用或下载锁定版本，核对压缩包和程序摘要。已有可信输入时可以用绝对路径 `EIDOS_BUILD_DIST`、`SKY_DIST`、`RG_ARCHIVE` 分别指定完整内核目录、脚本发行目录和搜索工具压缩包。`SKY_DIST` 跳过源码检出和构建，制包前仍核验对应平台的清单和工作进程摘要。

构建脚本自动编译 Zyra，将下载地址、公钥、最低序号和发行基线编入安装器。安装器与客户端主程序同目录，随系统安装包和 npm 平台包一起分发。维护者不需要单独编译、上传或发布 Zyra。macOS 客户端使用本地临时签名，不包含 Developer ID 签名或公证。

### 打包产物

| 目录 | 内容与操作 |
| --- | --- |
| `artifacts/client/` | 本机客户端目录，每次构建重建 |
| `artifacts/installers/` | Windows 安装程序或 macOS DMG |
| `artifacts/release/<版本>/<本次构建>/npm/` | 已核验的两个 `.tgz`，按仓库内的 `npm/PUBLISHING.md` 手动发布 |
| `artifacts/r2/<本次构建>/` | 终端打印的本批上传目录，内部路径直接对应桶内对象键 |

只上传本批 R2 目录**里面的内容**，保留相对路径，不要把时间戳目录名当作对象前缀。请勿上传整个 `artifacts/`、发行工作目录或私钥。每个平台的客户端应在运行库就绪后再对外分发。先手动发布两个平台包，确认版本一致且可下载，再发布一次主包。

## 安装执行内核

### 本机开发

源码运行优先使用同级 `../Eidos/dist/manifest.json`，否则读取 `.cache/local-kernel/<平台>/`。首次执行 `python build.py` 会在缺少交付包时准备该缓存。上游提交变化时重新构建，完整性校验失败会中止。直接启动 `main.py` 不自动编译内核。需要使用安装器调试时，可以把配套的 `zyra` 或 `zyra.exe` 放到入口文件旁，或通过 `ZYRA_BIN` 指定其绝对路径。

### 发行构建

宿主携带原生协议客户端、安装器和许可。`schematic/kernel/` 只允许 `kernel.LICENSE` 和 `kernel.NOTICE`。构建同时校验内核版本和程序组摘要。执行内核、Sky、RG、工具服务和 CUA 均独立分发。

首次使用本机执行能力时，宿主调用 `zyra verify kernel --client pika --expected-version <内核版本>`，缺失时再通过 `ensure` 校验签名、下载和探测内核。启动时核对 `metadata/const.py` 中的 `KERNEL_VERSION`、协议版本和所需能力。匹配失败会停止启动。

开发时可以在 Eidos 仓库中执行 `npm run build:server`，将 `EIDOS_SERVER_BIN` 设为所生成程序的绝对路径。
宿主自带 `protocol/eidos/` 客户端，无需安装 Eidos Python SDK。内核协议变化时，在客户端仓库执行 `python tools/eidos_schema.py ../Eidos | cmp - protocol/schema/eidos.py` 核对模型。确认差异后用脚本的标准输出更新该文件。
开发路径只用于运行，发行构建需要平台目录内的文件。缺少原生程序时，安装集成测试会跳过，不能据此判断实机验收通过。

本地进程通过 stdio 通信。交互终端启动时检查登录，[`/env`](interactive-mode.md#执行环境) 切换执行位置时复用同一服务的授权。云端使用 HTTPS 授权和 WSS 连接，客户端不转发本地启动参数或模型密钥。可用 `EIDOS_HOME` 指定独立且持久的内核状态目录，默认使用客户端状态根下的 `kernel/`。

浏览器和设备码授权前会请求 `GET /.well-known/oauth-authorization-server`。部署时需确保终端网关公开提供该文档，签发方、授权页、设备码与换票端点都使用所配置的 HTTPS 来源，支持 `eidos.connect` 和 S256。仅配置业务 API 的域名不能完成终端授权。

远端无需匹配本地安装版本。首次连接和重连都要求服务端支持的协议范围包含 `KERNEL_PROTOCOL_VERSION`，并确认操作所需的能力已启用。对话与命令执行要求审批能力，交互式提问还要求用户输入能力。本地与云端均关闭宿主动态工具回调。条件不满足时停止初始化。
没有客户端模型地址时可以在该目录的 `config.toml` 显式选择模型服务，使用 `AGENT_MODEL_KEY` 传递所需密钥。
受限工作区命令复用 Eidos 的沙箱。构建只需内核及对应平台的辅助程序，无需另备沙箱目录。桌面自动化和工具服务保持独立安装。
Windows 开发构建的 `eidos-server.exe`、`agent-command-runner.exe` 和 `agent-windows-sandbox-setup.exe` 应在同一目录。
内核配置未指定 `windows.sandbox` 时，客户端选择受限令牌后端 `unelevated`。会话的读写权限和审批策略仍按每轮设置生效。
Windows 宿主命令在 `workspace-write` 下使用工作区内独立的临时目录，命令结束后清理。只读模式不创建该目录。
Windows 受限命令由内核执行超时终止，宿主等待同一请求的回执。连接丢失时保留执行结果未知状态。

## 更换产品显示名

在 `metadata/const.py` 修改英文名 `APP_DESC` 和中文名 `APP_CN`，保留字符串字面量。英文名须可用作应用文件名。
版本和年份分别由 `APP_VERSION` 和 `APP_YEAR` 提供。配置页、终端和官网读取同一份元数据。

在仓库根目录执行 `npm --prefix npm run sync:product` 就能同步 README 标题和 npm 清单，无需编译客户端。
`python build.py` 已包含这一步。执行 `npm --prefix npm run check` 可只读检查同步结果。

1. 如需换图，替换 `WINDOWS_ICON`、`MACOS_ICON` 指向的资源、安装背景及配置页
   `assets/static` 下的图标。官网标签页使用配置页的 SVG 图标，README 使用 `MACOS_ICON`
   指向的白底图标。官网构建时会将它复制到 `/app-icon.png`。
2. 在各平台执行 `python build.py`。构建脚本会自动同步 npm 清单和本机产物。Windows 自动生成 `build/installer/product.iss` 和向导文案，
   再编译 `build.iss`。macOS 自动生成对应显示名和版本的 DMG。
3. 执行 `npm --prefix website/docs run build`
   验证官网，并运行 `python -m pytest tests/distribution tests/website -q`。

仅更新显示名时保留 `pika`、`@popkita/pika`、`PIKA_HOME`、`PIKA_STATE_HOME`、原配置和凭据路径，
以及协议注册名、发布主体、安装目录、安装器 AppId、macOS Bundle ID 和发布地址。
许可证中的历史署名独立维护。上述标识若需迁移，应单独验证升级和跨版本兼容性。

如需同时迁移技术标识，在 `metadata/const.py` 单独修改 `APP_NAME`（命令）或 `NPM_SCOPE`（含 `@` 的组织名）。
先保留原有 npm 清单，执行上述同步命令。脚本以原主包名和命令为依据，更新文档中的命令示例、环境变量、
配置目录、npm 安装及发布示例，并重建主包和两个平台包的名称与精确依赖。核对 `git diff` 后，在
`tests/fixtures/public_identifiers.py` 单独确认已发布的兼容性基准。同步不会移动用户目录或修改线上包。

### 可选运行库发布

执行 `python build.py runtimes` 在本机构建工具服务和 CUA。只更新一个组件时可以用 `python build.py helix` 或 `python build.py cua`。本机原始产物位于 `artifacts/runtimes/<组件>/<平台>/<版本>/`。工具服务版本来自 `sidecars/helix/utilities/const.py`，CUA 版本来自 `tools/runtime_release.py`，可传 `--cua-version` 指定。保留原始 ZIP 和 `artifact.json` 后，可以加 `--export-only` 重新验收和签发，无需重编。

两个平台的桌面组件都需要读取 Sky 仓库的权限。`SKY_DIST` 只覆盖脚本运行库。Windows x64 使用 Swift.org 工具链与运行库、Visual Studio C++ 生成工具和 Windows SDK，.NET 10 仅用于专用 GUI 测试窗口和像素采样。macOS ARM64 需要 Xcode，默认使用 ad-hoc 签名。需要公证时传入 `--identity 'Developer ID Application: <持有人> (<TEAMID>)' --notary-profile '<钥匙串配置>'`。构建与真机验收见[原生桌面组件](desktop-sidecar.md#构建与验证)。工具服务不打包 ADB、FFmpeg、FFprobe 或 k6，详见仓库内的 `sidecars/helix/compile.md`。

#### R2 自动上传

在每台构建机的仓库根目录将 `.env.example` 复制为 `.env`。已有文件时只补齐缺失的字段。
在 Cloudflare R2 创建仅限目标桶的对象读写令牌，保管好创建时显示的两项 S3 凭据。

```dotenv
RUNTIME_R2_ACCOUNT_ID=
RUNTIME_R2_BUCKET=runtime-public
RUNTIME_R2_ACCESS_KEY_ID=
RUNTIME_R2_SECRET_ACCESS_KEY=
RUNTIME_R2_AUTO_UPLOAD=false
```

填入账户 ID、桶名、Access Key ID 和 Secret Access Key。确认桶与公开下载域名一致，关闭
`version.json` 和 `stable.signed.json` 的 CDN 缓存。准备发布时把开关改为 `true`，执行
`python build.py runtimes`。每台机器只发布本机平台的两个组件。该开关只读取仓库根目录的
`.env`，不会从 Shell 继承。不要提交或分发该文件，清单签名私钥仍保存在仓库外。

两个 ZIP 均从公开地址下载并核对大小、SHA-256 和版本记录后，才按组件更新并读回稳定清单。
已有版本文件不会被覆盖。两个清单分别生效，失败时先查看哪一项已经完成。
网络或权限问题修复后，保持开关开启，执行 `python build.py runtimes --retry-upload` 复验原包、
重新签发并重试。曾指定 `--cua-version` 时重试沿用同一参数。文件内容改变时须先升版本。

`python build.py`、`python build.py helix`、`python build.py cua` 和所有 `--export-only`
命令始终只在本地导出。两端首次发布前请确认签名密钥已妥善保存。

#### R2 手动上传

默认公开下载源是 `https://runtimes.appserverx.com`，对应 `runtime-public` 桶根目录。每次命令都会输出全新的本批目录。客户端批次包括 `kernel`、`sky`、`rg`，可选组件批次包括 `helix`、`cua`。平台目录名为 `darwin-arm64` 或 `win32-x64`。若显式配置 `PUBLIC_RUNTIME_BASE_URL` 的路径前缀，导出时已包含该前缀。

1. 将本批每个组件的版本目录上传至桶内 `<组件>/<平台>/<版本>/`，里面只有 `<完整 SHA-256>.zip` 和 `version.json`。保留旧版本，禁止用不同内容覆盖同一版本号。
2. 确认 ZIP 可公开下载、字节数和 SHA-256 匹配，再上传或覆盖 `<组件>/<平台>/stable.signed.json`。稳定清单和版本记录应禁用缓存。手工上传无法保证多文件同时生效，请避免并行操作同一平台的同一组件。
3. 用本批发行目录内的安装器执行 `zyra check <组件> --client pika`，核对版本和摘要。清单有效期 90 天，过期前用原始发行内容重新签发并手工更新。新版本保留一个已授权的回滚项。

首次打包确认当前平台尚无正式清单后，在用户目录 `~/.config/agent-client/releases/<平台>/` 创建签名密钥。**妥善保管 `signing.pem` 和 `signing.pub`，换电脑时将该平台的原文件安全迁回相同目录。** 不要上传这些文件或提交到仓库。后续两条命令复用同平台密钥。已有签名配置时，`PUBLIC_RUNTIME_SIGNING_KEY` 应指向仓库外的 Ed25519 私钥，配套设置 `PUBLIC_RUNTIME_PUBLIC_KEY`。公钥变更需要更新客户端信任配置。

### 发布时需要对齐的标识

- 本地工具服务注册名为 `tool-service`，MCP 端点为 `/tools/mcp`。客户端和服务端使用
  `https://auth.tools.local/issuer` 和 `tool-service-mcp` 校验签发者和受众。两端需要配套升级。
- 客户端和 npm 平台包均不捆绑工具服务。先发布独立服务归档和对应平台清单，再验证
  `pika upgrade helix`。工具服务从 0.3.0 起要求带范围的连接令牌。须同步交付客户端和工具服务。启动时检查 `/healthz` 的 `mcp_profiles`，随后用 `probe` 凭据验证握手。普通本地任务使用 `app` 或 `api`，Eidos 直连服务。
  安装根下的 `runtimes/<组件>/<平台>/<完整摘要>/` 存放工具服务与桌面组件，`runtimes/cua_node/<摘要前16位>/bin/` 存放 Node 和 `node_modules`。搜索工具和原生内核分别放在各自的 `bin/<摘要前16位>/`，安装器记录在 `.installer/`。更新不会覆盖正在使用的旧目录。
- Windows 默认安装到 `AgentClient`，运行时位于 `ClientRuntime` 子目录。npm 从 `artifacts/client/`
  同步，两端的 CLI 运行目录均为 `applications/ClientRuntime/`。macOS 的完整应用由 DMG 分发。
  安装器和官网的署名取自 `metadata.const.AUTHOR`。
- npm 工作区使用 `packages/launcher`、`packages/runtime-win32` 和 `packages/runtime-darwin`。
  运行记录位于用户状态目录的
  `reports/Run_<标识>/Recovery/`，终端输出和诊断日志分别写入 `output.log` 和 `debug.log`。
- 官网源码位于 `website/docs/`。发布流程向公共仓库的 `site/docs/` 同步，Cloudflare Pages 以此为构建根目录。

## 维护范围
- 执行边界由 Eidos 提供。
- 工具域边界：`device / bench / common / media / coding`
- 接口工具：协议请求、提取、校验和批量执行能力
- 文档拆分与同步：`README.md`、`docs/*.md`、`.github/workflows/sync-to-software-center.yml`

## 系统骨架
架构与实现按以下权威链维护：

```text
ARCHITECTURE.md
  -> constrains implementation

Server contract + protocol/schema + protocol/client
  -> 线上 wire 契约
```

`README.md` 和 `docs/` 只负责入口、解释与教学，不得反向定义 Architecture Truth。
维护时需要保证客户端架构、正式协议、实现与用户文档一致。

审批与恢复验收需要覆盖实际交付边界。核对内核审批请求的轮次及调用身份，确保未声明的动态工具被拒绝。
取消后按回执确认内核终态，缺少确认时保留待核对状态。分别测试供应商有用量和无用量的退出摘要。

## 执行边界

构建时不提供 `ZYRA_BIN` 也可以运行客户端。若运行时应用根目录和 `ZYRA_BIN` 均未提供
可执行的 Zyra，客户端隐藏两个 JS 工具，脚本内的桌面 SDK 也随之停用。
运行 `python -m pytest tests/integration/test_sky_mcp.py tests/infrastructure/sidecars/test_javascript_sidecar_bundle.py -q`
验证启动声明、开关、安装校验和同名冲突。设置 `SKY_TEST_ROOT` 为本机 Sky 构建的
`dist/cua_node` 绝对路径可用真实 MCP 服务验证握手、表单、同轮变量复用和迟到请求拒绝。
该用例使用模拟内核元数据。正式交付必须由 Zyra 验签，确认 `zyra verify sky --client pika`
通过且清单含 `sky_mcp.profiles.standalone` 和 `sky_mcp.profiles.scoped`，并在交互终端验证授权与拒绝。

若旧清单缺少 `sky_mcp`，先运行 `zyra check sky --client pika`，比较当前和最新的
`manifestSha256`。同一版本号可对应不同构建。固定清单的安装器若只授权旧构建，需要用配套的
Sky 归档和新版清单重新构建 Zyra。只更新 Sky 源码不会切换已安装的运行库。
从源码制包会同时运行工作进程和独立 MCP 测试。切换前客户端会核验候选版本的入口、工作进程和协议。

### 无 SDK 原生联调

使用只安装了 `requirements.txt` 的独立虚拟环境。客户端的 Terminal Quality 在各平台运行离线测试。
Eidos 仓库的 Native client contract 在主分支相关变更、每周和手动触发时检出公开客户端，
记录双方提交，用同一份内核源码比对协议模型并构建服务端。公开仓库的 PR 无需访问私有内核。
维护者可用 Eidos 的仓库变量 `NATIVE_CLIENT_REPOSITORY` 和 `NATIVE_CLIENT_REF` 配置受信仓库与提交，默认跟踪客户端主分支。

先完成上面的内核安装并设置 `EIDOS_SERVER_BIN`。在 macOS 或 Windows 执行以下命令。
联调使用本机回环模型、隔离状态目录和实际 Eidos 进程。开启 `--require-eidos` 后，内核缺失或用例跳过都会导致验收失败。

```shell
python -m pytest -p tools.eidos_ci -q -rs tests/agent/adapters/protocol tests/infrastructure/services/test_server_manage.py
python -m pytest -p tools.eidos_ci --require-eidos -q -rs tests/integration/test_native_kernel.py tests/integration/test_native_extensions.py tests/integration/test_native_notifications.py tests/integration/test_native_retry.py tests/integration/test_local_service_mcp.py
python -m pytest -p tools.eidos_ci --require-eidos -q -rs tests/integration/test_native_activity_pty.py tests/integration/test_native_interaction_pty.py tests/integration/test_native_turn_input_pty.py
python -m pytest -p tools.eidos_ci --require-eidos -q -rs tests/integration/test_native_file_search.py
```

文件搜索独立验收。仅安装内核的 CI 使用 `-m "not sky_runtime"`，单独分发的 JavaScript 场景需要上文的 Zyra 和 Sky。
完整验收保留该场景，可用 `-m sky_runtime` 在配齐运行库后单独复测。

- Chat Completions 推理强度和补丁审批中断需要包含 Eidos `bfe4a40e` 修复的交付包。请核对清单中的 `revision`，同一版本号可能对应不同构建。运行 `test_chat_effort_changes_after_interrupting_patch_approval` 可验证请求中的强度变化、文件终态与中断顺序，以及下一轮能否继续。
- Chat Completions 工具调用后的推理字段回传需要包含 Eidos `5eec626b` 修复的内核。运行 `test_chat_continues_after_parallel_commands_with_private_reasoning` 可验证同一条回复的正文、推理字段与并行工具调用一起回传，且推理正文不进入转录。
- `exec`、交互会话与 stdio MCP 通过 EidosClient 提交轮次。普通本地执行和只读审查无需云端服务。
- 通过 `--helix` 或 `/helix-link` 显式接入本地工具服务。`/helix-mode` 切换授权范围，下一轮由 Eidos 使用新的凭据连接。
- 宿主首次使用时在用户默认状态根的 `tool-service/signing.key` 创建私有密钥。同一用户的客户端可复用已验证的服务，工作区无法改写密钥路径。
- 更新前用旧客户端停止旧服务。新客户端拒绝接管旧版或身份不明的端口占用者。新服务停止时由宿主向已验证的实例发送签名请求。

维护要求：
- 如果改了工具过滤逻辑，必须同步更新对应策略测试和工具说明
- 如果改了 CLI 帮助或示例，也要确认 `README` 和 `docs/` 是否仍然对齐
- 不要在文档里承诺未实现的 REPL 指令
- 不要在 CLI、TUI、请求协议或会话状态中重新引入 `chat / fast / xtra`

外接 MCP OAuth 按 [OAuth 验收指南](mcp-oauth-acceptance.md) 验证浏览器回环、隐藏粘贴、按服务注销及系统凭据库，
再在对应平台执行真实服务验收；源码运行与安装产物的结果分别记录，Windows 检查不能
替代其他平台的浏览器与凭据库结果。

## 工具域边界
- `device`：应用与系统控制、UI 操作链
- `bench`：性能、稳定性与接口执行能力
- `common`：环境与基础能力
- `media`：截图、录屏、音视频处理与帧级流水线
- `coding`：原生 coding 工具、shell/git 受控执行

关键约束：
- 接口能力不是独立 `api` 域，而是归在协议执行这一侧
- 如果工具注册名、域名或能力归属变更，README、对应 playbook 和产品背景说明要一起改；只有状态所有权或系统边界变化时才修改架构权威文档

## 文档分层规则
- `README.md`：入口页，只保留最小上手、边界、速查和跳转
- `ARCHITECTURE.md`：客户端内部职责、状态所有权和生命周期
- `docs/README.md`：长文档索引，由 `website/docs/docs_manifest.json` 生成
- `docs/playbook.api.md`：接口约定与协议说明
- `docs/playbook.load.md`：云端压测、异步任务与结果收束边界
- `docs/playbook.media.md`：媒体命令与链路
- `docs/playbook.performance.md`：性能案例与典型跑法
- `docs/interactive-mode.md`：全部 REPL slash 命令、会话管理和输入约束的权威参考
- `docs/cli-usage.md`：全部 CLI 命令、选项和组合规则的权威参考
- [MCP 云工具](cloud.md) 覆盖可选云端压测和云沙箱的接入方式。
- `docs/architecture.md`：产品背景、使用入口、可选能力和生态介绍，不定义架构事实
- `website/docs/src/`：Astro + Starlight 展示组件、样式与站点入口页
- `website/docs/docs_manifest.json`：官网生成层的正文清单与专题摘要
- `website/docs/scripts/check_docs.py`：命令覆盖、manifest 和生成页链接校验
- `website/docs/scripts/check_site.py`：实际构建 HTML 的文件、资源、锚点和正式域名校验
- `website/docs/CLOUDFLARE.md`：Cloudflare Pages 部署说明

维护原则：
- 用户入口变重时，优先下沉到 `docs/`
- 维护者说明不要反向塞回 README
- `website/docs/src/content/docs/generated/` 和 `src/generated/` 只当生成产物看，不要手改
- slash 命令只在 `docs/interactive-mode.md` 维护完整说明，CLI 命令只在 `docs/cli-usage.md` 维护完整说明；README 和官网入口页只保留摘要

## 文档维护约定
- 标题统一使用中文标题，不再在标题尾部追加英文副标题
- README 和 `docs/` 内部链接统一使用仓库内相对路径
- 术语一旦在 README 中定稿，`docs/` 中应保持同一写法，不要派生近义口径
- 只要改了 `README.md`、`docs/*.md` 或 `LICENSE.md`，都应判断是否需要同步到 SoftwareCenter

### 工具文档约定
对模型直接暴露的工具，说明文本必须按“模型可读”和“MCP 客户端可消费”标准维护，不能把实现注释直接暴露成工具说明。

维护要求：
- 文档必须按真实能力写，不要承诺代码没有实现的行为
- 优先写“做什么 / 不做什么 / 前置条件或限制”，避免堆实现细节
- 工具说明应帮助模型判断是否该调用该工具，而不是解释内部实现过程
- 工具对外描述优先写在 `@mcp.tool(description=...)`，不要依赖函数 docstring
- 不要在 description 中重复 `domain / class / action / return` 这类内部标签；这些信息应由工具名、`meta` 和返回结构承担
- 不要在 description 中罗列完整参数清单；字段级说明应落到 `inputSchema`，优先用 `Annotated[..., Field(description=...)]` 或 Pydantic 输入模型
- 能力边界要写清：
  - 是否只下发命令
  - 是否会等待最终状态
  - 是否只看当前页面
  - 是否会自动滚动、自动点击、自动重试
- 前置条件要写清：
  - 是否依赖输入焦点
  - 是否依赖可滚动容器
  - 是否依赖系统权限、ROM 支持或输入法状态
- 不稳定或不建议依赖的能力要直接说明，不要写成默认推荐路径
- 参数默认值、可选值和实现保持一致；如果实现改了，doc block 要一起改
- 不要把“默认目录”“内部回填”“增强层自动传参”这类内部机制直接写进工具契约，除非它本身就是稳定能力边界

推荐写法：
- 第 1 句：这个工具实际执行什么动作
- 第 2 句：它不负责什么，或它的边界在哪里
- 第 3 句：它依赖什么条件，或在哪些情况下可能无效果/失败
- 句子里只点名真正影响选工具的关键参数，例如 `kind`、`saved`、`activity`
- 复杂参数多到一段 description 说不清时，优先补字段 description，不要把工具 description 写成参数手册

避免这样写：
- `D: / C: / A: / P: / R: / N:` 这类内部标签块
- “万能入口”“智能处理”“自动完成页面操作” 这类泛化表述
- 只写底层 adb 命令，不写实际能力边界
- 把内部增强层、模板表达式或临时实现细节写成用户契约

## 同步链路
同步工作流在：
- `.github/workflows/sync-to-software-center.yml`

当前同步目标：
```text
SoftwareCenter/Assets/Client/
  ├── README.md
  ├── ARCHITECTURE.md
  ├── AGENTS.md
  ├── LICENSE.md
  ├── metadata/const.py
  └── docs/

SoftwareCenter/site/docs/
  ├── astro.config.mjs
  ├── package.json
  ├── package-lock.json
  ├── scripts/
  ├── public/
  └── src/
```

命令或文档变更后的本地校验顺序：默认检查覆盖命令、全部 `docs/` 正文的清单登记及本地文档链接；生成后检查确认实际发布页面可达。

```bash
python website/docs/scripts/check_docs.py
python website/docs/scripts/sync_docs.py
python website/docs/scripts/check_docs.py --generated
cd website/docs
npm ci
npm run build
npx playwright install chromium
npm test
```

维护要求：
- README 和 `docs/README.md` 必须使用仓库内相对路径，不要写本机绝对路径
- 如果新增 `docs/*.md`，要确认：
  - `website/docs/docs_manifest.json` 已补清单
  - 运行 `website/docs/scripts/sync_docs.py` 后，`docs/README.md` 已自动补索引
  - README 是否需要补入口
  - 同步后相对路径仍可达
- 如果改了 `website/docs/`，要确认同步后仍映射到 `SoftwareCenter/site/docs/`
- 如果改了正文文档结构，记得同步检查 `website/docs/docs_manifest.json`
- 文档 PR 会运行发布契约、实际建站、文件与锚点校验，以及桌面和手机深浅主题下的搜索、键盘与无障碍验收；PR 校验不使用公共仓库凭据，也不执行同步
- `main` 的同步 workflow 依赖文档校验成功，再生成并校验页面、复制官网壳到公共仓库；同步入口在清理旧产物前校验发布清单和源文档链接


## 终端动态视觉质量基线（SPECTRUM II）

终端展示变更以 `Terminal Quality` 三平台工作流为累计门禁；它同时验证 Shell 渲染、
Markdown 流式输出、活动状态交接、静态动画模式、架构边界和真实终端输入。
只有对应提交的 CI 完整通过才可标记验收，不以被取消的工作流或理论帧率代替。

已确认的基线为 `bea99ec0fc393cb129a6082832ee3b381947513e`。
在源码仓库运行 `gh run view 47568557788` 可查看累计验收记录。
数据来自 2026-12-05 UTC 的 GitHub Actions 日志，Windows、macOS、Linux 均成功。

| 平台 | 功能测试通过 | 跳过 | 架构检查通过 | 真实终端通过（原有 + 交互） |
| --- | ---: | ---: | ---: | ---: |
| Windows | 1506 | 0 | 不适用 | 9 + 4 |
| Linux | 1505 | 1 | 139 | 9 + 4 |
| macOS | 1505 | 1 | 不适用 | 9 + 4 |

| 平台 | 40 列输入可见延迟（ms） | 100 列输入可见延迟（ms） | 最大合成耗时（ms） | 最大调度迟到（ms） |
| --- | ---: | ---: | ---: | ---: |
| Windows | 15.73 | 15.61 | 0.565 | 15.00 |
| Linux | 59.12 | 60.59 | 0.462 | 1.30 |
| macOS | 234.62 | 224.10 | 0.944 | 12.30 |

以上仅六个独立终端输入样本，每个宽度每个平台一次；观察活动时钟约 150ms，
各样本只有 3–4 次活动 tick，未观察到跳过截止时间。不能据此推导长期掉帧率、
P95、实际终端 FPS、资源占用或跨平台性能优劣。输入延迟包含终端驱动、事件循环和
画面观察开销；最大合成耗时不包含终端实际写屏耗时。

后续维护门禁：

- 每个平台分别以 40、100 列运行三次独立流式输入场景；每次至少投递 30 个增量，
  间隔 20ms，确认输入在输出结束前可见且最终草稿完全一致。
- 单次输入至画面可见不超过 1000ms（原门槛 2000ms；为 CI 防阻塞阈值而非产品 SLA）。
  测量超时仍为 2s，允许保留超出新阈值但成功上屏的慢样本。
- JUnit XML 保留各独立样本及活动时钟统计，失败样本的已取得指标也要保留；
  比较同平台、同宽度、同工作负载，不能把不同主机的结果直接归因于产品。
- `activity_ticks` 与 `activity_skipped` 表示时钟调度，`render_revisions`
  表示 Application 渲染版本变化，`activity_frames_unchanged` 表示重复活动帧过滤。
  这些指标不等同于屏幕实际 FPS 或系统级 CPU 使用率。
- 不为动画延迟真实工具、审批或正文结果；保留关闭动画、终端色深降级、
  输入所有权、正文完整性及陈旧事件不得复活的契约。

本地定向复验（安装项目依赖后，在仓库根目录运行）：

```bash
python -m pytest --import-mode=importlib -q -s -o junit_family=legacy --junitxml=cinematic-interaction.xml tests/frontends/tui/acceptance/test_pty_tui_interaction.py::test_stream_input_visible_during_sustained_output
```

`cinematic-interaction-<platform>` 是 CI 中每个平台的证据归档名称。

## 变更检查清单
每次涉及模式、文档或同步链路的改动，至少检查下面这些点：

1. README 的能力边界是否仍与实现一致
2. 系统级与客户端内部 Architecture Truth 是否仍由对应权威文档唯一维护
3. `docs/` 中对应说明是否只解释权威事实而未重新定义
4. 是否引入了绝对路径或失效相对链接
5. `sync-to-software-center.yml` 是否仍会把新增文档同步出去
6. `Docs 索引` 是否补到了新文档入口

## 适合新增深技术文档的场景
只有在下面几类情况，才值得继续加更深的技术文档：
- 新增工具注册机制或工具路由规则
- 新增模式或大改模式过滤逻辑
- 新增同步仓库、发布仓库或目录映射
- 新增面向用户的独立执行入口

否则优先保持当前文档层次，不要让入口文档重新膨胀。
