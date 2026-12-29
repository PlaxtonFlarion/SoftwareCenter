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

激活虚拟环境并按 `requirements.txt` 安装依赖后，在客户端仓库根目录选择入口。

| 目的 | 命令 | 结果 |
|---|---|---|
| 源码运行 | `python main.py` | 使用已就绪的本机内核和 SDK |
| 本机独立构建 | `python build.py` | 准备内核和 SDK，生成 `artifacts/client/`，无需下载服务、签名密钥或发布凭据 |
| 发行预演 | `python build.py release --installer` | 核验当前平台 npm 包并生成系统安装包，不上传 |
| 发布双端可选组件 | GitHub Actions → **Runtime Packages** → **Run workflow** | 选择 `main`，勾选 `publish`，发布 Windows 和 macOS 上的两个组件 |
| 正式发布客户端 | 两个平台分别执行 `python build.py release --publish` | 各自发布平台包，第二端核验同版本的两个平台包后自动发布启动器 |

本地构建和发行预演共用 `artifacts/client/`，每次构建都会重建这个目录。正式发行需要单独准备下列依赖和发布凭据。

## 统一客户端发布

在原生 macOS ARM64、Windows x64 各自的客户端仓库根目录执行。两端使用相同的客户端提交和 `metadata/const.py` 中的 `APP_VERSION`。命令会同步 npm 工作区版本，不会自动递增版本或提交文件。

1. 使用可信的同级工作副本 `../Eidos`、`../Sky`、`../Zyra`。准备 Python 3.12 虚拟环境、Node.js 24.22 以上的 24.x、npm、Rust 工具链和平台编译工具。内核从源码构建时请安装其仓库锁定的工具链。独立构建目录可避免并发重写依赖和产物。
2. 激活虚拟环境，执行 `python -m pip install -r requirements.txt`。有完整的 `../Eidos/dist/manifest.json` 时优先核验并使用交付包。没有清单时，命令会编译当前平台的服务及辅助程序，调用上游 `host_bundle.py stage`，生成配套 Python wheel，再通过现有安装入口校验。清单不合格会中止。
3. 默认在 Sky 中执行 `npm ci`、构建及宿主定向测试。已有可信平台产物时可将 `SKY_DIST` 设为包含 `manifest.json` 的绝对目录，跳过源码构建。两种方式都要经过协议和文件校验。
4. 构建机使用已锁定的 ripgrep 15.2.0 官方压缩包。优先读取 `.cache/runtime-rg/`，缺失或失效时从官方 Release 下载。可设置绝对路径 `RG_ARCHIVE` 指定离线归档。两种方式均核对归档与二进制 SHA-256。版本、目标及摘要见 `tools/runtime_rg.py`。
5. Zyra 分别制作内核、Sky 和 RG 的发行包，内嵌公钥、清单地址和最低序号。正式构建还会检查已发布的工具服务和桌面组件。客户端携带安装器、SDK 和许可声明，原生内核和其余组件按需安装。

| 命令 | 行为 |
| --- | --- |
| `python build.py release` | 本机预演，构建客户端并核验 npm 压缩包，不上传 |
| `python build.py release --installer` | 额外生成 DMG 或 Windows 安装程序，需安装 create-dmg 或将 ISCC.exe 加入 PATH |
| `python build.py release --sky-only` | 只预演脚本运行库，加 `--publish` 后独立发布，无需构建客户端 |
| `python build.py release --rg-only` | 只预演搜索工具，加 `--publish` 后独立发布 |
| `python build.py release --preview-sidecars` | 将本机已构建的工具服务和桌面归档加入预演，禁止与发布选项组合 |
| `python build.py release --publish` | 显式发布内核、Sky、RG 和当前平台 npm 包。双端同版本齐备后才发布启动器 |
| `python build.py release --publish --launcher-only` | 两端已发布但启动器未发布时单独重试，无需重编平台程序 |

### 打包产物

每次发行使用独立目录 `artifacts/release/<客户端版本>/<平台-随机标识>/`。脚本运行库原始输入位于同级仓库的 `Sky/dist/cua_node/`。以下为本次目录中的相对路径。

| 路径 | 内容 |
| --- | --- |
| `kernel/` | 本批次完整的原生内核组、配套 SDK wheel、许可和清单，仅供制包和校验 |
| `rg/bin/`、`rg/licenses/` | 单个搜索程序和分开的上游许可资料 |
| `public/<组件>/<平台>/<版本>/<完整摘要>.zip` | 下载归档。平台为 `win32-x64` 或 `darwin-arm64` |
| `public/<组件>/<平台>/stable.signed.json` | 对应签名清单 |
| `zyra.exe` 或 `zyra` | 供当前平台使用的可信安装器 |
| `*.tgz` | 客户端平台包与 npm 启动器。单组件构建不生成 |

系统安装包另存到 `artifacts/installers/`。原生组件的构建目录见[可选运行库发布](#可选运行库发布)。预演使用一次性密钥和回环地址，不读取生产凭据。在本次目录运行 `python -m http.server 48761 --bind 127.0.0.1 --directory public`，将 `ZYRA_INSTALL_ROOT` 指向全新临时目录，再用配套安装器验收。不要公开上传本次目录或分发预演客户端。

**首次正式发布**前先确认发行许可、签名和公证，按下文配置专用公开下载桶。先准备两端的工具服务和桌面组件，再逐端执行客户端发布。每个平台需使用未发布的客户端版本，完成预演并登录 npm。
发布入口复核公开地址，使用随包安装器实际安装并核验内核、Sky 和 RG，再上传 npm 包并比对完整性。启动器仅在两端同版本可下载后发布。已完成的单平台发布不会自动撤回。

## 安装执行内核

### 本机开发

将可信的 Eidos 仓库放在客户端同级目录，执行 `python build.py`。优先使用 `../Eidos/dist/manifest.json` 及配套文件。缺少交付清单时复用 `.cache/local-kernel/<平台>/`。无缓存或上游提交变化时，构建会调用上游构建工具生成平台程序组和 SDK wheel，此时需安装 Node.js、Git、Rust 和上游要求的编译依赖。也可用 `EIDOS_BUILD_DIST` 指向完整交付目录的绝对路径。文件校验失败会停止构建。

本机构建校验 SDK、程序组和许可，必要时将配套 wheel 安装到当前 Python 环境。生成的应用在 `schematic/kernel/` 内携带本机程序组、清单和许可，可以离线启动。该构建不生成 npm 包。源码入口默认读取同级交付目录或已准备好的本地缓存。配置了 `ZYRA_BIN` 或客户端根目录已有 Zyra 时，源码入口使用指定安装器。

macOS 完成资源复制和启动入口配置后，对宿主做本地临时签名并严格验证，最后复核内核或安装器的摘要。无需 Apple 账户，此步骤不包含 Developer ID 签名或公证。

### 发行构建

`python build.py release` 自动为构建子进程指定 `ZYRA_BIN` 和 `EIDOS_BUILD_DIST`。构建按清单校验平台原生组、SDK wheel 和许可，核对安装器内嵌的版本与原生组完整摘要，并通过 pip 的 `direct_url.json` 确认实际安装的 wheel。内核有变化时须提供新的 SDK 配套版本，不能用同一发行版本覆盖不同内容。

也可用 `python build.py kernel /path/to/dist --sha256 <manifest-sha256>` 从已知清单摘要安装开发 SDK。该命令仅缓存清单和许可，显式使用 `ZYRA_BIN` 且缺少同级交付清单时可离线复用。发行包的 `schematic/kernel` 仅保留 `kernel.LICENSE` 和 `kernel.NOTICE`。不要向源码仓库提交内核二进制。

首次使用本机执行能力时，宿主调用 `zyra verify kernel --client mind --expected-version <SDK版本>`，缺失时再通过 `ensure` 校验签名、下载和探测动态工具。服务启动时还要匹配 SDK 版本。旧 SDK 只使用仍获授权的对应版本。匹配失败会停止启动。

开发时也可以在同一份源码树中构建 `npm run build:server`，在客户端虚拟环境执行
`python -m pip install /path/to/Eidos/sdk/python`，将 `EIDOS_SERVER_BIN` 设为所生成程序的绝对路径。
开发路径只用于运行，发行构建需要平台目录内的文件。缺少原生程序时，安装集成测试会跳过，不能据此判断实机验收通过。

本地进程通过 stdio 通信。可用 `EIDOS_HOME` 指定独立且持久的状态目录，默认使用客户端状态根下的 `kernel/`。
没有客户端模型地址时可以在该目录的 `config.toml` 显式选择模型服务，使用 `AGENT_MODEL_KEY` 传递所需密钥。
受限工作区命令复用 Eidos 的沙箱。构建只需内核及对应平台的辅助程序，无需另备沙箱目录。桌面自动化和工具服务保持独立安装。
Windows 开发构建的 `eidos-server.exe`、`agent-command-runner.exe` 和 `agent-windows-sandbox-setup.exe` 应在同一目录。
内核配置未指定 `windows.sandbox` 时，客户端选择受限令牌后端 `unelevated`。会话的读写权限和审批策略仍按每轮设置生效。
Windows 宿主命令在 `workspace-write` 下使用工作区内独立的临时目录，命令结束后清理。只读模式不创建该目录。
Windows 受限命令由内核执行超时终止，宿主等待同一请求的回执。连接丢失时保留执行结果未知状态。

## 更换产品显示名

在 `metadata/const.py` 修改 `APP_DESC` 和 `APP_CN`，保留字符串字面量。版本和年份分别由
`APP_VERSION` 和 `APP_YEAR` 提供。使用可作为应用文件名的纯文本。官网从源码生成展示数据，
配置页和终端读取相同常量。订阅返回的网页品牌参数由服务端管理。

1. 如需换图，替换 `WINDOWS_ICON`、`MACOS_ICON` 指向的资源、安装背景及配置页
   `assets/static` 下的图标。官网标签页使用配置页的 SVG 图标，README 使用 `MACOS_ICON`
   指向的白底图标。官网构建时会将它复制到 `/app-icon.png`。
2. 在各平台执行 `python build.py`。Windows 由构建生成 `build/installer/product.iss` 和向导文案，
   再编译 `build.iss`。macOS 执行 `bash build.sh` 生成对应显示名和版本的 DMG。
3. 执行 `npm --prefix npm run sync:product` 同步三份包清单的版本与依赖版本。包描述保持中性，单独改显示名无需改清单。发布时使用
   `npm --prefix npm run sync:applications` 同步本机产物。执行 `npm --prefix website/docs run build`
   验证官网，并运行 `python -m pytest tests/distribution tests/website -q`。

改名保留 `mind`、`@craftline/mind`、`MIND_HOME`、`MIND_STATE_HOME`、原配置和凭据路径，
以及协议注册名、发布主体、安装目录、安装器 AppId、macOS Bundle ID 和发布地址。
许可证中的历史署名独立维护。上述标识若需迁移，应单独验证升级和跨版本兼容性。

### 可选运行库发布

从仓库根目录运行。客户端构建只重建 `artifacts/client/`，安装包输出到 `artifacts/installers/`。
npm 只同步客户端目录。可选运行库使用 `artifacts/runtimes/<组件>/<平台>/<版本>/`，
包含原生目录 `runtime/`、构建清单 `artifact.json` 和最终 ZIP。此目录不进入客户端或源码包。

推送运行库相关改动到 `main` 时，GitHub Actions 的 **Runtime Packages** 会在 Windows x64 和
macOS ARM64 上自动测试、构建并校验四个归档。普通构建不读取发布凭据，不上传运行包。

工具服务构建不下载、缓存或分发 ADB、FFmpeg、FFprobe 和 k6。构建和 `--upload-only`
都会拒绝夹带这些程序或旧依赖目录的归档。使用 Android 设备工具前，请安装 Android SDK
Platform-Tools，并在启动客户端的终端运行 `adb version` 确认可用。
平台构建脚本和产物路径见源码仓库中的 `sidecars/helix/compile.md`。

双端自托管定向验收可在 **Run workflow** 单独勾选 `self_hosted`，不使用发布凭据。正式发布时，在 **Run workflow** 选择 `main` 并勾选默认关闭的 `publish`。
两个原生任务分别向 R2 暂存不可变归档、读回核对，只通过任务输出传递摘要和修订信息。
汇总任务在双端成功后检查全部四个对象和清单修订号，随后逐份更新稳定清单。
任一构建或暂存失败时清单保持原样，已暂存的归档可能留在桶中。自动构建的 macOS 桌面包
使用 ad-hoc 签名，未公证。需要公证时使用以下本机签名流程。

| 命令 | 行为 |
| --- | --- |
| `python build.py` | 构建含本地内核的独立客户端 |
| `python build.py helix` | 构建工具服务，版本来自 `sidecars/helix/utilities/const.py` |
| `python build.py cua` | 构建桌面运行库，双端默认版本均为 0.1.0 |
| `python build.py runtimes` | 构建当前平台的两个运行库 |
| `python build.py runtimes --upload` | 构建新版本并自动发布 |
| `python build.py runtimes --upload-only` | 校验已有版本并发布，不重新编译 |

不带上传参数时，三个构建命令都允许重复构建同一版本。每个组件先在临时目录完成编译、归档和解压验证，
通过后再替换本机对应版本的产物。构建或验收失败时保留原包。需要保留旧归档用于回滚时，请先另存 ZIP 和 `artifact.json`。

两个上传选项也适用于单组件。`--upload` 只构建新的本地版本目录。重试发布已有归档使用 `--upload-only`。
该模式可加 `--station darwin` 或 `--station win32`，配合 `--helix-version` 和 `--cua-version`
选取指定版本。仅转移打包结果时，保留版本目录内的 ZIP 和 artifact.json 即可。
Windows x64 使用 .NET 10，macOS ARM64 使用 Xcode。工具服务需要 Nuitka 和对应平台依赖。
macOS 桌面包默认使用 ad-hoc 签名，分发公证包请在构建时提供
`--identity 'Developer ID Application: <持有人> (<TEAMID>)' --notary-profile '<钥匙串配置>'`。

开发、构建和发布统一执行 `python -m pip install -r requirements.txt`。发布工具放在 `tools/`，仅在上传时加载对象存储客户端并读取发布凭据。
在 GitHub 的 `runtime-production` 环境限制仅允许 `main` 发布。公开桶只读开放下载，禁止公开写入。首次发布前确认没有授权密钥、账户数据或内部调试文件，保留开源许可和上游出处。

- 环境变量 `PUBLIC_RUNTIME_BASE_URL` 指向直接映射到 R2 对象前缀的 HTTPS 目录，例如 `https://downloads.example.org/runtimes`，无需登录或重定向。
- 专用 Secrets 为 `PUBLIC_RUNTIME_R2_ACCOUNT_ID`、`PUBLIC_RUNTIME_R2_BUCKET`、`PUBLIC_RUNTIME_R2_ACCESS_KEY_ID` 和 `PUBLIC_RUNTIME_R2_SECRET_ACCESS_KEY`。凭据只允许目标桶的读取、列举和写入。
- 在受保护的仓库外目录生成 Ed25519 私钥，使用安装器仓库的 `node sign-release.mjs public-key <私钥文件>` 导出标准 Base64 公钥，保存到环境变量 `PUBLIC_RUNTIME_PUBLIC_KEY`。本机发布将绝对路径交给 `PUBLIC_RUNTIME_SIGNING_KEY`。工作流用签发步骤专属 Secret `PUBLIC_RUNTIME_SIGNING_PEM` 传递 PKCS#8 PEM。密钥只能选一种来源，不得提交到仓库。

客户端下载只使用公开归档和签名清单。对同组件、同平台、同版本，`version.json` 只允许绑定一个不可变的 SHA-256。切换前读回存储对象和公开地址，按原 ETag 条件写入 `stable.signed.json`。冲突时停止，检查并发结果。每份清单独立生效，保留上一版和旧客户端需要的归档。
签名有效期 90 天。启用仓库变量 `PUBLIC_RUNTIME_AUTO_RENEW=true` 后每周检查，在剩余 30 天内续签已验真的清单。也可显式运行 `python -m tools.runtime_storage renew`。修改期限时递增序号，保留原授权版本。
客户端可运行 `zyra rollback sky --client mind` 切回仍受授权且已安装的上一版，组件可换为 `rg`、`helix`、`cua`。全局修复需发布更高版本。签名源拒绝降级和重放。

### 发布时需要对齐的标识

- 本地工具服务注册名为 `tool-service`，MCP 端点为 `/tools/mcp`。客户端和服务端使用
  `https://auth.tools.local/issuer` 和 `tool-service-mcp` 校验签发者和受众。两端需要配套升级。
- 客户端和 npm 平台包均不捆绑工具服务。先发布独立服务归档和对应平台清单，再验证
  `mind upgrade helix`。工具服务从 0.2.0 起由宿主启动时传入本地认证凭据。新版本需配套宿主。
  安装根下的 `runtimes/<组件>/<平台>/<完整摘要>/` 存放工具服务与桌面组件，`runtimes/cua_node/<摘要前16位>/bin/` 存放 Node 和 `node_modules`。搜索工具和原生内核分别放在各自的 `bin/<摘要前16位>/`，安装器记录在 `.installer/`。更新不会覆盖正在使用的旧目录。
- Windows 默认安装到 `AgentClient`，运行时位于 `ClientRuntime` 子目录。npm 从 `artifacts/client/`
  同步，包内运行目录为 Windows 的 `applications/ClientRuntime/` 和 macOS 的 `applications/Client.app/`。
  安装器和官网的署名取自 `metadata.const.AUTHOR`。
- npm 工作区使用 `packages/launcher`、`packages/runtime-win32` 和 `packages/runtime-darwin`。
  运行记录位于用户状态目录的
  `reports/Run_<标识>/Recovery/`，终端输出和诊断日志分别写入 `output.log` 和 `debug.log`。
- 官网源码位于 `website/docs/`。发布流程向公共仓库的 `site/docs/` 同步，Cloudflare Pages 以此为构建根目录。

## 维护范围
- 执行边界：主动模型轮次与 `agent` 订阅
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

审批与恢复验收需要覆盖实际交付边界。核对 SDK 审批回调的轮次及调用身份，确保未声明的动态工具被拒绝。
取消后按回执确认内核终态，缺少确认时保留待核对状态。分别测试供应商有用量和无用量的退出摘要。

## 执行边界

构建时不提供 `ZYRA_BIN` 也可以运行客户端。若运行时应用根目录和 `ZYRA_BIN` 均未提供
可执行的 Zyra，客户端隐藏两个 JS 工具和嵌套依赖，`computer` 仍按自己的开关注册。
未安装 Sky 时可先验证注册行为和安装器边界，以下定向测试不启动真实 Sky。

```shell
python -m pytest tests/agent/application/config/test_feature_config.py tests/infrastructure/sidecars/test_javascript_sidecar_bundle.py tests/integration/test_native_kernel.py::test_local_registry_only_contains_host_extensions_and_script_dependencies -q
```

运行真实 JavaScript 集成测试前，将 `ZYRA_BIN` 设为可信 Zyra 可执行文件的绝对路径，
使用该程序为客户端预装支持 `node_repl.protocol = 1`、`nodeRepl.write` 和
`nodeRepl.capabilities` 的 Sky，并确认
`zyra verify sky --client mind` 成功。若指定 `ZYRA_INSTALL_ROOT`，安装、核验和测试
须使用同一目录。运行 `python -m pytest tests/integration/test_js_repl.py -q`
验证真实工作进程、会话复用和重置。此处沿用历史测试文件名，模型工具名为
`cua_repl_js` 和 `cua_repl_js_reset`。

先完成上面的内核安装，再运行 `python -m pytest tests/integration/test_native_kernel.py -q -rs`。
验收采用本机回环模型服务、隔离状态目录与实际 Eidos 进程。缺失 SDK 或原生程序造成的跳过不能视为实机通过。
不需要配置远端执行服务。

- Chat Completions 推理强度和补丁审批中断需要包含 Eidos `bfe4a40e` 修复的交付包。请核对清单中的 `revision`，同一版本号可能对应不同构建。运行 `test_chat_effort_changes_after_interrupting_patch_approval` 可验证请求中的强度变化、文件终态与中断顺序，以及下一轮能否继续。
- Chat Completions 工具调用后的推理字段回传需要包含 Eidos `5eec626b` 修复的内核。运行 `test_chat_continues_after_parallel_commands_with_private_reasoning` 可验证同一条回复的正文、推理字段与并行工具调用一起回传，且推理正文不进入转录。
- `exec`、交互会话与 stdio MCP 通过 Eidos SDK 提交轮次。普通执行和只读审查都不要求订阅服务。
- 本地执行模式不启用云端订阅，`agent listen` 在初始化终端和订阅连接前返回提示。
- 本地工具服务是可选能力提供者，由 `--helix` 或 `/helix-link` 显式接入，不下沉到 `CompositeToolRuntime` 自动启动；`/helix-mode` 只选择工具过滤器
- 工具过滤策略保留独立过滤模式，调用来源确定前不得复用为应用运行模式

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
- `docs/agent-mode.md`：订阅模式说明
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
