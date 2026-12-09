# Flow Talk Agent Harness

根目录的 `AGENTS.md` 是项目入口。Codex 在这里发现两端规则和开发流程的路径，也会从 `.codex/agents/` 加载角色、从 `.agents/skills/` 加载技能。跨端任务从 Flow Talk 根目录启动会话，验证时进入对应子仓库。

| 源目录 | 内容 |
| --- | --- |
| `agents/` | 角色 Markdown。文件名是角色名，一级标题后的首个单行段落是调度描述，后续内容是角色指令。 |
| `rules/` | 项目通用规则和 Web、Server 的开发与验证约定。 |
| `workflows/` | 主会话的派工、验证与交付流程。 |
| `skills/` | 完整技能目录，包含 `SKILL.md` 及其引用和展示元数据。 |

修改角色或增删技能后，在仓库根目录运行以下命令。同步生成角色 TOML，并为技能创建相对目录链接。让入口随源文件一起进入 Git，检出后即可由 Codex 发现。`--check` 校验入口与源文件的一致性。

```sh
node agent-harness/scripts/sync-codex.mjs
node agent-harness/scripts/sync-codex.mjs --check
```
