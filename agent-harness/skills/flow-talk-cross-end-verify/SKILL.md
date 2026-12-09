---
name: flow-talk-cross-end-verify
description: Verify Flow Talk changes that span the web and Go repositories, including HTTP contracts, login, message delivery, and WebSocket reconnect. Use for cross-end test design, browser smoke tests, and reviewing skipped integration coverage.
---

# Flow Talk 跨端验收

从 Flow Talk 根目录按 `AGENTS.md` 读取项目规则、前后端规则和测试画像。用 `git -C` 分别确认 Web 与 Server 的提交和改动，明确本次验收哪一对版本。

1. HTTP 改动对照 Go 路由和处理逻辑、OpenAPI、对接文档以及 Web API 消费方。WebSocket 另外核对票据、连接状态、事件格式、投递和重连。写出改动影响到的用户可见结果和兼容要求。
2. 按改动选择两端命令。Go HTTP/WebSocket 集成测试要求 `FLOW_TALK_TEST_DSN` 指向已迁移的 `flow_talk_test*` 测试库。只有配置且运行 Redis 分支时才报告覆盖跨实例广播。
3. 涉及登录、发消息、实时投递或重连时，按 [验收工具说明](../../workflows/codex-tools.md) 准备隔离环境并运行 `npm --prefix agent-harness/e2e test`。用两个浏览器上下文核对推送消息的页面结果，确认接收端断线后建立新连接，再验证下一条消息送达。
4. UI 细节需要人工复核时，在内置浏览器打开测试页面，用批注附上步骤、实际和预期。保留测试版本和复现条件，避免把消息正文、Cookies、令牌或 WS 握手 URL 放进证据。

按验收项记录两端提交、工作目录、实际命令、观察结果和跳过原因。环境缺失时说明具体缺口，保留已完成的检查。
