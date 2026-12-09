# Agent 派工与角色职责

工单应说明任务关联、目标、必读资料、可写范围和验收。需用户决定的问题按澄清流程交回根会话。 [开发流程](../../../agent-harness/workflows/development.md) [需求澄清](clarification.md)

| 角色 | 职责和交付 |
| --- | --- |
| 根会话 | 与用户沟通，将目标、当前阶段和授权范围交给 `main`。客户端限制委派时按工单接手派发，将阶段结果交回 `main`。 [项目规则索引](../../../AGENTS.md) |
| `main` | 选择 Short 或 Standard，派发工单、汇总决定和阶段结果，核对交付证据。 [主编排](../../../agent-harness/agents/main.md) |
| `solution-designer` | 核对当前实现与契约，交付影响路径、实现方案和可观察的验收条件。 [方案设计](../../../agent-harness/agents/solution-designer.md) |
| `ui-designer` | 无设计参考时用 `$ui-ux-pro-max` 形成 Web 页面布局、交互及验收要求，交由 `main` 派给实现角色。 [界面设计](../../../agent-harness/agents/ui-designer.md) |
| `coder` | 按 Web、Server 或 Harness 工单实现和校验，逐批回报改动、验证结果及需调整的范围。跨端实现各自交付，前置依赖明确后再安排并行。 [实现](../../../agent-harness/agents/coder.md) |
| `tester` | 在 `case-design` 设计验收场景，在 `verify` 沿用验收条件执行检查，区分通过、失败、跳过和阻塞。 [测试验证](../../../agent-harness/agents/tester.md) |
| `code-reviewer` | 只读核对 diff、验收条件和现有契约，回报发现的位置、触发条件及影响。 [代码审查](../../../agent-harness/agents/code-reviewer.md) |

已有任务模板覆盖新页面、跨端接口与缺陷修复。三种派工演练用于核对分流和交接。实施后的实际任务记录用于复盘可写范围、交接返工及验收覆盖。 [任务提示模板](../../../agent-harness/prompts/README.md)
