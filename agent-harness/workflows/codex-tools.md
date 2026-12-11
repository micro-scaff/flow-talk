# 验收与审查工具

## 跨端浏览器验收

使用 `$flow-talk-cross-end-verify` 技能，确认要验证的两个子仓提交。按[服务端测试文档](../../flow-talk-server/docs/testing/README.md)准备隔离 MySQL，按场景准备 Redis。用[前端测试文档](../../flow-talk-web/docs/testing/README.md)的浏览器联调步骤观察两账号登录、消息投递、断线重连和漏收补齐。

按[测试画像](../profiles/testing-profile.md)记录 Go 集成测试的实际覆盖和浏览器观察结果。用户可见操作由 Web 文档记录，API、WebSocket、持久化和跨实例投递的断言由 Server 文档记录。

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
