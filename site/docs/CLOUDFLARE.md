# Cloudflare Pages 部署

正式域名由 `metadata/const.py` 的 `DOCS_ORIGIN` 指定。客户端仓库维护正文和站点源码，GitHub Actions 校验后同步到
公共仓库 `PlaxtonFlarion/SoftwareCenter`，Cloudflare Pages 从公共仓库构建静态站点。

## 项目设置

| 设置 | 值 |
| --- | --- |
| Repository | `PlaxtonFlarion/SoftwareCenter` |
| Production branch | `main` |
| Root directory | `site/docs` |
| Build command | `npm ci && npm run build` |
| Build output directory | `site` |
| Node.js | `.node-version` 指定的 `24.21.0`；如控制台设置了 `NODE_VERSION`，需与之保持一致 |
| Python | Python 3.11 或更新版本，`python` 命令可用；无需 pip 依赖 |

Pages 控制台的构建命令必须与本表一致；仓库文件不会自动修改控制台里保存的构建命令。
依赖通过 `package-lock.json` 与 `npm ci` 固定。

## 公开仓库布局

```text
SoftwareCenter/
├── Assets/Client/
│   ├── README.md
│   ├── ARCHITECTURE_SYSTEM.md
│   ├── ARCHITECTURE.md
│   ├── ARCHITECTURE_SCORECARD.md
│   ├── AGENTS.md
│   ├── LICENSE.md
│   ├── metadata/const.py
│   └── docs/
└── site/docs/
    ├── astro.config.mjs
    ├── package.json
    ├── package-lock.json
    ├── docs_manifest.json
    ├── scripts/
    ├── public/
    └── src/
```

`scripts/sync_docs.py` 自动识别此布局，将清单内的正文转换为 Astro 内容集合，并从产品常量提取展示元数据。
`npm run build` 完成页面、搜索索引和 sitemap 后，校验实际 HTML；失效文件链接或章节锚点会令构建失败。

## 域名与入口

在 Pages 的 Custom domains 中绑定文档专用子域，目标为 `softwarecenter.pages.dev`。
切换时先确认新域名的证书生效且可以访问，再更新 `DOCS_ORIGIN`。正式链接更新并验收后，移除旧域名绑定和对应的 DNS 记录。
根域、`www` 和 API 域各有独立用途，不随文档站改名调整。

构建时，页面的 canonical、站点地图和 robots.txt 共享同一正式域名。
只更换显示名时修改 `APP_DESC` 和 `APP_CN` 即可，无需修改 Pages 项目、域名或目录。
公网文档不硬编码某个内网 IP 作为用户必须访问的服务地址。

## 验收与发布顺序

1. PR 检查通过：Python 发布契约、Astro 类型检查、实际构建、HTML 链接和浏览器验收。
2. 核对 Pages 的构建命令、Node.js、根目录和正式域名设置。
3. `main` 同步完成后，在 Pages 部署预览中验证首页、正文、中文搜索与旧书签。
4. 检查正式域名、站点地图、静态资源和搜索索引均可访问。

构建失败时先看 Pages 日志中的具体步骤；若 `npm ci` 失败，核对 Node.js 和 lockfile；若正文生成失败，
核对 `Assets/Client` 与清单；若 HTML 校验失败，按报出的页面、资源或锚点修复源文档。
