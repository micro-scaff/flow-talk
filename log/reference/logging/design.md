# 日志与任务恢复

设计记录日期为 2026-12-09。[验证记录](verification.md)

- 入口同步、Codex 生命周期和任务执行分别记录。一次会话可处理多个任务，编排者依据工单回执和验收证据更新任务阶段。[日志和恢复流程](../../../agent-harness/workflows/logging.md)
- 同步复核入口后，原子更新 SHA-256 清单，记录角色 TOML、技能链接目标和受管 Hook 摘要。`--check` 直接比较当前源和入口，干净检出即可校验。同步和校验均按日记录。Python 版同步器识别旧 Node 生成头和 Hook 命令，可原位接管旧入口。[同步脚本](../../../agent-harness/scripts/sync-codex.py)
- 同步从公共源生成 Codex Hook 并保留其他已有 Hook。事件日志使用字段白名单。缺少可用的解释器或无法确认仓库位置时，启动命令返回空 JSON 对象。[配置源](../../../agent-harness/hooks/codex.json) · [事件记录脚本](../../../agent-harness/hooks/log.py) · [Codex Hook 入口](../../../.codex/hooks.json)
- 任务 CLI 记录根仓、Web、Server 的 Git 基线、工单、回执与改动。Python 版沿用任务 ID、输入输出字段和 JSONL 账本，恢复时按账本重建缺失的任务文件。[任务 CLI](../../../agent-harness/scripts/run-log.py)
