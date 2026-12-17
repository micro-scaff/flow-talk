# 系统架构

[项目首页](../../README.md) · [消息投递](消息投递.md) · [数据与附件存储](数据与附件存储.md)

Flow Talk 由 Web 客户端和 Go 服务端组成。HTTP 负责登录、查询和写入，WebSocket 负责实时收发与状态通知。两种入口共用服务端的成员权限和消息写入逻辑。

| 层次 | 职责与入口 |
| --- | --- |
| Web 页面 | [React Router 路由](../../flow-talk-web/app/routes.ts)组织认证入口和聊天工作台。首页与会话深链接共享工作台逻辑。[工作台 Hook](../../flow-talk-web/app/pages/home/hooks/use-home-workbench-hook.ts)协调会话列表、历史分页、发送状态和实时事件。 |
| 浏览器与服务端之间 | [请求封装](../../flow-talk-web/app/request/index.ts)处理 HTTP 响应，[WebSocket Hook](../../flow-talk-web/app/hooks/use-websocket-hook.ts)管理连接与重连。开发时 [Vite](../../flow-talk-web/vite.config.ts) 将同源 `/api` 请求和 WebSocket 升级转给 Go 服务。 |
| Go 应用 | [Gin 路由](../../flow-talk-server/routers/router.go)装配中间件、控制器和实时总线。控制器处理输入与响应，模型在事务中核对成员、写消息并更新会话状态。 |
| 持久化 | GORM 访问 MySQL。数据库保存业务记录及媒体元数据，托管的聊天附件放在媒体目录。部署时各服务实例需能读取同一批文件。 |
| 实时通信 | 每个实例的 [Hub](../../flow-talk-server/models/ws_hub.go) 只管理本机连接。默认使用进程内总线。启用 Redis 后，通过发布订阅在实例间传递事件，并用带有效期的键跟踪在线状态。 |

## 从问题找到模块

- 发件人看到成功，但收件人断线后漏收，沿[消息投递](消息投递.md)核对提交、广播和历史补齐。
- 媒体地址存在但加载失败，按[数据与附件存储](数据与附件存储.md)区分用户头像、群头像与会话附件。
- 核对用户权限看[功能规格](../spec/README.md)，核对参数和返回值看[接口指南](../api/README.md)。服务端内部的模型与分层说明见[服务端总览](../../flow-talk-server/docs/OVERVIEW.md)。
