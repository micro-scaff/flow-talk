# Flow Talk Agent Harness

根目录的 `AGENTS.md` 是项目入口。根会话把方案设计、实施和协作任务交给独立的 `main`，由它分诊、派发四个执行角色并汇总结果。Codex 从 `.codex/agents/` 加载角色，从 `.agents/skills/` 加载技能。跨端任务从 Flow Talk 根目录启动会话，验证时进入对应子仓库。

| 源目录 | 内容 |
| --- | --- |
| `agents/` | 角色 Markdown。文件名是角色名，一级标题后的首个单行段落是调度描述，后续内容是角色指令。 |
| `rules/` | 项目通用规则和 Web、Server 的开发与验证约定。 |
| `workflows/` | `main` 的分诊、派工、验证与交付流程。 |
| `profiles/` | 已核实的测试能力、验证入口和环境条件。 |
| `skills/` | 完整技能目录，包含 `SKILL.md` 及其引用和展示元数据。 |

项目 `.codex/config.toml` 为使用 V1 多 Agent 的 Codex 客户端设置两层委派深度，使根会话可调用 `main`，`main` 再调用执行角色。客户端限制嵌套委派时，由根会话代发 `main` 的工单。

修改角色或增删技能后，在仓库根目录运行以下命令。同步生成角色 TOML，并为技能创建相对目录链接。让入口随源文件一起进入 Git，检出后即可由 Codex 发现。`--check` 校验入口与源文件的一致性。

```sh
node agent-harness/scripts/sync-codex.mjs
node agent-harness/scripts/sync-codex.mjs --check
```
