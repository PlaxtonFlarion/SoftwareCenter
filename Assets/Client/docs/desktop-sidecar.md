# 原生桌面 Sidecar

Sidecar 是由客户端启动和关闭的独立桌面进程，用来枚举窗口、观察界面、截图、操作原生控件和发送鼠标键盘输入。普通用户通过 `computer` 工具使用它。开发者可查阅下方的构建命令与私有进程协议。

| 你要做什么 | 从哪里开始 |
| --- | --- |
| 让客户端观察或操作本机桌面 | [在客户端中启用](#在客户端中启用)，无需先安装开发 SDK |
| 在 JavaScript 中组织多步操作 | [JS 用法与 skill 指引](#js-用法与-skill-指引) |
| 修改或验证 Windows 原生实现 | [构建与验证](#构建与验证) |
| 核对 macOS 支持范围和系统授权 | [macOS](#macos) |
| 接入或排查进程通信 | [私有 IPC v1](#私有-ipc-v1) |

桌面观察端口由 `agent/ports/desktop.py` 定义，进程传输由
`infrastructure/sidecars/desktop/` 实现。正式 Windows 版本使用独立 C# 进程，macOS 使用 Sky 的独立 Swift 进程。
两种平台均提供窗口枚举、界面观察、截图和输入；Windows 的观察与截图分别使用 UI Automation 和 Windows.Graphics.Capture，macOS 使用系统辅助功能与 ScreenCaptureKit，具体差异见文末平台章节。客户端通过单一 `computer` 工具调用，JS 使用现有 REPL 嵌套调用。
`computer` 与 `js_repl` 默认开启，仍按本次操作的权限规则审批。

有输入权限时，本轮第一次获准使用桌面后，各显示器四周持续泛光。每屏独立随机选择起点，
蓝色底光上叠加冰青色亮部，沿四边流动并向内起伏。扩散深度按屏幕短边的约四分之一计算，
限制在 188–312 个逻辑像素内，小屏最多占短边的 32%。系统关闭动态效果时保留静态柔光。
顶部的 **Esc 退出控制** 提示保持静止。枚举、截图、模型思考及后续审批期间，鼠标光晕始终跟随
实际位置，点按时额外扩散一次波纹。Windows 在蓝光亮起期间使用冰白代理指针替代标准系统光标。
macOS 的箭头由前台应用管理。用户移动鼠标不会中断任务，普通按键也不会被当成退出指令。

支持的按钮和文本框可通过系统辅助功能直接操作。即使另一个窗口挡住目标，也无需主动切到前台。
这种操作不移动鼠标，不绘制虚假的点击波纹。应用自身仍可能响应操作打开对话框或改变焦点。
普通点击、拖拽、滚轮和键盘操作继续使用真实输入，按前台和命中状态检查。

按 **Esc** 可随时退出本轮桌面控制，包括模型正在思考时。已经提交的输入无法撤销。
本轮后续桌面请求会被拒绝，`reset` 也不能解除停止状态。下一轮可重新获准使用。
代理给目标应用发送的 `ESC` 不会触发退出。桌面退出只负责停止本机桌面操作；
前台应用或终端仍可能响应同一次按键。

TUI 将相邻 `computer` 调用合并为一个两行区块：操作期间显示 `Using computer` 和当前动作，
调用间隙在同一位置提示正在核对结果；只有前方指示符播放动画，标题与正文不做扫色。
人工审批期间指示符暂停。助手正文、其他工具或回合终态到来时，区块原位收束为
`Used computer`，显示调用数量及失败、文本读回不一致或未确认的数量。该标题不表示应用中的任务目标已达成。
默认摘要隐藏输入文本、窗口引用和控件树。直接调用时，模型还会收到包含窗口、观察引用、控件树
或故障恢复建议的 `data` 和可选图片。客户端本地转录保留调用参数与结果摘要，不另存控件树和截图。
恢复历史时同样合并为静态摘要。中断不把尚未收到结果的调用标为成功。

## 构建与验证

Windows 开发使用 .NET SDK 10.0.403，安装在系统位置，不放入仓库。
`sidecars/cua_windows/global.json` 固定 SDK 基线，允许同 feature band 的补丁版本。
目标框架为 `net10.0-windows10.0.19041.0`；这是 API 编译基线，不代表该系统版本已完成验收。
Windows 发布配置生成 x64 自包含目录，携带 .NET 10 Windows Desktop Runtime；运行产物不要求
安装开发 SDK。尚未在未安装 .NET 的独立 Windows 机器上完成验收。

在 `sidecars/cua_windows` 中构建：

```powershell
dotnet restore DesktopSidecar.csproj --locked-mode
dotnet publish DesktopSidecar.csproj -p:PublishProfile=Windows -p:RestoreLockedMode=true
dotnet build ../../tests/fixtures/cua_windows/Fixture.csproj --configuration Release
dotnet build ../../tests/fixtures/cua_encoding/Encoding.csproj --configuration Release
```

在仓库根目录运行：

```powershell
. ./venv/Scripts/Activate.ps1
python -m pytest tests/infrastructure/sidecars/desktop -q
python -m pytest tests/infrastructure/sidecars/desktop -q --cua-native
```

第二条测试命令要求交互式 Windows 桌面，会打开专用测试窗口并操作真实鼠标键盘，期间应停止
手动输入。它断言控件树、截图、窗口引用失效、观察过期、资源上限、按钮计数、文本与按键释放。
重叠窗口夹具还检查后台操作时前台焦点和指针是否保持、文本读回与并发编辑保护。
未传 `--cua-native` 时原生测试明确跳过。
协议与故障测试使用独立进程替身，不把替身结果作为原生平台支持的证据。

JS 接入回归运行 `python -m pytest tests/integration/test_computer_integration.py -q`，要求 Node
22.22.0 或更高版本。真实 GUI 链路位于 `test_native_reliability.py` 的
`test_js_native_observation_and_reset`，同时验证生产工具注册、Node 与 C# 进程协作以及会话重置。
若执行环境阻止子进程管道或桌面访问，应在允许这些能力的测试环境运行，保留原错误证据。

### 单独验收 Windows Swift 候选驱动

在 Windows x64 安装 Swift.org 官方工具链及同版本运行库、Visual Studio C++ 生成工具和 Windows SDK，
准备可读取 Sky 的 Git。打包脚本按 Swift 6.2.3 的标准安装布局核对 `Toolchains` 和 `Runtimes`，
在能找到 `swift.exe` 的开发者终端中运行。
运行下列命令前，按上文构建 Windows 测试夹具，并确保可以安全操作交互桌面。

```powershell
python -m tools.desktop_candidate
python -m pytest tests/infrastructure/sidecars/desktop -q -rs --cua-native --cua-windows-executable "<上一条命令打印的绝对路径>"
```

第一条命令在临时目录检出与脚本运行库相同的 Sky 提交，调用 `drivers/computer/build_windows.py`
运行 Swift 测试、构建驱动并收集依赖。宿主验证 JSONL v1 握手、输入及截图能力和空活动关闭。
通过后只保留 `artifacts/candidates/sky-windows/<提交>/`，同一目录不会被覆盖。
第二条命令让 Windows 原生测试和 JS 联调使用指定的候选程序，路径有误会直接失败。
候选包没有发布清单。生产构建、安装器和客户端继续使用 .NET 目录与校验规则。
候选包通过握手后，仍须在 Windows 真机验证输入保护、焦点、Esc、松键、覆盖层和截图。

<a id="enable-in-client"></a>

## 在客户端中启用

首次获准调用 `computer` 时，Zyra 通过公开签名清单获取桌面运行库。
默认安装在客户端安装根的 `runtimes/cua/win32-x64/<完整摘要>/desktop-sidecar.exe`。
状态根只保存提示和检查时间。主 wheel、源码分发和客户端安装包不携带桌面运行库。

首次安装展示下载进度，总时限 900 秒，安装耗时不占用原生 IPC 时限。
安装器检查签名、目标、归档大小、摘要、解压路径与目录内容。中断时回收进程，
下次持锁安装会清理未完成的暂存目录。首次启动和复用时均复核平台文件。

当前工厂固定已核验的入口。后台检查失败不打断活动会话。新版本独立保存，
切换不会覆盖已有目录。文件损坏时停止使用该目录，修复前先退出使用该版本的所有进程。

Windows 的原生定向测试默认读取 `artifacts/runtimes/cua/win-x64/0.1.0/runtime/`。
在仓库根目录使用 `python build.py cua --cua-version <版本>` 构建完整归档。
上传与重试参见[可选运行库发布](maintainer-guide.md#可选运行库发布)。安装器按平台独立读取签名清单。
已安装的旧版客户端不会自动使用源码改动。

在仓库根目录启动本次源码版本，无需修改全局配置：

```powershell
. ./venv/Scripts/Activate.ps1
python main.py
```

默认开关如下；已有配置显式设为 `false` 时仍会关闭对应工具：

```toml
[features]
computer = true
js_repl = true
```

两个开关独立。`computer` 可直接调用，JS 用法需要启用 `js_repl` 并[配置本地运行时](cli-usage.md#本地工具)。关闭 `computer` 时不注册工具，
不探测或启动原生进程。切换开关后重启客户端。可用查询：

> 使用 computer 枚举窗口，找到我指定的计算器窗口，读取控件树并展示截图，然后停止。

观察和输入都使用本地桌面审批，绑定当前会话、轮次和调用 ID。审批卡展示动作和参数，仅支持本次
批准、拒绝或取消；拒绝不会启动原生进程。`workspace-write` 和启用功能本身不授予桌面权限。
显式 `full-access` 预设沿用完整权限语义，不再弹出审批；受限沙箱搭配 `never` 时明确返回
`approval_required`。本地审批类别不会扩展服务端 `tool.approval` 协议。`reset` 是资源清理，不弹审批。

## JS 用法与 skill 指引

先枚举并读取结果，再选择真实窗口引用：

```javascript
var desktopWindows = await host.tool("computer", {action: "list_windows"});
console.log(desktopWindows.data);
```

确认目标后用刚取得的引用观察。下例中的 `实际窗口引用` 必须替换为枚举结果：

```javascript
var desktopObservation = await host.tool("computer", {
  action: "observe", window: "实际窗口引用", screenshot: true
});
console.log(desktopObservation.data);
await host.emitImage(desktopObservation);
```

所有本地工具的结构化元数据始终从 `result.data` 读取，与是否有图片无关。
`host.tool` 成功返回的对象没有顶层 `ok`，工具失败会抛异常；不要用 `result.ok` 判断成败。
坐标以截图左上角为原点，必须满足 `0 <= x < image.width`、`0 <= y < image.height`；
`bounds.x/y` 是窗口在屏幕上的位置，不应叠加到传入的截图坐标。
`output` 是展示内容，有图片时为图片内容数组；不要把它当作观察对象或丢弃结果外层。
`host.emitImage(result)` 只展示显式提交的图片。禁止把 Base64 整段打印到日志。
JS 交互脚本优先用 `var` 保存结果，避免重复声明 `const/let`；辅助依赖先定义再创建调用它的函数。
坐标动作必须沿用同一份带截图观察的 `data.observation`，不要另取无图观察覆盖它。
`invoke` 与 `set_value` 只接受控件索引。`click` 也支持索引，`move/drag/scroll` 必须使用截图坐标。

先看窗口的 `foreground` 和控件的 `focused`，再按 `tree.nodes[].actions` 选择动作。
数组为空表示该控件没有可直接调用的操作。仅凭控件名称或角色不能推断支持情况。
先核对目标和操作意图。下面的示例仅列出本次可直接操作的控件。

```javascript
var controls = desktopObservation.data.tree.nodes.filter(node => node.actions.length > 0);
console.log(controls.map(({index, role, name, actions, focused}) => ({index, role, name, actions, focused})));
```

| 动作 | 参数 | 行为 |
|---|---|---|
| `list_windows` | `action` | 枚举有界窗口列表，`foreground` 表示枚举时处于前台 |
| `observe` | `action, window, screenshot` | 读取控件树，按布尔开关返回截图 |
| `validate_observation` | `action, window, observation` | 校验当前引用，不构成后续输入授权 |
| `activate` | `action, window` | 显式请求前台激活，成功后重新观察 |
| `invoke` | `action, window, observation, target` | 通过 `{element: index}` 直接调用已声明该动作的按钮一次 |
| `set_value` | `action, window, observation, target, text` | 通过 `{element: index}` 替换文本框全部内容，空串清空，最多 2048 个 UTF-16 单元，不能含 NUL |
| `click` | `action, window, observation, target, button, count` | target 为 `{element: index}` 或 `{x,y}`；button 为 left/right/middle，count 为 1/2 |
| `move` | `action, window, observation, target, duration_ms` | 移动到截图坐标，duration_ms 为 0–1200 |
| `drag` | `action, window, observation, start, end, duration_ms` | 窗口内左键拖拽，时长 50–1200 ms |
| `scroll` | `action, window, observation, target, delta_x, delta_y` | 每轴 -20–20 格，正值向右/上，不允许两轴同时为零 |
| `press_key` | `action, window, observation, keys` | 1–4 个不重复大写按键，例如 `["CTRL","A"]`；每次都会释放 |
| `type_text` | `action, window, observation, text` | 最多 2048 UTF-16 单元，支持中文与 emoji，不使用剪贴板 |
| `reset` | `action` | 关闭当前桌面会话并作废全部引用 |

面向模型的 skill 应要求：先枚举、确认唯一目标、观察后再决定下一步；不猜测窗口或控件引用。
窗口变化、观察过期或 `reset` 后必须重新获取引用。每次输入后重新观察并核对应用结果；
`eventsSubmitted` 记录提交数量，直接调用一次控件计为 1。`requiresObservation` 始终为真。
成功回执中的 `effect` 表示提交后能核对的事实。

| `effect` | 核对结果 |
|---|---|
| `confirmed` | `set_value` 后同一控件的读回值与请求文本逐个 UTF-16 单元相同 |
| `mismatch` | 已提交替换，但读回值不同，例如应用自动调整了大小写 |
| `unverifiable` | 无法读回，或该动作没有可直接核对的文本结果，包括按钮调用、物理输入和激活 |

工具只在 `effect="confirmed"` 时返回 `verified=true`。读回一致不能证明保存、发送等后续业务已经完成。
部分错误附带 `nextAction`，建议重新枚举（`list_windows`）、重新观察（`observe`）或停止（`stop`）。
该建议不会自动执行。结果不明确或读回不同都要先重新观察，
不自动重试，也不自动改用前台点击或键盘输入。审批与会话记录仍包含调用方提交的参数。
收到 `user_interrupted` 或 `input_stopped` 后停止本轮桌面调用，不自动 reset 或重试。
普通 `console.log` 不替代
`host.emitImage()`；专用视觉预览不代表已经操作桌面。无树或截断状态须按原结果说明。

## 会话所有权

组合根注入执行与生命周期两个端口；`agent/harness/sessions/desktop.py` 按 `sid` 惰性持有原生会话，
最多 128 个条目。一个客户端进程内的操作共享 FIFO 锁；根会话、子代理和后台会话隔离引用。
Windows 在系统交互会话内使用命名互斥锁，跨进程冲突明确返回 `desktop_busy`，不隐式排队重试。
释放守护进程拥有该锁和有界按下记录，私有管道断开时先释放按键，再放开锁。

每轮的直接和 JS 嵌套调用共用同一桌面活动及指针反馈，互斥锁与按下状态按单次输入释放。
完成、失败或取消时，工具排空后关闭活动、移除退出监听并作废观察；正常收尾保留
原生进程和窗口引用。下一轮输入必须重新观察。活动收尾失败会回收原生进程。

工作目录或权限信封变化时，下一次获准调用先关闭原生进程再创建新会话。超时、通信失败或
活动调用被取消时回收进程；等待关闭的调用被取消不会中断后台清理。队列中的已关闭会话
拒绝执行。语义错误（例如过期观察）不重建进程，也不重放动作。

`computer` 的 `reset` 只清理桌面资源，保留 JS 变量；变量里的旧引用随即失效。
`cua_repl.js_reset` 只重置 JS 内核。会话结束、删除、子代理关闭和宿主退出均清理两类资源。
原生进程关闭失败保留所有权供后续关闭重试，不把失败记作已回收。
JS Cell 的时间预算不包含宿主工具或审批等待；这些等待由对应工具生命周期负责超时和取消。
取消最后一个审批等待者会清理审批卡，不会在 JS 已结束后继续等待孤立确认。

## 蓝光预览

Windows 原生程序提供独立视觉预览。在 `sidecars/cua_windows` 目录运行：

```powershell
dotnet run --configuration Release -- --preview-glow 45
```

各显示器边缘显示宽幅蓝色柔光，四角填满，不绘制边框线；另用独立小窗口展示冰白代理指针、
移动轨迹和波纹。窗口不取得焦点、不进入任务栏，并设置鼠标穿透。
时长参数为 1–120 秒，出现和结束时渐变；按 Esc 可提前关闭。

指针按目标窗口的逻辑短边温和适配，绘制比例限定在原始设计的 37.8%–44.8%，主体高约
17–20 DIP，透明承载窗口约 54–65 DIP，包含柔影和波纹空间。预览按显示器范围适配。
目标物理尺寸先按指针所在显示器的 DPI 换算，系统显示缩放只应用一次；热点、柔影和
点击光圈使用相同比例，切换目标尺寸后重新定位，保持实际点击点不偏移。
箭尖始终对准真实鼠标落点，速度只影响箭身的倾角和光晕形状。点击短暂按压回弹，拖拽时
光晕收紧并保留小光圈，成功放下后扩散一道较轻的波纹，取消拖拽则直接复原。
滚动沿提交方向显示一道短弧。关闭系统动态效果后保留指针定位和静态拖拽标记。
预览依次演示移动、点击、拖放和滚动，进入退出淡出时立即停止指针移动和新波纹调度。
每屏柔光使用按周长衔接的四条边缘纹理，宽幅底光叠加不同速度的高光和微弱逆流。
各层独立随机选取初相、速度和调速周期，亮部在转角处向外沿收拢。硬件渲染跟随 WPF
合成回调，最高每秒更新 60 次；纯软件渲染使用单独的调度时钟和更密的纵向采样。
指针与柔光各自按实际经过时间计算，停帧后跳过积压的位置。柔光只在窗口可见且
系统允许动态效果时调度，贴图繁忙时跳过提交。窗口关闭由 WPF 应用生命周期统一处理，
退出后再报告剩余窗口数量。
退出诊断 `frameTiming` 提供调度间隔的样本数、均值、P95、P99、最大值和超过 34 毫秒的次数；
排除启动首秒与退出淡出。这些数值不等同于显示器呈现帧率，也不测量真实输入延迟。

此独立预览不会生成真实输入，允许被捕获以便视觉验收。`computer` 的操作覆盖层复用同一
蓝光和指针绘制，按系统指针位置移动，并使用 `WDA_EXCLUDEFROMCAPTURE` 排除捕获。
指针的 Win32 分层窗口与全屏柔光各自使用独立的消息线程。指针线程通过系统位置通知和
代理的移动提交获取最新坐标，直接移动已绘制的小窗口，光效或尺寸变化时才更新像素。
为覆盖系统合并的位置通知，移动时用高精度定时器每 2 毫秒补采样，静止 150 毫秒后停用。
最多保留一个待处理的采样请求，不排队补播旧坐标。动作结束后保留当前尺寸，让波纹自然淡出。
代理移动和滚轮用独立高精度计时器，按每秒 120 次的目标节奏调度。停帧后按实际时间继续，
不补播错过的位置。点击和拖放的视觉反馈异步绘制，输入无需等待动画完成。
同一次活动中，每个显示器复用一个穿透窗口，柔光更新不改变居中退出提示和窗口边界。
显示布局或 DPI 发生变化时，柔光线程合并系统通知，保留边界未变的窗口并更新其物理位置。
独立键盘钩子只将外部 Esc 按下视为退出，触发后注销并关闭覆盖层与采样时钟。
活动开始时，独立守护进程将 Windows 标准系统光标临时替换为透明光标。登录会话内共享这一
替换状态，最后一个活动结束、按 Esc 或原生进程崩溃时由守护重载当前光标方案。
物理输入期间还会隐藏目标输入线程的光标，动作结束时立即撤销对该线程显示计数的调整。
单击将最终定位、按下和抬起同批提交，拖拽首尾和滚轮分别与定位同批提交。
窗口位置或 DPI 变化、失焦或遮挡时仍会拒绝不安全的输入，柔光保持在显示器边缘。
可在专用窗口执行 1200 毫秒移动来观察指针和蓝光，随后等待并手动移动鼠标核对跟随效果。
原生测试 `test_glow_preview.py` 验证预览窗口显示、前台保持、穿透样式、小窗口尺寸、
指针移动与蓝光位置独立、自动关闭及非法时长。捕获夹具按进程定位可捕获的预览窗口，
对比间隔帧的四边光量、中心和提示区，避免把动态窗口作为稳定的输入观察目标。
`test_native_input.py` 检查跨调用持续显示、外部鼠标移动、按键区分、空闲与拖拽时按 Esc、
捕获排除、点击和资源回收，并实际绘制系统箭头与文本光标验证透明和恢复状态。原生夹具
在同一个指针控件上采集不同动作的画面，核对热点、波纹方向、拖拽取消及动作结束后的复原。
多屏与混合 DPI 仍需在相应设备验收。

完整模型链路可在 Windows 交互桌面运行：

```powershell
dotnet build tests/fixtures/cua_windows/Fixture.csproj --configuration Release
python -m tests.manual.cua_visual_acceptance --directory .cache/cua-visual-acceptance
```

证据目录必须不存在；先构建原生测试夹具。该脚本通过操作系统 PTY 启动实际 `main.py`，使用
当前模型配置和独立运行状态，由模型调用 `computer` 完成移动、点击及中文输入。采样器只读
专用窗口的计数、文字和覆盖层状态。通过条件包括 12 次成功移动、无工具失败、计数和中文输入
正确、各屏柔光和指针持续可见、轮次结束收起提示且进程退出后窗口全部销毁。
采样记录不等于显示器呈现帧率，主观流畅度仍需现场观察。

## 私有 IPC v1

每个进程对应一个桌面会话，使用 UTF-8 JSONL。启动参数为 `--parent-pid <pid>`。
stdin EOF 正常退出，半帧 EOF 或超限请求非正常退出；父进程退出后原生进程结束。
stdout 只写协议，stderr 用于有界诊断。

```json
{"v":1,"id":"unique-request-id","action":"hello","parameters":{}}
```

成功响应只含 `v`、`id`、`ok: true`、`result`；失败响应只含 `v`、`id`、`ok: false`、
`error: {code, message}`。未知、缺失、重复字段均拒绝。请求 ID 不可重复使用。

| 操作 | 参数 | 结果 |
|---|---|---|
| `hello` | `{}` | 版本、平台、支持动作、`controlActions`、坐标单位、捕获与输入能力 |
| `list_windows` | `{}` | 不透明窗口引用、标题、进程、边界、显示缩放、最小化状态、`foreground` 和截断标记 |
| `observe` | `{window, screenshot}` | 观察引用、采集时间、边界、含 `focused` 与 `actions` 的控件树和可选 PNG/JPEG |
| `validate_observation` | `{window, observation}` | 当前有效时返回 `{}`，失效返回结构化错误 |
| `activate` | `{window}` | `{eventsSubmitted, requiresObservation:true, effect:"unverifiable"}` |
| `input` | `{window, observation, operation}` | `{eventsSubmitted, requiresObservation:true, effect}` |
| `end_activity` | `{}` | `{stopped: boolean}`，报告收束前用户是否已按 Esc，空闲时返回 false |

握手结果必须声明 `activityScope="turn"`、三个观察操作和 `end_activity`，
`inputSupported=true` 必须同时声明 `activate/input` 和 `controlActions=["invoke","set_value"]`。
无输入权限时 `controlActions` 与每个节点的 `actions` 均为空数组。控件操作使用
`{kind:"invoke",target:{element:index}}` 或 `{kind:"set_value",target:{element:index},text}`。
握手与收束不启动活动，
收束只由宿主驱动，不对模型暴露。宿主核对观察结果与握手声明的坐标单位。
客户端和原生运行库须配套发布。双方通过严格校验握手字段拒绝不匹配的版本，
避免不支持按轮收尾的宿主在空闲时遗留提示与监听。

请求限制 64 KiB、响应限制 32 MiB，均包含帧末换行；窗口上限 128；控件上限 256、深度上限 8；
截图上限 1600 万像素和 8 MiB 编码数据；请求身份缓存上限 10000。
原生侧先编码 PNG，超过 1 MiB 优化目标时尝试 JPEG 90/85 质量、4:4:4 色度；
优先保留原尺寸，达到质量下限仍超过 8 MiB 时才等比例缩小。1 MiB 是优化目标，
不是强制牺牲分辨率的上限。图片格式、实际宽高与观察缓存同时返回。
客户端交付前与服务端统一校验完整结果 16 MiB、普通内容 2 MiB、单图 8 MiB；
预算计入 Base64 和元数据，多图合计不得超限。错误包含位置和字节数，不记录图像正文。
不可重试交付错误停止自动恢复，保持旧轮恢复门禁；补交复用冻结结果，不重新执行桌面动作。
控件树有软时间预算，单次第三方 UIA 调用仍可能阻塞；Python 请求硬超时后终止整个进程。
stderr 输出带 `id/action/phase/code` 的结构化失败诊断，`phase` 区分 `startup`、`communication`、
`observation`、`input`、`overlay` 和 `cleanup`，不记录参数正文或图片，宿主仅保留末尾 4 KiB；
超时、取消、通信断开不自动重放动作。工具调用记录仍遵守既有会话留存规则。

Windows 原生读取器按 8 KiB 分块读取并保留未消费的数据，支持一帧跨多个分片和一次读取多帧。
UTF-8 字符在完整帧组成后解析；达到 64 KiB 的完整请求可接受，超过限制或半帧 EOF 会终止传输。
窗口枚举用临时索引复用已有引用，避免逐窗口扫描上一轮全部引用；该索引不延长引用生命周期。
专用消息线程持有 WinEvent 钩子，记录被枚举窗口的代次和窗口级事件修订；枚举索引之外的
条目被清除。会话关闭在安装钩子的线程注销钩子并结束消息循环。

观察 adapter 的并发关闭共用一个任务。普通桌面请求的硬截止时间为 30 秒，以覆盖资源管理器
首次启动后的 UIA 读取和窗口截图；超过截止时间仍按不可重放错误处理。关闭先取消正在交换的请求、拒绝尚在排队的请求，
再发送 EOF，同时分块丢弃剩余 stdout 并排空 stderr，避免满管道阻塞进程退出；
两秒内未退出则终止进程。调用方取消对 `close()` 的等待不会取消后台回收，后续 `close()`
仍等待同一回收任务。桌面请求超时必须是有限正数。

Windows 窗口边界采用物理屏幕像素，控件边界相对窗口左上角；截图宽高采用图片像素。
`displayScale` 是显示缩放，不能直接当作截图转换倍率。坐标输入按本次实际图片宽高映射到同次
窗口物理边界，必须在截图内；没有截图的观察只允许控件索引定位。混合缩放仍需实机验收。
Windows 使用窗口句柄、进程 ID、线程 ID 和事件代次校验引用，销毁或重建使旧引用失效。
观察前后检查身份、窗口状态、边界、DPI 和事件修订，变化时拒绝交付混合状态结果。
WinEvent 通知异步到达，这不是对任意句柄复用竞争的原子保证；输入路径仍须在实际执行时
重新校验目标，不能把提前调用校验当作安全锁。

原生会话保存每窗口最新一条观察，总数不超过 128；每条最多持有 256 个 UIA 控件身份与边界，
不保留图片副本。控件输入前检查 RuntimeId、位置、启用/可见状态；每次输入尝试后作废观察。
有效期从观察完成按单调时钟计 120 秒，为模型、传输和审批留出时间；
每次枚举、观察或校验时淘汰过期和离开枚举范围的条目。窗口身份、几何、事件修订仍在输入前校验；
控件输入还检查实时名称、AutomationId、RuntimeId、位置与可用性，不能仅凭未超时执行。
再次观察先作废旧记录，即使刷新失败也不能复用旧观察。错误分类如下：

| 错误 | 含义 |
|---|---|
| `stale_observation` | 观察过期、被替换、已失效或不属于本会话/窗口 |
| `stale_window` | 原生身份或窗口代次已失效，需要重新枚举 |
| `window_changed` | 边界、DPI、窗口修订、控件身份、能力或待替换内容发生变化，需要重新观察 |
| `control_disabled` / `control_unavailable` / `control_changed` | 控件已禁用、不可用或目标属性已变化 |
| `window_unavailable` | 窗口隐藏、最小化、被系统隐藏或无法读取边界/DPI |
| `desktop_busy` / `input_busy` | 其他进程正在输入，或 Windows 报告按键按下；后者带虚拟键码，尚未提交输入，释放后重新观察即可，无需 reset |
| `focus_changed` / `target_obscured` | 前台窗口、键盘焦点控件变化或物理输入目标被遮挡 |
| `input_interrupted` | 已提交部分事件后停止，或控件调用结果未知。必须观察，不可重放 |
| `user_interrupted` / `input_stopped` | 用户按 Esc 中断当前动作或已退出本轮活动，禁止本轮再次操作 |
| `input_monitor_unavailable` | 无法可靠监听 Esc，停止控制并回收原生进程 |
| `desktop_unavailable` / `input_rejected` | 交互桌面不可用、节点未提供请求的动作或系统拒绝输入。不自动提升权限 |
| `overlay_unavailable` / `input_guard_unavailable` | 视觉覆盖层或释放守护初始化/通信失败 |

校验失败后记录失效。移动后恢复原位置仍会因事件修订变化而拒绝旧观察。
这些检查不保证应用内部内容原子不变；控件索引只对本次观察有效，不是可永久复用的对象。

最小化或隐藏窗口明确不可观察；控件树无法读取时返回 `tree.error` 和截断事实。
UIA 在无窗口的 MTA 线程执行。会话通过 `Interop.UIAutomationClient` 使用 `IUIAutomation2`，
关闭 `AutoSetFocus`，批量读取观察属性。只为同进程、可用且具有可见边界的按钮和非密码编辑框
检查 `InvokePattern` 和 `ValuePattern`。执行前重新检查窗口归属、控件状态与实际模式。
两端对可读可写的非密码文本框只缓存原值摘要，提交前内容变化即拒绝覆盖。摘要与读回正文不进入 IPC。
观察中有明确焦点控件时，按键前和文本分段间核对同一控件。焦点变化会停止本次输入，桌面活动继续。
截图在会话内惰性创建并复用一个 D3D 设备，关闭会话时释放；
WGC 帧池、捕获会话、帧和图像资源按请求释放，并限制等待首帧的时间。
观察引用和校验成功均不提供输入授权。

## macOS

Swift 原生实现位于 Sky 的 `drivers/computer`，最低 macOS 14.2，仅支持 ARM64。
构建需要可读取 Sky 的 Git。打包脚本按 `tools/sky_source.py` 中的固定提交检出源码，
自动运行包内 Swift 测试，再构建 `desktop-sidecar`。签名前将许可、源码地址、提交号以及对应的
`SkyComputer-source.zip` 放入 `DesktopSidecar.app/Contents/Resources/`。
构建基线为 Xcode 26.3 / Swift 6.2.4；运行成品使用系统框架，不需要 Swift 或 .NET SDK。
Intel、Rosetta 下的 x64 Python 和低于 14.2 的系统明确返回 `unsupported_platform`。
单一 `computer` 工具、审批、JS 嵌套调用和 Harness 会话生命周期保持共用。

在仓库根目录构建开发包与测试夹具：

```sh
source venv/bin/activate
python build.py cua --cua-version 0.1.0
swift build --package-path tests/fixtures/cua_macos --scratch-path .cache/cua-macos-fixture --configuration release --disable-sandbox
python -m pytest tests/infrastructure/sidecars/desktop/test_macos_native.py --cua-native -q -rs
```

构建目录不可覆盖。同版本重新构建时，使用组件脚本
`python sidecars/cua_macos/build.py --version 0.1.0 --output <新目录>`。
根目录的 `build.py cua` 使用统一产物目录。测试默认使用
`artifacts/runtimes/cua/macos-arm64/0.1.0/runtime/DesktopSidecar.app/Contents/MacOS/desktop-sidecar`，
其他产物通过 `--cua-macos-executable <绝对路径>` 指定。未授权 GUI 测试会明确跳过；
协议、父进程退出、输入租约、背压与真实 bundle 安装测试无需代替系统授权。
GUI 验收只操作专用测试窗口，执行时停止手动输入。

bundle identity 固定为 `com.axionixlabs.desktop-sidecar`。默认 `--identity -` 生成 ad-hoc
开发包，不能当作已公证发布包；重编译改变 cdhash，不能承诺 TCC 权限随开发版升级保留。
正式发布使用同一 Developer ID 团队、bundle identity 和 helper 入口：

```sh
python build.py cua --cua-version 0.1.0 \
  --identity 'Developer ID Application: <持有人> (<TEAMID>)' \
  --notary-profile '<现有钥匙串 profile>'
```

脚本执行 hardened runtime 签名、notarytool 提交、staple、Gatekeeper 校验，成功后才发布新目录。
`artifact.json` 记录完整文件清单、版本、架构、签名身份、公证状态和归档 SHA-256；
`runtime/` 只包含 app bundle，ZIP 不带 SDK、构建缓存或测试夹具。
ad-hoc 包可以通过下载清单分发用于验证，仍不代表 Developer ID 签名、公证或跨机器运行验收已完成。

Zyra 安装目录为客户端安装根下的
`runtimes/cua/darwin-arm64/<完整摘要>/DesktopSidecar.app/Contents/MacOS/desktop-sidecar`。
宿主复核设备架构、部署目标、文件权限和完整签名，保留系统隔离与 Gatekeeper 检查。
运行 `python build.py cua --export-only --cua-version <版本>`
可用已验收的 ZIP 重新生成签名清单和手动上传目录，不重签应用或重压缩。不同平台的签名清单分别生效。

首次系统授权可显式运行开发包入口 `--request-permissions`，按 macOS 提示打开
“系统设置 → 隐私与安全性”中的辅助功能、屏幕与系统音频录制、输入监控。
普通握手只做预检，不主动弹窗。系统验证由用户完成，不修改 TCC 数据库。
授权后关闭旧会话、reset 并重新握手；`captureSupported` 与 `inputSupported` 分别报告，
输入还要求事件投递和监控可用。宿主审批不替代 TCC；权限实际归属必须用当前启动链路验证，
不能仅凭设置开关推断成功。撤销或升级后同样需要重新验证。
从 IDE 或终端直接启动的进程可能由 macOS 归属给宿主：本机 TCC 日志显示 PyCharm
为 responsible process，单独授权 sidecar 不生效，需要用户为 PyCharm 授权。
若系统要求重启宿主，先保存工作再重启；不能通过更换启动归属或私有 entitlement 绕过授权。

AX 窗口以 PID、进程启动时间、AX 身份和 CGWindowID 联合识别；无法唯一匹配的窗口不猜测。
树限制 256 节点、8 层和软时间预算；AX 单次消息有超时。窗口/显示器/Space/权限修订、
几何及可见性在观察前后核对；移动再移回仍会使旧观察失效。捕获使用 ScreenCaptureKit
单窗口过滤，排除独立覆盖层、鼠标和阴影。PNG 超过 1 MiB 时尝试 JPEG；超过像素预算时
等比例缩小，返回真实宽高。截图不在原生观察缓存中保留。

AX 和 CGEvent 使用左上原点逻辑屏幕点；AppKit 使用按主屏顶部转换的坐标。
截图坐标依据本次图片宽高映射到本次窗口边界，支持负坐标计算；不能直接乘 `displayScale`。
`WIN` 在 macOS 映射为 Command，`ALT` 映射为 Option，`CTRL` 为 Control；字母键对应 ANSI
物理键位，F21–F24 明确拒绝。Unicode 文本逐标量提交，不使用剪贴板，最多 2048 个 UTF-16 单元。

可直接操作的 AXButton 必须支持 AXPress，AXTextField 和 AXTextArea 必须有可读写的 AXValue。
提交前从目标窗口重新核对 AX 路径、对象身份、进程、所属窗口及可见性，保留权限和安全界面限制。
物理输入前及分段执行中检查焦点、遮挡、最新观察和桌面状态。独立事件 tap 只监听按键按下，
外部 Esc 触发锁停。已知非控制台、锁屏、Secure Input 和系统安全面板会拒绝输入；
屏幕共享、远程会话等完整矩阵仍需实机确认。独立守护与 sidecar 使用同一签名入口，
登记按下状态后才提交事件，EOF、父进程异常退出时释放按键和鼠标按钮。
操作级租约位于 `/tmp/com.axionixlabs.desktop-sidecar-input-<uid>.lock`，冲突不重试桌面动作。
每个原生请求最多 25 秒，stdout 写入最多 5 秒；退出或 EOF 后无法清理的系统调用由独立时钟终止，
宿主仍保留 30 秒请求时限和关闭回收。协议错误、取消及未知结果均不可重放。

AppKit 为每屏显示穿透、不抢焦点的柔光和提示，避开菜单栏与屏幕缺口。
被动面板按目标尺寸创建，布局完成后直接显示。关闭系统窗口的入场缩放，保留内部流光。
原生验收通过 Window Server 核对各屏的边光、提示与指针几何，所有面板就位后才进入下一步。
底光按尺寸绘制，Core Animation 沿四条窄边合成柔光纹理。显示器休眠、
开启减少动态效果或结束活动时撤下流光动画。
指针光晕在整轮活动内由 CADisplayLink 跟随鼠标，随速度舒展，拖拽时收紧，成功放下时显示轻涟漪，
滚动时复用同一图层显示方向短弧。
低电量模式或减少动态效果时保留静态光晕。屏幕休眠时暂停，唤醒后重新定位，Esc 或活动结束时
清理。后台进程保留前台应用的系统光标，避免叠加第二个箭头。
移动和拖拽以每秒 120 次为目标，按单调时钟从动作起点安排每轮校验。每次校验后按实际经过的
时间计算位置。若下一轮已经到期，让出执行权后立即重新校验，跳过过期位置。
首尾完整校验窗口，移动中每次通过窗口 ID 读取实时边界和可见性，
核对进程、焦点、窗口修订、权限、输入租约和 Esc，拖拽还逐次验证命中。
使用已重建的原生程序和 AppKit 夹具运行下列命令可单独检查移动节奏。夹具需要输入监控权限。

```shell
python -m pytest tests/infrastructure/sidecars/desktop/test_macos_native.py --cua-native -k pointer_motion_cadence -s -q
```

测试分别记录提交数和 Quartz 事件时间戳。三次 1.2 秒移动的速率中位数要求达到目标的 95%，
各次 P95 事件间隔的中位数不超过两个目标周期。该测量不包含显示器实际呈现时间。
没有输入能力时保留系统允许的只读观察，不显示无法响应的退出提示。
可运行入口 `--preview 5` 查看不生成输入、自动退出且允许捕获的预览。
预览具备输入监控权限时显示退出提示并支持 Esc。
预览退出测试不等于人工视觉或实际呈现帧率验收；Retina、多屏、捕获排除和 P95/P99
呈现耗时仍需分别保留实机验收记录。
