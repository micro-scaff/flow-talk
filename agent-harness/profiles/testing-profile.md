# Flow Talk 测试画像

## Web

- `flow-talk-web/package.json` 提供 npm 的 lint、类型检查和构建入口。根仓 `agent-harness/e2e/` 提供浏览器冒烟测试。命令和环境前提见 [验收与审查工具](../workflows/codex-tools.md)。
- 页面验证入口见 `flow-talk-web/app/routes.ts`，包括登录页、会话工作台和指定会话页。涉及登录、消息收发或 WebSocket 的浏览器验证，需运行 Web 和实际服务端，准备对应的测试账号与数据。开发环境代理配置见 `flow-talk-web/vite.config.ts`，包括 `/api` 和 WebSocket 转发。

## 服务端

- 测试由 Go `testing` 执行，`flow-talk-server/Makefile` 提供测试和静态检查入口。命令和选择依据见 [服务端规则](../rules/server.md)。
- `flow-talk-server/models/mysql_integration_test.go` 覆盖 MySQL 上的会话生命周期。`flow-talk-server/routers/router_test.go` 覆盖发布模式路由以及 HTTP 和 WebSocket 集成行为。`flow-talk-server/controllers/ws_controller_test.go` 覆盖本地 WebSocket 推送的接收人选择。
- MySQL 集成用例要求 `FLOW_TALK_TEST_DSN` 指向已迁移、库名以 `flow_talk_test` 开头的测试库。缺少 DSN 时这些用例跳过。配置 `FLOW_TALK_TEST_REDIS_ADDR` 后，HTTP 和 WebSocket 集成用例覆盖 Redis 跨实例广播。
- 密码就是以明文存在
