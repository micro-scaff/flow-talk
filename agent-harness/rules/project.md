# Flow Talk 项目规则

- `flow-talk-web/` 和 `flow-talk-server/` 分别是 Web 客户端和 Go 服务端的 Git 工作目录。查看各端状态和差异时，先确认目录存在及其 Git 根，再分别运行 `git -C <目录> status --short`、`git -C <目录> diff` 和 `git -C <目录> diff --cached`。跨端任务分别记录两端的改动与验证结果。
- 涉及 HTTP API 或 WebSocket 协议时，同时核对服务端路由和处理逻辑、前端 API 封装及相关调用。服务端运行时路由见 `flow-talk-server/routers/router.go`，接口说明见 `flow-talk-server/docs/openapi.json` 和 `flow-talk-server/docs/前端对接文档.md`。契约发生变化时同步更新相关调用、文档和验证用例。
- 涉及 Web 时读取 `agent-harness/rules/web.md`，涉及服务端时读取 `agent-harness/rules/server.md`。交付时记录实际运行的命令、结果和跳过原因。
- 使用 VS Code 时，在实际工作区的 `.vscode/settings.json` 启用 `explorer.fileNesting.enabled`，将 `explorer.fileNesting.expand` 设为 `false`，按源码后缀和测试命名把同目录的同名单测折叠到对应源码下。新增命名规则时合并 `explorer.fileNesting.patterns`，保留已有配置和同一规则的既有子模式。Flow Talk 根目录的工作区设置见 [`.vscode/settings.json`](../../.vscode/settings.json)。
