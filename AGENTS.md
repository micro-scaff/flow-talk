# Flow Talk 项目规则索引

开始项目任务时，先读取 `agent-harness/rules/project.md`。根据任务涉及的路径补充规则，两端均涉及就读取两份。

| 路径 | 规则 |
| --- | --- |
| `flow-talk-web/` | `agent-harness/rules/web.md` |
| `flow-talk-server/` | `agent-harness/rules/server.md` |

## Agent 调度

根会话负责与用户沟通。收到需要方案设计、实施或多角色协作的项目任务时，根会话调用独立的 `main` 角色，传入用户目标、当前阶段和授权范围。用户指定调度方式时，按用户要求执行。

`main` 读取 `agent-harness/workflows/development.md`，选择流程并按需派发 `solution-designer`、`coder`、`tester` 和 `code-reviewer`。执行角色根据工单完成职责并向派发方回报。客户端限制嵌套委派时，根会话按 `main` 返回的工单代为派发。

修改 agent 配置时，使用 `agent-harness/` 中的源文件和维护命令，见 `agent-harness/README.md`。
