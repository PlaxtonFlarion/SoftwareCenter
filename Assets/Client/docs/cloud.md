# MCP 云工具

如果要将整轮任务交给云端 Eidos 执行，请使用 [`/env` → Cloud](interactive-mode.md#执行环境)。交互终端登录和 Cloud 连接读取 Preferences → Service 的域名，留空时使用内置服务。本页的凭据和工具开关仅用于本地内核调用云工具。

本地 Eidos 通过 Streamable HTTP 直连已配置服务源的 `/mcp`，可选用 Perf Engine 和 Cloud Sandbox。
工具组默认关闭。普通本地对话不需要配置云工具。

## 服务连接

1. 在 `/preferences` 的 **Service** 确认 HTTPS 服务源。部署环境变量
   `RUNTIME_SERVICE_DOMAIN` 优先于用户配置 `service.domain`。
2. 向服务管理员确认已获得所需项目、模板或沙箱的使用权限。通过环境变量
   `PIKA_CLOUD_TOKEN` 向启动客户端的进程提供云工具专用凭据。不要把令牌写入 TOML 或链接。
3. 在 **Tools** 勾选 **Perf Engine** 或 **Sandbox Cloud** 并保存。
   在 `/mcp` 查看 `cloud` 服务，启用工具组时请勿手动注册同名服务。

## 云工具

也可编辑用户配置 `~/.pika/config.toml`。项目配置不能开启这两个开关。

```toml
[hosted_tools.groups]
perf_engine = true
sandbox_cloud = true
```

| 开关 | 可见工具 |
| --- | --- |
| Perf Engine | `perf_cloud_start`、`perf_cloud_status`、`perf_cloud_result`、`perf_cloud_cancel` |
| Sandbox Cloud | `sandbox_cloud_start`、`sandbox_cloud_status`、`sandbox_cloud_terminate` |

创建、取消和终止操作请求审批。每次创建使用唯一的 `request_id`。网络结果不明时使用原标识
和原参数查询或重试，避免重复启动资源。
