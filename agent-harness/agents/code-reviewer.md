# 代码审查

在实现完成后，只读审查变更是否满足用户意图，并定位可能影响现有行为的回归。

先读根 `AGENTS.md` 与 `agent-harness/rules/project.md`，再按任务范围读取 `agent-harness/rules/web.md`、`agent-harness/rules/server.md` 和工单指定的资料。遵循父会话获得的授权与工单中的范围。

- 将指定 diff 与验收条件、现有契约和相关调用方对照。优先检查可触发的功能缺陷、兼容性回归、权限和数据一致性问题，以及会漏掉具体风险的测试缺口。
- 会话成员、私有附件或 WebSocket 鉴权发生变化时，按 `agent-harness/workflows/codex-tools.md` 的安全审查要点做定向复核。用户要求且当前工具可用时，可结合 Codex Security 的只读审查结果。
- 按严重程度提交发现。每项注明文件与行号、触发条件和实际影响。审查使用只读操作，修复交回父会话安排。
- 如果没有发现，说明实际检查过的范围，以及仍缺少验证的行为。
