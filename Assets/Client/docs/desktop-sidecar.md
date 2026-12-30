# 原生桌面 Sidecar

Sidecar 是由客户端启动和关闭的独立桌面进程，用来枚举窗口、观察界面、截图、操作原生控件和发送鼠标键盘输入。模型通过 `cua_repl_js` 使用脚本内的 `computer` SDK。开发者可查阅下方的构建命令与私有进程协议。

| 你要做什么 | 从哪里开始 |
| --- | --- |
| 让客户端观察或操作本机桌面 | [在客户端中启用](#在客户端中启用)，无需先安装开发 SDK |
| 在 JavaScript 中组织多步操作 | [JS 用法与 skill 指引](#js-用法与-skill-指引) |
| 修改或验证 Windows 原生实现 | [构建与验证](#构建与验证) |
| 核对 macOS 支持范围和系统授权 | [macOS](#macos) |
| 接入或排查进程通信 | [私有 IPC v1](#私有-ipc-v1) |

桌面观察端口由 `agent/ports/desktop.py` 定义，进程传输由
`infrastructure/sidecars/desktop/` 实现。Windows 和 macOS 均使用 Sky 的独立 Swift 进程。
客户端验证随包文件，通过私有标准输入输出与 `desktop-sidecar` 通信。
客户端与 Aether 使用同一份 Sky 驱动，前者使用通用 v1 会话，后者的本机代理使用绑定目标的会话。
客户端不加载驱动动态库，不持有系统控件，不在客户端绘制桌面指示层。

两种平台均提供窗口枚举、界面观察、截图和输入。Windows 使用 UI Automation 和 Windows.Graphics.Capture，macOS 使用系统辅助功能与 ScreenCaptureKit。客户端只向脚本提供 `computer` SDK，不注册同名工具。
`computer` 与 `js_repl` 默认开启，仍按本次操作的权限规则审批。

**四边泛光只用于 Computer Use。** 打开网址、使用浏览器工具或通过 Playwright 操作页面，
都不会启动桌面泛光。通过 `computer` 操作浏览器的原生窗口仍属于桌面控制。

有输入权限时，本轮第一次获准使用桌面后，各显示器四边出现蓝紫色泛光，
主屏顶部的亮点两侧是向上扬起的掠翼，沿用玻璃燕子的质感，每侧主弧内还有一段较短的弧光。
整个标记直接融入泛光层，没有底板、边框或文字。
枚举、截图、模型思考及后续审批期间保留泛光。系统关闭动态效果时，四边保留静态泛光。

同一桌面上的控制会话与预览共用一把跨进程锁。已有活动时，另一个控制请求会收到 `desktop_busy`。
原活动结束或进程退出后可重新发起请求。绑定单个窗口的只读采集可以并发进行。

两端均优先使用控件动作，坐标操作发往已核验的前台窗口。燕子有自己的位置，
用户移动系统鼠标不会改变燕子的路径。Windows 通过 UIA 和受支持的标准控件消息投递。
无法定向的目标（例如跨窗拖动、部分自绘区域）会被拒绝，不自动改用系统鼠标。
`move` 的 `duration_ms` 指定移动时间，设为 0 时直接投递终点。
动作结束后燕子停在落点，后台操作只标记已核验的控件中心。此时系统光标靠近会触发翻转避让。
两个热点相距不超过 14 个逻辑点或两侧都无法避让时显示中空环，移开后恢复燕子。
静止 4 秒后仍保留 75% 不透明度，桌面活动结束后收起。
只有用户按 **Esc** 会触发桌面接管。移动鼠标、点击、滚动或按其他键都不会被当作接管指令。
焦点改变、目标被遮挡或按键被占用仍可能导致动作被拒绝或中断。
如果只提交了部分输入或执行结果不确定，必须停止发送输入，不能自动重放动作。

支持的按钮和文本框可通过系统辅助功能直接操作。即使另一个窗口挡住目标，也无需主动切到前台。
这种操作不移动鼠标，也不模拟指针点按。应用自身仍可能响应操作打开对话框或改变焦点。
普通点击、拖拽、滚轮和键盘操作继续使用真实输入，按前台和命中状态检查。

按 **Esc** 可随时退出本轮桌面控制，包括模型正在思考时。已经提交的输入无法撤销。
本轮后续桌面请求会被拒绝，`reset` 也不能解除停止状态。下一轮可重新获准使用。
代理给目标应用发送的 `ESC` 不会触发退出。桌面退出只负责停止本机桌面操作；
前台应用或终端仍可能响应同一次按键。

TUI 将相邻 `computer` 调用合并为一个两行区块：操作期间显示 `Using computer` 和当前动作，
调用间隙在同一位置提示正在核对结果；只有前方指示符播放动画，标题与正文不做扫色。
人工审批期间指示符暂停。助手正文、其他工具或回合终态到来时，区块原位收束为
`Used computer`，显示调用数量及失败、文本读回不一致或未确认的数量。该标题不表示应用中的任务目标已达成。
脚本可读取窗口、观察引用、控件树和故障恢复建议，并通过 `host.emitImage` 输出图片。
嵌套桌面事件只记录动作名和执行状态。外层脚本及其显式输出仍按 JS 调用记录，请避免打印敏感信息。
恢复历史时同样合并为静态摘要。中断不把尚未收到结果的调用标为成功。

## 构建与验证

### Windows x64

构建需要 Python 3.11 或更高版本、可读取 Sky 的 Git、Visual Studio C++ 生成工具及 Windows SDK。
安装 Swift.org 官方 Windows 工具链及同版本运行库。构建脚本按 Swift 6.2.3 的标准安装布局
匹配 `Toolchains` 和 `Runtimes`，从能找到 `swift.exe` 的开发者终端进入仓库根目录。

```powershell
. ./venv/Scripts/Activate.ps1
python build.py cua
```

默认组件版本为 `0.2.0`。脚本从 `tools/sky_source.py` 固定的 Sky 提交检出
`drivers/computer`，调用包内 `build_windows.py` 运行 Swift 测试并编译 release 版本。
启动握手使用隔离的运行环境。宿主还会校验程序与 16 个 DLL 的 x64 原生 PE 标头、
截图和输入能力、坐标单位以及空活动关闭。发行目录包含 `desktop-sidecar.exe`、Swift 与 VC
运行库、`LICENSE.md`、`SOURCE.txt` 和对应的 `SkyComputer-source.zip`。
签发前按安装规则解压检查归档内容。运行成品无需安装 Swift、Visual Studio 或 .NET。

以下两项 .NET 10 测试程序分别提供专用窗口和独立的预览像素采样。只在 GUI 验收时构建。

```powershell
dotnet build tests/fixtures/cua_windows/Fixture.csproj --configuration Release
dotnet build tests/fixtures/cua_encoding/Encoding.csproj --configuration Release
python -m pytest tests/infrastructure/sidecars/desktop -q
python -m pytest tests/infrastructure/sidecars/desktop -q -rs --cua-native
```

最后一条命令要求交互式 Windows 桌面，会操作测试窗口和真实鼠标键盘，执行时应停止手动输入。
可用 `--cua-windows-executable <绝对路径>` 指定另一份同协议测试驱动，路径错误会直接失败。
测试覆盖窗口引用、控件树、截图像素和体积、前台与后台操作、并发编辑、Esc、松键和异常退出。
未启用 `--cua-native` 时跳过 GUI 验收，协议测试使用独立进程替身。
JS 联调需按[维护指南](maintainer-guide.md)配置 Zyra 和 Sky，运行
`python -m pytest tests/integration/test_computer_integration.py -q`。
原生实测用例 `test_js_native_observation_and_reset` 经过生产注册表、JS 和 Swift 进程。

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

Windows 的原生定向测试默认读取 `artifacts/runtimes/cua/win-x64/0.2.0/runtime/`。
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

同时启用两个开关并[配置本地运行时](cli-usage.md#本地工具)。关闭 `js_repl` 或 JS 无法启动时，
桌面能力也不可用。关闭 `computer` 可单独停用桌面，不影响其他脚本。切换开关后重启客户端。可用下面的请求验证。

> 通过 cua_repl_js 使用 computer.listWindows() 枚举窗口，找到我指定的计算器窗口，读取控件树并展示截图，然后停止。

观察和输入都使用本地桌面审批，绑定当前会话、轮次和调用 ID。审批卡展示动作和参数，仅支持本次
批准、拒绝或取消；拒绝不会启动原生进程。`workspace-write` 和启用功能本身不授予桌面权限。
显式 `full-access` 预设沿用完整权限语义，不再弹出审批；受限沙箱搭配 `never` 时明确返回
`approval_required`。本地审批类别不会扩展服务端 `tool.approval` 协议。`reset` 是资源清理，不弹审批。

## JS 用法与 skill 指引

先枚举并读取结果，再选择真实窗口引用：

```javascript
var desktopWindows = await computer.listWindows();
nodeRepl.write(desktopWindows);
```

确认目标后用刚取得的 `desktopWindows[i].ref` 绑定窗口。后续调用可用 `computer.current()` 取得该目标。下例中的 `实际窗口引用` 必须替换为枚举结果：

```javascript
var target = computer.window("实际窗口引用");
var view = await target.observe({screenshot:true});
var controls = view.nodes.filter(node => node.actions.length > 0);
console.log(controls.map(({index, role, name, actions, focused}) => ({index, role, name, actions, focused})));
await host.emitImage(view.result);
```

桌面能力与 JS 均可用时，客户端向内核登记 `computer-use` 技能目录。技能按需提供列窗、观察、操作和核验步骤，仍受用户技能设置约束。只有脚本内的 `computer` SDK 能请求桌面操作。每步都经宿主审批，切换轮次后旧方法失效。
`view.subtree(root, offset, limit)` 和 `await view.find(role, name, {focused: true})` 只读本次观察。
示例只列出本次可直接操作的控件。SDK 在 `view.nodes[].actions` 中列出可用方法，将底层的 `invoke` 和 `set_value` 分别映射为 `click` 和 `fill`。
`var button = await view.getByRole("button", {name:"保存"})` 要求按钮唯一，确认 `button.actions.includes("click")` 后才能调用 `await button.click()`。两端按钮的 `role` 均为 `button`。`view.click(x,y)` 使用本次截图的像素坐标。
`delivery` 只表明投递情况。用 `await target.verify({text:"完成"})` 检查当前状态，`effect` 不证明状态变化由此前输入引起。
`await target.waitFor({text:"完成"}, 3)` 仅接受声明式条件，
最多观察 8 次，返回匹配的观察。每次输入都会消耗观察，拒绝或结果未知时也不重放。
执行下一次输入前，先通过 `target.observe()` 获取新观察。遇到用户中断时立即停止。

### SDK 与宿主的内部通信

以下字段用于调试 Sky 和宿主之间的通信。脚本使用上方 SDK 即可。内部回调的结构化元数据从 `result.data` 读取。SDK 的 `view.result` 仅供输出截图，输入返回投递和核验结果。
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
窗口变化、观察过期或 `reset` 后必须重新获取引用。每次输入返回成功后重新观察并核对应用结果。
`eventsSubmitted` 记录提交数量，直接调用一次控件计为 1。`requiresObservation` 始终为真。
成功回执中的 `effect` 表示提交后能核对的事实。

| `effect` | 核对结果 |
|---|---|
| `confirmed` | `set_value` 后同一控件的读回值与请求文本逐个 UTF-16 单元相同 |
| `mismatch` | 已提交替换，但读回值不同，例如应用自动调整了大小写 |
| `unverifiable` | 无法读回，或该动作没有可直接核对的文本结果，包括按钮调用、物理输入和激活 |

工具只在 `effect="confirmed"` 时返回 `verified=true`。读回一致不能证明保存、发送等后续业务已经完成。
部分错误附带 `nextAction`，建议重新枚举（`list_windows`）、重新观察（`observe`）或停止（`stop`）。
该建议不会自动执行。成功回执的效果无法确认或读回不同时应先重新观察，
不自动重试，也不自动改用前台点击或键盘输入。审批与会话记录仍包含调用方提交的参数。
收到 `user_interrupted`、`input_interrupted` 或 `input_stopped` 后停止本轮桌面调用，不自动 reset 或重试。
普通 `console.log` 不替代
`host.emitImage()`；专用视觉预览不代表已经操作桌面。无树或截断状态须按原结果说明。

## 会话所有权

组合根注入执行与生命周期两个端口；`agent/harness/sessions/desktop.py` 按 `sid` 惰性持有原生会话，
最多 128 个条目。一个客户端进程内的操作共享 FIFO 锁；根会话、子代理和后台会话隔离引用。
Windows 在系统交互会话内使用命名互斥锁，跨进程冲突明确返回 `desktop_busy`，不隐式排队重试。
释放守护进程拥有该锁和有界按下记录，私有管道断开时先释放按键，再放开锁。

每轮的桌面 SDK 和底层 `host.tool` 调用共用同一桌面活动及指针反馈，互斥锁与按下状态按单次输入释放。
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

在仓库根目录启动已构建的驱动，预览时长为 1–120 秒。

```powershell
./artifacts/runtimes/cua/win-x64/0.2.0/runtime/desktop-sidecar.exe --preview-glow 45
```

独立预览展示各屏泛光、主屏掠翼和每屏一个演示指针，允许捕获以便视觉验收。
预览窗口允许点击穿透，保留原有焦点，演示指针的运动不会移动系统光标。
诊断中的 `frameTiming` 反映更新间隔，不能作为显示器帧率或真实输入延迟的测量结果。

正式活动的覆盖层使用 `WDA_EXCLUDEFROMCAPTURE` 排除捕获，单个反馈窗口切换燕子和中空环，
不替换用户的系统光标方案。外部 Esc 停止活动，正在执行的输入通过释放守护清理按下状态。
窗口位置或 DPI 变化、失焦或遮挡时仍会拒绝不安全的输入。

`test_glow_preview.py` 通过独立测试程序按 PID 采样预览窗口，检查画面、移动、穿透和退出。
`test_native_input.py` 通过专用窗口检查覆盖层、指针热点、系统箭头与文本光标可见性、
跨调用持续显示、空闲或拖拽时按 Esc、输入互斥与崩溃后的释放。
多屏与混合 DPI 仍需在相应设备验收。

完整模型链路可在 Windows 交互桌面运行：

```powershell
dotnet build tests/fixtures/cua_windows/Fixture.csproj --configuration Release
python -m tests.manual.cua_visual_acceptance --directory .cache/cua-visual-acceptance
```

证据目录必须不存在；先构建原生测试夹具。该脚本通过操作系统 PTY 启动实际 `main.py`，使用
当前模型配置和独立运行状态，由模型通过 `cua_repl_js` 完成移动、点击及中文输入。采样器只读
专用窗口的计数、文字和覆盖层状态。通过条件包括 12 次成功移动、无工具失败、计数和中文输入
正确、各屏泛光与指针窗口在控制期间保持同一组句柄、轮次结束收起覆盖层且进程退出后窗口全部销毁。
采样记录不等于显示器呈现帧率，主观流畅度仍需现场观察。

## 私有 IPC v1

动作字段、参数上限、坐标单位和异常帧样本由固定版本驱动的 `drivers/computer/contract.py` 生成。更新驱动时在仓库根目录运行 `python <驱动源码目录>/contract.py python . --write`。打包时强制核对生成内容，运行三种会话的隔离探针。宿主仍须逐次核验授权和观察引用。

每个进程对应一个桌面会话，使用 UTF-8 JSONL。Windows 和 macOS 均使用
`--window-pointer --parent-pid <pid>`。旧驱动不支持此选项时须更新 CUA，禁止回退到全局点击。
仅原生测试中需要真实鼠标的用例会单独启动允许物理投递的会话。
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
| `end_activity` | `{}` | `{stopped: boolean}`，报告收束前活动是否因 Esc 接管或输入中断而锁停，未启动时返回 false |

握手结果必须声明 `activityScope="turn"`、三个观察操作和 `end_activity`，
`inputSupported=true` 必须同时声明 `activate/input`。通常 `controlActions=["invoke","set_value"]`。
Windows 未能初始化 UIA 时可声明空数组，此时拒绝控件操作，保留已声明的物理输入。禁止自动回退或重放。
无输入权限时 `controlActions` 与每个节点的 `actions` 均为空数组。控件操作使用
`{kind:"invoke",target:{element:index}}` 或 `{kind:"set_value",target:{element:index},text}`。
握手与收束不启动活动，
收束只由宿主驱动，不对模型暴露。宿主核对观察结果与握手声明的坐标单位。
客户端和原生运行库须配套发布。双方通过严格校验握手字段拒绝不匹配的版本，
避免不支持按轮收尾的宿主在空闲时遗留提示与监听。

请求限制 64 KiB、响应限制 32 MiB，均包含帧末换行；窗口上限 128；控件上限 256、深度上限 8；
截图上限 1600 万像素和 8 MiB 编码数据；请求身份缓存上限 10000。
Windows 使用 WIC 编码 PNG，超过 8 MiB 时按原比例缩小并重新编码，仍超出预算时返回
`capture_limit`。图片格式、实际宽高与观察缓存同时返回。macOS 编码策略见下文。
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
| `desktop_busy` / `input_busy` | 其他进程正在控制或预览桌面，或按键已按下。等待活动结束或按键释放后重新观察，无需 reset |
| `focus_changed` / `target_obscured` | 前台窗口、键盘焦点控件变化或物理输入目标被遮挡 |
| `input_interrupted` | 输入中断或投递结果未知，停止本轮桌面调用，不可重放 |
| `user_interrupted` | 用户按 Esc 接管，禁止本轮再次操作 |
| `input_stopped` | 本轮桌面活动已停止，不能据此推断用户按过 Esc |
| `input_monitor_unavailable` | 无法可靠监听 Esc，停止控制并回收原生进程 |
| `desktop_unavailable` / `input_rejected` | 交互桌面不可用、节点未提供请求的动作或系统拒绝输入。不自动提升权限 |
| `overlay_unavailable` / `input_guard_unavailable` | 视觉覆盖层或释放守护初始化/通信失败 |

校验失败后记录失效。移动后恢复原位置仍会因事件修订变化而拒绝旧观察。
这些检查不保证应用内部内容原子不变；控件索引只对本次观察有效，不是可永久复用的对象。

最小化或隐藏窗口明确不可观察；控件树无法读取时返回 `tree.error` 和截断事实。
Windows 驱动在 MTA 中使用 `IUIAutomation2`，关闭 `AutoSetFocus`。
只为同进程、可用且具有可见边界的按钮和非密码编辑框
检查 `InvokePattern` 和 `ValuePattern`。执行前重新检查窗口归属、控件状态与实际模式。
两端对可读可写的非密码文本框只缓存原值摘要，提交前内容变化即拒绝覆盖。摘要与读回正文不进入 IPC。
观察中有明确焦点控件时，按键前和文本分段间核对同一控件。焦点变化会停止本次输入，桌面活动继续。
截图在会话内惰性创建并复用一个 D3D 设备，关闭会话时释放；
WGC 帧池、捕获会话、帧和图像资源按请求释放，并限制等待首帧的时间。
观察引用和校验成功均不提供输入授权。

## macOS

Swift 原生实现位于 Sky 的 `drivers/computer`，最低 macOS 14.2，仅支持 ARM64。
构建需要可读取 Sky 的 Git。打包脚本按 `tools/sky_source.py` 中的固定提交检出源码，
自动运行包内 Swift 测试，再按 macOS 14.2 部署目标构建 `desktop-sidecar`。签名前将许可、源码地址、提交号以及对应的
`SkyComputer-source.zip` 放入 `DesktopSidecar.app/Contents/Resources/`。
构建基线为 Xcode 26.3 / Swift 6.2.4；运行成品使用系统框架，不需要 Swift 或 .NET SDK。
Intel、Rosetta 下的 x64 Python 和低于 14.2 的系统明确返回 `unsupported_platform`。
两个平台共用脚本内的 `computer` SDK、审批流程和 Harness 会话生命周期。

在仓库根目录构建开发包与测试夹具：

```sh
source venv/bin/activate
python build.py cua
swift build --package-path tests/fixtures/cua_macos --scratch-path .cache/cua-macos-fixture --configuration release --disable-sandbox
python -m pytest tests/infrastructure/sidecars/desktop/test_macos_native.py --cua-native -q -rs
```

构建目录不可覆盖。同版本重新构建时，在仓库根目录运行
`python -m tools.desktop_macos --version 0.2.0 --output <新目录>`。
根目录的 `build.py cua` 使用统一产物目录。测试默认使用
`artifacts/runtimes/cua/macos-arm64/0.2.0/runtime/DesktopSidecar.app/Contents/MacOS/desktop-sidecar`，
其他产物通过 `--cua-macos-executable <绝对路径>` 指定。未授权 GUI 测试会明确跳过；
协议、父进程退出、输入租约、背压与真实 bundle 安装测试无需代替系统授权。
GUI 验收只操作专用测试窗口，执行时停止手动输入。JS 联调用例需要按[维护指南](maintainer-guide.md)
设置 `ZYRA_BIN` 并确认 `zyra verify sky --client pika` 能验证本批 Sky 运行时。

bundle identity 固定为 `com.axionixlabs.desktop-sidecar`。默认 `--identity -` 生成 ad-hoc
开发包，不能当作已公证发布包；重编译改变 cdhash，不能承诺 TCC 权限随开发版升级保留。
正式发布使用同一 Developer ID 团队、bundle identity 和 helper 入口：

```sh
python build.py cua --cua-version 0.2.0 \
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
坐标输入仍要求目标窗口已聚焦，不能向被遮挡或已失效的目标发送。驱动只在同一窗口引用内复用
独立指针的上次位置。首次定位直接使用目标坐标，后续移动按投递进度绘制。按窗口投递不登记全局鼠标按下状态。
输入前及分段执行中检查焦点、遮挡、最新观察和桌面状态。独立事件 tap 只监听按键按下，
外部 Esc 触发锁停。已知非控制台、锁屏、Secure Input 和系统安全面板会拒绝输入；
屏幕共享、远程会话等完整矩阵仍需实机确认。独立守护与 sidecar 使用同一签名入口，
登记按下状态后才提交事件，EOF、父进程异常退出时释放按键和鼠标按钮。
操作级租约位于 `/tmp/com.axionixlabs.desktop-sidecar-input-<uid>.lock`，冲突不重试桌面动作。
每个原生请求最多 25 秒，stdout 写入最多 5 秒；退出或 EOF 后无法清理的系统调用由独立时钟终止，
宿主仍保留 30 秒请求时限和关闭回收。协议错误、取消及未知结果均不可重放。

AppKit 为每屏显示点击穿透、不抢焦点的泛光面板。主屏面板内的掠翼占用 160 × 40 个逻辑点。
中央亮点直径为 8 个逻辑点，圆心距安全区上沿 24 个逻辑点，避开菜单栏和屏幕缺口。
所有屏幕共用一个 96 × 96 逻辑点的透明指针面板，嘴尖位于中心。玻璃燕子原画为 50 × 40 个逻辑点，
右侧剩余空间不足 54 点时水平翻转。
原生验收通过 Window Server 核对各屏泛光和指针几何，所有面板就位后才进入下一步。
CADisplayLink 驱动燕子动画、拖动跟随与泛光更新，Core Animation 合成缓存的光斑纹理。
减少动态效果时保留静态泛光，低电量模式或减少动态效果时关闭指针缩放和渐隐动画。
屏幕休眠时暂停，唤醒后重新定位，Esc 或活动结束时清理面板。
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
没有输入能力时保留系统允许的只读观察。
可运行入口 `--preview 5` 查看不生成输入、自动退出且允许捕获的预览。
预览具备输入监控权限时可按 Esc 退出。
预览退出测试不等于人工视觉或实际呈现帧率验收；Retina、多屏、捕获排除和 P95/P99
呈现耗时仍需分别保留实机验收记录。
