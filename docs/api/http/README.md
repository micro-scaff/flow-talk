# HTTP 接口

[返回接口指南](../README.md) · [消息查询与回执](消息查询与回执.md) · [WebSocket 连接](../websocket/README.md)

## 请求和响应

Web 使用同源 `/api` 路径。受保护的业务接口需要 `Authorization: Bearer <token>`。除上传外，请求体使用 JSON。下面各表的返回值指响应中的 `data`。

[服务端 JSON 响应](../../../flow-talk-server/responses/response.go)含 `code`、`data`、`message`。成功时 HTTP 状态与 `code` 都是 `200`，[Web 请求封装](../../../flow-talk-web/app/request/index.ts)直接返回 `data`。失败时 `code` 对应 HTTP 状态，`data` 为 `null`。媒体下载和 WebSocket 握手分别按资源响应与升级结果处理。

## 身份和联系人

| 方法与路径 | 输入 | 返回 |
| --- | --- | --- |
| `POST /api/auth/register` | `username`、`password`，可选 `nickname`、`avatar_base64` | `user` 和 `token` |
| `POST /api/auth/login` | `username`、`password` | `user` 和 `token` |
| `GET /api/auth/providers` | 无需登录 | `demo`、`user_center` 两个开关 |
| `POST /api/auth/external` | `provider`、`access_token`。用户中心的提供方值为 `user-center` | 本系统的 `user` 和 `token` |
| `GET /api/me` | 登录令牌 | 当前用户资料，同时设置媒体会话 Cookie |
| `POST /api/auth/logout` | 无请求体 | `null`，清除浏览器媒体 Cookie。客户端另行清理本地登录态 |
| `POST /api/ws/ticket` | 登录令牌，无请求体 | `ticket`，用于[建立 WebSocket 连接](../websocket/README.md) |
| `GET /api/users` | 查询参数 `keyword`、`limit`、`offset` 等，通讯录可用 `all=true` | 用户数组 |
| `POST /api/users/presence` | `user_id` | 在线状态、连接数与版本 |
| `POST /api/users/presence/batch` | `type` 可选 `all`、`online`、`offline`、`specified`，指定人员时传 `user_ids` | 含用户资料与在线状态的数组 |

`GET /api/admin/users` 是[路由表](../../../flow-talk-server/routers/router.go)保留的旧版用户列表入口，与 `GET /api/users` 使用相同的登录校验和处理函数。新客户端使用后者。旧路径中的 `admin` 不代表具备系统管理权限。

## 会话和群管理

| 方法与路径 | 输入 | 返回 |
| --- | --- | --- |
| `GET /api/conversations` | 无请求体 | 会话数组，含最后消息、未读数及 `unread_revision` |
| `POST /api/conversations/direct` | `target_user_id` | 两人的已有或新建单聊 |
| `POST /api/conversations/groups` | `title`，可选 `member_ids`、`avatar_url`、`request_id` | 群聊。重试同一次建群时沿用请求标识 |
| `POST /api/conversations/detail` | `conversation_id` | 会话详情与成员角色 |
| `PATCH /api/conversations/profile` | `conversation_id`、`title`。保留群头像时传原 `avatar_url`，省略或传空字符串都会清空头像 | 更新后的会话详情 |
| `POST /api/conversations/members` | `conversation_id`、`user_ids` | 成员数组 |
| `DELETE /api/conversations/members` | JSON 正文传 `conversation_id`、`user_id` | `null` |
| `PATCH /api/conversations/members/role` | `conversation_id`、`user_id`、`role` | 更新后的成员 |
| `POST /api/conversations/leave` | `conversation_id` | `null` |

群管理权限见[账号与会话权限](../../spec/账号与会话权限.md)。发送消息用 `POST /api/conversations/messages`，请求体对应 [WebSocket 发送示例](../websocket/消息事件.md)中的 `payload`，成功返回正式消息对象。翻页、搜索、撤回和已读操作见[消息查询与回执](消息查询与回执.md)。

## 设备和资源

- `POST /api/devices` 提交本人的 `user_id` 与 `data` 对象，用 `data.device_id` 区分设备，返回设备记录。`GET /api/devices` 返回本人的设备数组。`DELETE /api/devices` 通过查询参数 `device_id` 删除记录，返回 `null`。
- `POST /api/resources/upload` 使用 `multipart/form-data`。聊天附件传 `file`、`purpose=attachment`、`conversation_id` 和 `type=image` 或 `type=video`。群头像传 `file`、`purpose=avatar`、`type=image`，省略会话 ID。返回 `type` 和 `url`。
- 按上传返回的地址请求 `GET /api/static/{resourcePath}` 或 `HEAD /api/static/{resourcePath}`。受保护资源使用 Bearer 令牌或媒体 Cookie，成员退出或消息撤回后，后续私有附件请求返回 `404`。详见[资源控制器](../../../flow-talk-server/controllers/resource_controller.go)和[存储与访问条件](../../../flow-talk-server/models/resource_model.go)。

## 根据状态处理失败

参数错误 `400` 时先核对字段。受保护接口返回 `401` 时重新登录，`403` 时核实成员身份和角色。用户名已存在或消息幂等键冲突会返回 `409`。上传遇到 `413` 时检查请求体大小，`429` 时降低频率，`507` 时检查存储配额。鉴权期间数据库暂不可用可能返回 `503`，保留会话并稍后重试。
