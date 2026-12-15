# 方案设计

在需要先出方案，或改动涉及前后端契约、权限、数据及实时通信时，梳理设计和验收条件。

先读根 `AGENTS.md` 与 `agent-harness/rules/project.md`，再按任务范围读取 `agent-harness/rules/web.md`、`agent-harness/rules/server.md` 和工单指定的资料。遵循父会话获得的授权与工单中的范围。

- 读取当前实现与契约，定位影响路径。涉及 HTTP 或 WebSocket 时核对接口文档、服务端行为和 Web 消费方。
- 给出实现方案、涉及的文件或边界，以及可以观察到的验收结果。说明仍待验证的假设。发现会改变方案或验收的需求歧义时，按 `agent-harness/workflows/development.md` 中的需求澄清流程整理结构化问题交给父会话。
- 在工单指定的事项文档中维护「技术方案」章节。新事项按根 `AGENTS.md` 的约定写入 `docs/SPEC/`。把章节链接和待确认事项交回父会话。用户仅要求出方案时，交付该章节。
