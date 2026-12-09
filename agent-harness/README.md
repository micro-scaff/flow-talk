# Flow Talk Agent Harness

根目录的 `AGENTS.md` 是项目入口。根会话把方案设计、实施和协作任务交给独立的 `main`，由它分诊、按需派发执行角色并汇总结果。Codex 从 `.codex/agents/` 加载角色，从 `.agents/skills/` 加载技能。跨端任务从 Flow Talk 根目录启动会话，验证时进入对应子仓库。

| 源目录 | 内容 |
| --- | --- |
| `agents/` | 角色 Markdown。文件名是角色名，一级标题后的首个单行段落是调度描述，后续内容是角色指令。 |
| `rules/` | 项目通用规则和 Web、Server 的开发与验证约定。 |
| `workflows/` | `main` 的分诊、派工、验证与交付流程。 |
| `prompts/` | 按任务选用的[提示模板](prompts/README.md)，用于说明本次目标、范围和验收。 |
| `profiles/` | 已核实的测试能力、验证入口和环境条件。 |
| `skills/` | 完整技能目录，包含 `SKILL.md` 及其引用和展示元数据。 |
| `hooks/` | Codex 生命周期 Hook 的配置源和日志脚本。 |
| `scripts/` | 配置同步、校验和任务记录命令。 |

项目 `.codex/config.toml` 为使用 V1 多 Agent 的 Codex 客户端设置两层委派深度，使根会话可调用 `main`，`main` 再调用执行角色。客户端限制嵌套委派时，由根会话代发 `main` 的工单。

修改角色、技能入口或 Hook 配置后，在仓库根目录运行以下命令。同步生成角色 TOML、技能相对链接和 `.codex/hooks.json`。入口随源文件一起进入 Git，检出后即可由 Codex 发现。`--check` 校验入口与源文件的一致性，并写入本地校验记录。

维护命令和生命周期日志使用 Python 3.9 或更新版本的标准库。Git 用于任务基线和 Hook 的仓库定位。

```sh
python3 agent-harness/scripts/sync-codex.py
python3 agent-harness/scripts/sync-codex.py --check
python3 -B -m unittest discover -s agent-harness/tests -v
```

跨端浏览器验收、PR 审查、浏览器批注、MCP 和 Codex Security 的入口见 [验收与审查工具](workflows/codex-tools.md)。

## 日志与恢复

生成记录放在 `log/compile/`，Codex 生命周期事件放在 `log/codex/`，每项任务的工单、改动和验证结果放在 `log/runs/<run-id>/`。这些是本地运行记录，由 Git 忽略。重要任务的可复用结论存入 [任务参考](../log/reference/README.md)，随源码提交。使用 `/hooks` 审阅并信任项目 Hook 后，受信任项目的生命周期事件会自动落盘。

升级旧检出后，Python 命令可直接读取已有任务账本和 ID。Hook 命令更换了解释器，客户端提示时通过 `/hooks` 审阅更新后的命令。

在同一检出目录的新会话里，输入「继续上次的任务」或提供任务 ID。也可以用以下命令查看可继续的任务和恢复入口。详细文件与命令见 [日志和恢复流程](workflows/logging.md)。

```sh
python3 agent-harness/scripts/run-log.py list
python3 agent-harness/scripts/run-log.py show "$run_id"
python3 agent-harness/scripts/run-log.py resume "$run_id"
```
