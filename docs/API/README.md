# Flow Talk 接口指南

[返回项目首页](../../README.md)

接入聊天时，先用 HTTP 登录并取得会话快照，再用 WebSocket 接收增量。断线期间的消息通过历史接口补齐。

| 要完成的操作 | 查阅入口 |
| --- | --- |
| 登录、查联系人、建群、管理设备或上传附件 | [HTTP 接口](HTTP/README.md) |
| 加载历史、定位搜索结果、标记已读或查回执 | [消息查询与回执](HTTP/消息查询与回执.md) |
| 换取握手票据、建立连接、处理断线 | [WebSocket 连接](WEBSOCKET/README.md) |
| 发送消息、处理确认与重复投递、更新未读数 | [消息事件](WEBSOCKET/消息事件.md) |

## 从接口查到实现

- [OpenAPI](../../flow-talk-server/docs/openapi.json) 列出 HTTP 请求和响应模型，[前端对接文档](../../flow-talk-server/docs/前端对接文档.md)提供报文示例。核实时从[服务端路由](../../flow-talk-server/routers/router.go)找到处理函数，再对照 [Web API 封装](../../flow-talk-web/app/api/index.ts)与[聊天工作台](../../flow-talk-web/app/pages/home/hooks/use-home-workbench-hook.ts)的调用。
- 核对消息何时可见、哪些人会收到时，查[功能规格](../SPEC/README.md)和[系统架构](../ARCHITECTURE/README.md)。联调步骤见[测试指南](../TESTING/README.md)。
