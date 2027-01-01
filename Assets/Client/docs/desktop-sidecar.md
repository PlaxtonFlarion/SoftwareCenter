# 原生桌面 Sidecar

## 在客户端中启用

宿主负责安装和交互，Eidos 通过 stdio 连接 Sky 的 MCP 服务。桌面能力由 Sky 的
[原生驱动](https://github.com/PlaxtonFlarion/Sky/tree/main/drivers/computer) 提供。

```toml
[features]
js_repl = true
computer = true
```

两项默认开启。关闭 `computer` 可单独保留 JavaScript。关闭 `js_repl` 会移除整个 Sky 连接。
客户端通过 Zyra 准备并验证两个组件。缺少有效运行库时检查[维护指南](maintainer-guide.md#执行边界)。
如果只有桌面驱动安装或校验失败，本轮仍可使用已验证的 JavaScript 运行库和它提供的隔离浏览器。客户端会提示本机应用操作不可用，并在下一轮重新检查驱动。
只有第一次获准操作桌面时，Sky 才启动原生驱动。系统权限和本轮操作授权各自生效。

## 确认与取消

内置运行库把实际动作交给客户端核验。客户端决定是否显示授权菜单，驱动仍会检查目标、系统权限和观察结果。按数字键或选中后按 Enter 即提交，按 Esc 取消。外接 MCP 服务仍按各自配置审批。

- 默认的 `Allow` 只运行当前脚本。选 `Allow scripts for this turn` 可在当前任务中继续运行其他脚本，脚本可能联网。
- 受限桌面脚本由客户端逐步核验，普通观察和明确的低风险控件操作无需菜单确认。受限脚本不能直接联网或导入模块。使用已启用的浏览器时，宿主独立核验站点权限，跨设备共享变量需单独确认。
- 启动隔离浏览器后，可以只允许读取站点一次，也可以选择 `Allow reading this site for this turn`。协议、主机或端口变化都要重新确认。
- 点击、填写、选择等网页输入逐次确认。请核对操作类型、来源和目标，脚本提供的定位描述可能不准确。上传、下载和运行页面脚本每次都要另行确认。
- 按坐标点击、拖动、直接键入和可能提交、付款、删除或外发的操作需要单独确认。控件名称只能辅助判断风险，请在授权前核对脚本和目标。
- Read Only 不允许桌面或网页输入、启动应用、浏览器上传下载或运行页面脚本。Full Access 可自动通过普通操作，需要独立确认的动作在禁止询问时会被拒绝。未启用完整访问且禁止询问时，不自动放行脚本。
- 每次授权最多等待 90 秒。选择 `Deny`、按 Esc 或超时会停止本轮执行，不重放已经投递的操作。

本轮指一次用户请求及其后续工具调用。新请求、断开或 `js_reset` 后清空桌面引用和变量。

## JS 用法

向模型描述目标、允许操作的应用和预期结果。内核发现 Sky 工具后，模型根据
`cua_repl.js` 的说明操作本轮可用的桌面或浏览器。

先用 `await browser.tabs()` 查看本轮授权的 `{tab}`，列举不会启动浏览器。需要新页面时，
`await browser.newTab()` 可打开空白页，`await browser.open(url)` 可打开指定网页。
Sky 按需启动本机可用的 Chromium 系浏览器，使用临时配置，不接管个人登录态。
使用 `await tab.url()` 和 `await tab.title()` 核验返回的标签页。重置、断开或本轮结束时释放隔离窗口。

运行库必须声明 `sky_mcp.browser = "tabs-v2"` 和 `sky_mcp.turn = "device-v1"`。浏览器与主屏脚本均禁用直接网络访问和导入，
网站访问另行授权。每轮浏览器与桌面合计最多 8 步，含隐式观察和重试。列举标签不计步，重置不返还额度。`browser.open(url)` 包含新建标签和导航，共两步。
用 `nodeRepl.write(value)` 输出。未打印时可返回本次动作记录和最新观察，投递成功仍须核实效果。

有 `computer` 时可按准确的本机应用名执行 `const app = await computer.findApp(name)`。
仅唯一匹配时调用 `await app.launch()`。已经运行的应用会尝试切到前台，结果中的
`effect` 为 `confirmed` 才表示已核实激活。应用查找和启动不需要读取其他窗口。
主屏幕默认按需连接。已知目标可以在同一段 JS 中观察和操作。脚本最多 8192 字节，默认预算 30 秒，最多 90 秒。等待桌面操作审批时暂停脚本计时。批量操作的 `steps` 只记录已执行的步骤，`stopped` 表示中途停止。

```js
const view = await computer.observe();
const button = await view.getByRole("button", {name:"详情"});
nodeRepl.write(await button.click());
```

选择 `/permissions` 中的 `Approve for me` 后，Sky 把脚本和普通桌面输入逐项交给 Eidos 同步审核。主屏只读观察沿用当前授权。敏感操作和跨浏览器、桌面的变量共享仍需本人确认。审核结果只对原轮次、脚本、目标和动作生效，拒绝、超时或撤权后停止。需要支持严格审核的 Sky 运行库。

需要看图时使用 `await computer.observe({screenshot:true})`。按本次截图的像素坐标操作，输入后重新观察。
拒绝授权、Esc、窗口变化、连接中断或结果不明时停止操作。不能自动重放输入。
同轮内可复用变量，换轮或重置后重新观察。桌面引用和驱动进程不进入 Python 宿主。

## 私有 IPC v1

Sky 独立管理驱动的启动、协议握手、输入校验和回收。接口定义在 Sky 的
[驱动契约](https://github.com/PlaxtonFlarion/Sky/blob/main/drivers/computer/contract.py)。
在固定版本的 Sky 工作树执行 `python drivers/computer/contract.py mcp <宿主根目录> --write` 更新审批请求绑定。构建时检查生成文件一致性。宿主负责审批策略，动作参数、截图像素和操作结果由 Sky 统一处理。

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


```powershell
python -m pytest tests/infrastructure/sidecars/desktop tests/distribution/test_desktop_driver.py -q
```

实机验收时只操作专用测试窗口，核对桌面提示层、取消、输入释放及截图回传。驱动单测和组件安装测试不能代替 GUI 验收。

## macOS

Swift 原生实现位于 Sky 的 `drivers/computer`，最低 macOS 14.2，仅支持 ARM64。
构建需要可读取 Sky 的 Git。打包脚本按 `tools/sky_source.py` 中的固定提交检出源码，
自动运行包内 Swift 测试，再按 macOS 14.2 部署目标构建 `desktop-sidecar`。签名前将许可、源码地址、提交号以及对应的
`SkyComputer-source.zip` 放入 `DesktopSidecar.app/Contents/Resources/`。
构建基线为 Xcode 26.3 / Swift 6.2.4；运行成品使用系统框架，不需要 Swift 或 .NET SDK。

```sh
python build.py cua
```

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

首次授权时，Sky 在操作获批后只申请所需的权限。列窗要求辅助功能，截图还需录屏权限。
需要键鼠控制时，按系统提示检查辅助功能、事件投递和输入监控权限，授权后重新观察主屏。
普通握手只做预检，开发包的手动授权入口为 `--request-permissions`。

若出现 `Open System Settings`，确认后进入 macOS 对应设置，是否授予系统权限由你决定。以系统显示的应用为准，
从 IDE 启动时可能是 IDE 本身。授权后选择 `Recheck permissions`，驱动会复查权限并在能力变化时重新握手。
打开设置和复查分别确认，不复用脚本或窗口授权。
若系统要求退出并重新打开应用，按系统提示操作后发起新任务。拒绝、超时、撤权及已投递的输入均不自动重试。
