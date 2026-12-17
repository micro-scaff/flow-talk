# Flow Talk 项目规则索引

开始项目任务时，先读取 `agent-harness/rules/project.md`。根据任务涉及的路径补充规则，两端均涉及就读取两份。

| 路径 | 规则 |
| --- | --- |
| `flow-talk-web/` | `agent-harness/rules/web.md` |
| `flow-talk-server/` | `agent-harness/rules/server.md` |

重新生成 Codex 配置或修改已有模块前，先查看 `log/reference/README.md`，按任务范围和涉及角色读取相关历史记录。使用其中的决策、约定和验证结果作为参考，并与当前源文件和项目规则核对。

## Agent 调度

根会话负责与用户沟通。收到需要方案设计、实施或多角色协作的项目任务时，根会话调用独立的 `main` 角色，传入用户目标、当前阶段和授权范围。用户指定调度方式时，按用户要求执行。

`main` 读取 `agent-harness/workflows/development.md`，选择流程并按需派发 `solution-designer`、`ui-designer`、`coder`、`tester` 和 `code-reviewer`。执行角色根据工单完成职责并向派发方回报。客户端限制嵌套委派时，根会话按 `main` 返回的工单代为派发。

根会话发现关键需求歧义，或收到子角色上报的待确认事项时，必须用 Codex 的 `request_user_input` 交互式提问。当前会话只提供异步版本时，调用 `request_user_input_async`。 [需求澄清流程](agent-harness/workflows/development.md#需求澄清)

跨端验收、浏览器批注、GitHub 或 Figma 连接、Codex PR Review 和安全审查按 `agent-harness/workflows/codex-tools.md` 选择入口。

## 需求与方案

按事项维护[需求与方案](docs/spec/README.md#需求与方案)。先查已有文档，新事项使用 `docs/spec/<事项名>.md`。首次定稿的上海时间写在页内。同一事项在原页更新「需求与验收」和「技术方案」章节。

仅要求出方案时也要保存方案正文。实施和验收工单引用相应章节，任务日志记录文档路径。具体写法见[文档约定](docs/CONVENTIONS.md#需求与方案)。

[历史文档](docs/spec/README.md#历史全文)按功能保存为 `docs/archive/yyyyMMddHHmmss-功能名称.md`。时间取首次定稿的上海时间，同一功能的需求、方案和验收结论保留在同一页。后续修订沿用文件名。见[归档流程](agent-harness/workflows/development.md#历史文档归并)。

## 任务记录与恢复

执行开发任务时，按 `agent-harness/workflows/logging.md` 在根目录 `log/runs/` 保存阶段、工单、每批改动和验收结果。`main` 或代为编排的根会话负责写入当前任务的记录。

用户要求在新会话继续任务时，先运行 `python3 agent-harness/scripts/run-log.py resume`。用户提供任务 ID 时，将 ID 作为 `resume` 的参数。只有一个可继续的任务时，沿用其 ID，先读状态和未完成工单，再按需读计划、改动记录与验证结果。返回多个候选时，让用户选定后再继续。以当前用户指令和当前工作区事实确定后续操作范围。

修改 agent 配置时，使用 `agent-harness/` 中的源文件和维护命令，见 `agent-harness/README.md`。

## Code Review Rules

- 根仓 PR 更新子模块指针时，以锁定的两个提交核对 HTTP 和 WebSocket 兼容性，关注字段、错误状态、重连及接收人范围。
- 会话成员、私有附件或 WebSocket 鉴权改动时，检查退群或权限撤销后的 REST 访问与实时投递，以及附件响应和重连票据的边界。缺少有针对性的验收证据时说明受影响场景。
- 修改 Harness 角色、技能或 Hook 时，检查生成入口同步、已有用户 Hook 的保留，以及脚本失败时的反馈。
