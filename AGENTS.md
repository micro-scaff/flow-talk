# Flow Talk 项目规则索引

开始项目任务时，先读取 `agent-harness/rules/project.md`。根据任务涉及的路径补充规则，两端均涉及就读取两份。

| 路径 | 规则 |
| --- | --- |
| `flow-talk-web/` | `agent-harness/rules/web.md` |
| `flow-talk-server/` | `agent-harness/rules/server.md` |

主会话负责拆分任务、协调角色和汇总结果。简单任务可直接处理。跨端任务、公共契约变更或需要独立审查时，读取 `agent-harness/workflows/development.md`，按需调用 `solution-designer`、`coder`、`tester` 和 `code-reviewer`。

修改 agent 配置时，使用 `agent-harness/` 中的源文件和维护命令，见 `agent-harness/README.md`。
