# 日志与任务恢复

设计记录日期为 2026-12-09。[验证记录](verification.md)

- 入口同步、Codex 生命周期和任务执行分别记录。一次会话可处理多个任务，编排者依据工单回执和验收证据更新任务阶段。[日志和恢复流程](../../../agent-harness/workflows/logging.md)
- 同步复核入口后，原子更新 SHA-256 清单，记录角色 TOML、技能链接目标和受管 Hook 摘要。`--check` 直接比较当前源和入口，干净检出即可校验。同步和校验均按日记录。[同步脚本](../../../agent-harness/scripts/sync-codex.mjs)
- 同步从公共源生成 Codex Hook 并保留其他已有 Hook。事件日志使用字段白名单。[配置源](../../../agent-harness/hooks/codex.json) · [事件记录脚本](../../../agent-harness/hooks/log.mjs) · [Codex Hook 入口](../../../.codex/hooks.json)
- 任务 CLI 记录根仓、Web、Server 的 Git 基线、工单、回执与改动。同一检出的新会话按任务 ID 和当前工作区证据继续。[任务 CLI](../../../agent-harness/scripts/run-log.mjs)
