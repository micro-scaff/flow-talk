# WebSocket 连接

[返回接口指南](../README.md) · [消息事件](消息事件.md) · [HTTP 接口](../http/README.md)

## 建连与重连

1. 登录后携带 Bearer 令牌调用 `POST /api/ws/ticket`，无需请求体。从 JSON 响应取 `data.ticket`。握手票据最长有效 60 秒，且不会超过登录会话的到期时间。
2. 发起 `GET /api/ws` 升级请求。Web 按页面协议选择 `ws` 或 `wss`，使用同源地址 `/api/ws?ticket=<ticket>&device_id=<device_id>`。每次重连都重新换票，URL 中只放握手所需的短期凭据和设备标识。
3. 握手成功后，Web 每 25 秒发送一次 `ping`。服务端用 `pong` 回传 `request_id` 和 `payload.server_time`。服务端读超时为 75 秒，连接最长持续到登录会话到期。握手票据到期后，已建立的连接可以继续使用。
4. 连接关闭或换票失败时，仍处于工作状态的 Web 客户端在 2 秒后重试。重连后重新核对会话与[历史消息](../http/消息查询与回执.md)。新推送可能比历史页更早到达，合并时按消息 ID 去重，保留未补齐的历史分页入口。

## 失败时看哪个信号

| 阶段 | 现象 | 处理 |
| --- | --- | --- |
| 换票 | HTTP `401` | 核实登录状态，失效时重新登录 |
| 握手 | HTTP `401` | 票据无效、已过期或用户不可用，检查换票结果和账号状态 |
| 握手 | HTTP `429` | 降低建连频率，避免多个重连计时器同时工作 |
| 已连接 | 收到 `error` 事件 | 从 `payload.message` 读取原因，用 `request_id` 匹配失败请求 |

[票据与登录期限](../../../flow-talk-server/middlewares/auth.go) · [服务端握手和心跳](../../../flow-talk-server/controllers/ws_controller.go) · [Web 连接管理](../../../flow-talk-web/app/hooks/use-websocket-hook.ts)
