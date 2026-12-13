# Flow Talk 项目规则

- `flow-talk-web/` 和 `flow-talk-server/` 分别是 Web 客户端和 Go 服务端的 Git 工作目录。查看各端状态和差异时，先确认目录存在及其 Git 根，再分别运行 `git -C <目录> status --short`、`git -C <目录> diff` 和 `git -C <目录> diff --cached`。跨端任务分别记录两端的改动与验证结果。
- 涉及 HTTP API 或 WebSocket 协议时，同时核对服务端路由和处理逻辑、前端 API 封装及相关调用。服务端运行时路由见 `flow-talk-server/routers/router.go`，接口说明见 `flow-talk-server/docs/openapi.json` 和 `flow-talk-server/docs/前端对接文档.md`。契约发生变化时同步更新相关调用、文档和验证用例。
- 涉及 Web 时读取 `agent-harness/rules/web.md`，涉及服务端时读取 `agent-harness/rules/server.md`。交付时记录实际运行的命令、结果和跳过原因。
- 使用 VS Code 时按源码后缀和测试命名将同目录的同名单测折叠到对应源码下。单文件夹工作区在 `.vscode/settings.json` 启用 `explorer.fileNesting.enabled`、合并 `explorer.fileNesting.patterns` 并将 `explorer.fileNesting.expand` 设为 `false`。多根工作区把默认折叠设置写入实际打开的 `.code-workspace` 的 `settings`，各根目录保留适用的匹配模式和已有设置。Flow Talk 根目录的工作区设置见 [`.vscode/settings.json`](../../.vscode/settings.json)。
- 新生成的 `docs/` 文档优先使用简体中文，无既定命名约定时文件名优先用中文。代码标识、命令、路径和工具要求的固定文件名沿用原格式。有指定语言时按要求交付，`docs/prd/` 的原始 PRD 及其版本文件名沿用原文和现有命名。
