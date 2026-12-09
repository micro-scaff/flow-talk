# 日志与任务恢复

设计记录日期为 2026-12-09。[验证记录](verification.md)

- 入口同步、Codex 生命周期和任务执行分别记录。一次会话可处理多个任务，编排者依据工单回执和验收证据更新任务阶段。[日志和恢复流程](../../../agent-harness/workflows/logging.md)
- 同步器按当前 Python 生成标记识别角色入口。同步复核入口后，原子更新 SHA-256 清单，记录角色 TOML、技能链接目标和受管 Hook 摘要。`--check` 直接比较当前源和入口，干净检出即可校验。同步和校验均按 UTC 日期记录结果。[同步脚本](../../../agent-harness/scripts/sync-codex.py)
- 同步器从项目源生成 Python Hook，并保留用户维护的 Hook。生命周期日志使用字段白名单。缺少 Python 或无法确认仓库位置时，命令返回空 JSON 对象。[配置源](../../../agent-harness/hooks/codex.json) · [事件记录脚本](../../../agent-harness/hooks/log.py) · [Codex Hook 入口](../../../.codex/hooks.json)
- 任务 CLI 记录根仓、Web、Server 的 Git 基线、工单、回执与改动。已有任务沿用原 ID 和 JSONL 账本。恢复时按账本重建缺失的任务文件。[任务 CLI](../../../agent-harness/scripts/run-log.py)
