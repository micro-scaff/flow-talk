# 验收与审查工具

## 跨端浏览器验收

使用 `$flow-talk-cross-end-verify` 技能，先准备本机的隔离测试环境。

1. 创建一个空的 `flow_talk_test*` MySQL 测试库，把 `python3 agent-harness/scripts/test-mysql-schema.py` 的输出导入该库，并准备指向该库的 `FLOW_TALK_TEST_DSN`。测试会创建两个随机账号和一条单聊。
2. 在 `flow-talk-server/` 编译 Go 程序。把程序放到临时运行目录，创建只供测试的 `conf/app.ini`，在 `[http]` 下设置 `addr = 127.0.0.1:8080` 和 `mode = release`。从该临时目录启动，以 `FLOW_TALK_MYSQL_DSN="$FLOW_TALK_TEST_DSN"` 指定数据库，并用独立的 `FLOW_TALK_JWT_SECRET` 设置测试签名密钥。
3. 在 `flow-talk-web/` 安装锁定依赖后，用 `node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 4173 --strictPort` 启动 Web。现有 Vite 配置会向 `127.0.0.1:8080` 转发 HTTP 和 WebSocket。端口已占用时可在临时检出中调整代理和测试端口，保持用户已有服务运行。

默认测试 URL 为 `http://127.0.0.1:4173`，可用 `FLOW_TALK_E2E_BASE_URL` 指定其他本机测试地址。本机已有 Chrome 时可以设置 `FLOW_TALK_E2E_BROWSER_CHANNEL=chrome` 并省去 Chromium 下载。

服务就绪后，从根仓运行以下命令。

```sh
npm --prefix agent-harness/e2e ci
npm --prefix agent-harness/e2e run install:chromium
npm --prefix agent-harness/e2e test
```

测试依次验证双账号 UI 登录、消息实时送达、接收端断线再连接，以及重连后的新消息。Go 集成测试仍按 [测试画像](../profiles/testing-profile.md) 记录 MySQL 与 Redis 覆盖。

## Codex PR Review

根仓 `AGENTS.md` 的 `Code Review Rules` 用于跨仓指针变更与 Harness PR。连接根仓后可以从 [Codex 审查设置](https://chatgpt.com/settings/code-review) 启用审查，或在已授权的 PR 里使用 `@codex review`。审查时保留可复现问题、验证证据和受影响的版本。 [GitHub 审查说明](https://learn.chatgpt.com/docs/third-party/github#customize-what-codex-reviews)

## 项目 Hook

使用 `/hooks` 审阅并信任项目 Hook。`SessionStart` 在启动或恢复时提示尚未检出的子仓。`Stop` 在 Codex 角色、技能、Hook 配置或生成入口有改动时运行同步校验，失败时显示提示。两项检查与原有生命周期日志并行。 [Hook 信任](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks)

## 浏览器批注与 MCP

在 Codex 内置浏览器打开测试页面，选择「批注」，点选消息区域或会话侧栏，附上复现操作、实际结果和预期结果，再把批注发到当前聊天。使用隔离测试账号，并核对批注包含的页面内容。 [浏览器批注](https://learn.chatgpt.com/docs/browser#comment-on-the-page)

- **GitHub**。优先用已连接的 GitHub 工具查根仓和 Web、Server 仓库中的关联 PR、提交或检查状态。交付包含两端链接，以及根仓子模块指向的对应提交。
- **Figma**。收到明确的文件或节点链接后，使用已连接的 Figma 工具核对设计规格。保留设计链接和待核实的状态。CLI 或 IDE 需要独立连接时按客户端 MCP 设置登录，凭据留在个人环境。 [MCP 设置](https://learn.chatgpt.com/docs/extend/mcp)

## Codex Security

改动涉及会话权限、私有附件或 WebSocket 握手时，由 `code-reviewer` 对照授权路径和现有测试做防御性审查。

- 检查退群、移除成员或权限收回后，REST 查询、消息发送和 WS 投递的可见范围。
- 检查附件读取是否逐次验证会话成员资格，撤回后的资源是否仍可读，私有响应是否避免缓存。
- 检查 WebSocket 是否先鉴权再升级，来源校验是否保留，重连是否使用新票据，以及票据与 REST 权限是否隔离。

如需使用插件，从 Codex 插件目录安装 Codex Security 并新开聊天，选择本地 Server 仓做只读审查，核对报告里的实际证据、修复范围和回归检查。 [Codex Security](https://learn.chatgpt.com/docs/security/plugin)
