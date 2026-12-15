# 日志和恢复流程

从 Flow Talk 根目录运行命令。使用简洁的目标、仓库内路径和结果摘要。任务记录使用经过筛选的内容，凭据、环境变量值、完整对话和原始命令输出留在各自的来源中。

| 位置 | 内容 |
| --- | --- |
| `log/compile/generated-manifest.json` | 最近一次成功同步的入口、源文件和内容摘要。 |
| `log/compile/YYYY-MM-DD.jsonl` | 每次同步或校验的结果。 |
| `log/codex/YYYY-MM-DD.jsonl` | Codex Hook 收到的会话、回合、子 Agent 事件元数据。事件用于排查，任务阶段由编排者更新。 |
| `log/runs/<run-id>/baseline.json` | 开始时根仓、Web、Server 各自的提交和工作区状态。 |
| `log/runs/<run-id>/status.json` 与 `ledger.jsonl` | 当前阶段和按时间追加的任务事件。 |
| `log/runs/<run-id>/work-orders/` 与 `receipts/` | 各角色工单和实际结果。 |
| `log/runs/<run-id>/docs/` | 方案链接、阶段摘要、改动记录、测试、审查与交付文档。 |
| `log/reference/` | 随源码提交的任务参考，供新会话按模块查阅。 |

同步与生命周期日志按 UTC 日期写入。任务账本保留每次实际执行的记录，整理当前命令和可复用的验收结论时更新 `log/reference/`。

## 开立与派工

每个经授权执行的 Short 或 Standard 任务都在改动前开立记录。`main` 是默认写入者。根会话代为编排时接手同一个任务目录。角色在工单允许的路径工作，将结构化结果交回编排者。

```sh
python3 agent-harness/scripts/run-log.py open <<'JSON'
{"route":"Short","title":"同步 Codex 角色配置"}
JSON
```

保留返回的 `status.id`。以下各记录均以 JSON 对象从标准输入传入 `python3 agent-harness/scripts/run-log.py record "$run_id"`。`run_id` 取 `open` 或 `resume` 返回的 `status.id`。

| `type` | 字段与写入时机 |
| --- | --- |
| `stage` | `stage`、`status` 和可选的 `summary`。进入阶段记 `active`，完成后按事实写 `passed`、`failed`、`skipped` 或 `blocked`。失败和阻塞会暂停任务，继续时运行 `resume`。 |
| `dispatch` | `id`、`role`、`goal`、`inputs`、`writes`、`acceptance`。后三项是字符串列表，发给角色前保存。 |
| `receipt` | `id` 是工单 ID，另传 `status`、`summary` 和可选的 `details` 对象。按实有结果填写 `completed`、`failed`、`skipped`、`blocked` 或 `canceled`。 |
| `document` | `name` 和 Markdown `content`。阶段成果明确后写对应文档。 |
| `change` | `summary`、`paths` 和可选的 `workOrderId`。每批实现、返工或补测试完成后追加到 `docs/changes.md`。 |
| `finish` | `status` 和 `summary`。交付时按事实填写 `completed`、`failed`、`canceled` 或 `blocked`。 |

```sh
python3 agent-harness/scripts/run-log.py record "$run_id" <<'JSON'
{"type":"change","paths":["agent-harness/README.md"],"summary":"补充角色同步命令。已核对命令路径。"}
JSON
```

## 阶段文档和改动

- Short 至少保存 `plan.md`、`verification.md` 和 `summary.md`。直接在计划里列明目标、改动范围和验收。任务有技术方案时，在 `plan.md` 中链接方案文件。验证未执行时在验证文档里写明原因。
- Standard 随阶段保存 `plan.md`、`design.md`、`spec.md`、`tasks.md`、`test-cases.md`、`verification.md`、`review.md` 和 `summary.md`。`design.md` 记录设计阶段摘要，并用相对链接指向项目 `docs/` 中对应事项的「技术方案」章节。测试或审查记录注明实际看到的证据。命令检查记录执行目录、命令、结果和必要的失败摘要。
- 参照 `baseline.json` 以及当前工单的实际差异核对每批改动。`change` 的 `paths` 使用从 Flow Talk 根目录起算的路径，`summary` 写明原因、行为或契约变化、已跑的验证或待验证项。并行的角色分别回报各自的批次。
- `summary.md` 包含交付结果、实际检查和后续事项，用相对链接指向 `changes.md` 以及已生成的验证和审查文档。核对阶段证据与未完成工单后再写任务终态。

涉及公共契约、架构决策、配置迁移或重复问题的任务，在交付后从变更和验证记录中提炼可复用结论，写入 `log/reference/` 并更新索引。使用仓库相对路径，保留证据和适用条件。整理方式见 [任务参考索引](../../log/reference/README.md)。

## 在新会话继续

```sh
python3 agent-harness/scripts/run-log.py list
python3 agent-harness/scripts/run-log.py show "$run_id"
python3 agent-harness/scripts/run-log.py resume "$run_id"
```

`list` 列出进行中和阻塞的任务，`show` 只读地查看指定任务。用户只说「继续上次」时运行不带 ID 的 `resume`，唯一候选会被恢复，多个候选会返回任务清单供选择。知道 ID 时直接按 ID 恢复，CLI 会按账本补回缺失的状态、工单和文档文件。先读返回的状态和未完成工单，再读与当前阶段有关的计划、`changes.md` 和验证结果。重新核对 Git 状态及实际证据，以匹配已有工作与当前工作区。不同检出目录需要对应的任务日志目录才能恢复。
