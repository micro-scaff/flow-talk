# Flow Talk Agent Harness 结构参考

这份参考提取 Flow Talk 当前 Agent Harness 的目录布局、职责组织和发布方式。生成器据此安排目标项目的 Agent 文件。各项内容根据目标项目的实际入口、角色、技术栈和验证需求决定。 [Flow Talk Agent Harness](https://github.com/micro-scaff/flow-talk/blob/main/agent-harness/README.md)

## 目录树

每次生成或更新，都把核心文件放在目标项目根下的固定路径。`<role>` 是按目标项目确定的角色名，每份 Markdown 角色源应有同名 TOML 入口。带「按需」的路径用于项目已采用的能力。带「运行生成」的路径由对应操作创建。

```text
目标项目根/
├── AGENTS.md
├── agent-harness/
│   ├── README.md
│   ├── agents/
│   │   └── <role>.md
│   ├── rules/
│   │   ├── project.md
│   │   └── <scope>.md          按需
│   ├── workflows/
│   │   ├── development.md
│   │   └── logging.md
│   ├── scripts/
│   │   ├── sync-codex.py
│   │   └── run-log.py
│   ├── profiles/              按需
│   ├── prompts/               按需
│   ├── skills/                按需
│   └── hooks/                 按需
├── .codex/
│   ├── agents/
│   │   └── <role>.toml
│   ├── config.toml            按需
│   └── hooks.json             按需
├── .agents/
│   └── skills/                按需
└── log/
    ├── reference/
    │   └── README.md
    ├── runs/                  运行生成
    ├── compile/               运行生成
    └── codex/                 运行生成
```

## 按源文件维护

| 项目位置 | 内容 |
| --- | --- |
| `AGENTS.md` | 项目规则索引、按路径查阅的说明、根会话与编排职责、任务恢复入口及具体审查规则。 |
| `agent-harness/README.md` | 源文件、同步与校验、验证入口及任务恢复的使用说明。 |
| `agent-harness/agents/` | 按角色维护 Markdown 源文件。角色名称、触发条件、输入、可写边界、交接和验收依据来自目标项目。 |
| `agent-harness/rules/` | 项目通用规则和按实际模块或路径拆分的规则。 |
| `agent-harness/workflows/` | 任务分流、澄清、派工、验证、审查、交付与恢复的流程。 |
| `agent-harness/prompts/` | 对项目常见任务有帮助的工单提示，写清目标、范围和验收。 |
| `agent-harness/profiles/` | 已核实的测试和验收入口、执行目录、环境条件及覆盖范围。 |
| `agent-harness/skills/` | 项目专用技能及其所需引用，按实际工作选用。 |
| `agent-harness/hooks/` | 适用的生命周期 Hook 源配置与脚本，按照目标项目边界决定触发条件。 |
| `agent-harness/scripts/` | 配置同步、配置校验和任务记录维护入口，使用目标环境可用的工具。 |

固定路径已有内容时，增量合并并保留项目已有指引。项目已有不同布局时，保留原文件和入口，将本次生成内容落在固定路径，并按需引用可复用的现有内容。普通单仓和多仓共用此核心树，具体规则和验证入口按目标项目生成。

## 同步发布到 Codex

项目 `AGENTS.md` 指向实际维护的规则与工作流。把适用的角色源同步为 `.codex/agents/` 下的角色配置，把项目技能发布到 `.agents/skills/`，把已采用的生命周期 Hook 同步到 `.codex/hooks.json`。项目 `.codex/config.toml` 按项目需要配置委派深度、MCP 等入口。

同步时保留用户已有配置，分清受管入口与手工维护的内容。提供一致性检查，并验证重复同步得到稳定结果。可随仓库共享的源文件和入口与项目一同维护。本地任务记录、运行日志和凭据按项目规则管理。需要启用 Hook 时，通过客户端现有的审阅与信任流程。

完成生成或更新后，用目标项目同步脚本的 `--check` 核对入口与源文件，并运行技能随附的 [目录结构校验](../scripts/check-layout.py)。结构校验只读，检查固定文件以及角色源和入口之间的同名对应关系。维护说明放在 `agent-harness/README.md`，角色 Markdown 放在 `agent-harness/agents/`。项目附加文件和按需路径不影响结构检查。

## 按任务安排角色与验证

根会话负责用户沟通，编排角色按影响范围分流。范围明确的改动走 Short，跨端或涉及公共契约、数据、权限的任务走 Standard。Standard 先明确影响和验收条件，再按真实边界派实施工单，完成后进行独立验证和只读审查。角色按需要参与，客户端限制嵌套委派时由根会话代发。关键歧义由根会话结构化澄清。

工单记录任务 ID、目标、必读资料、前置结果、可写范围和验收条件。每项检查记录执行目录、结果和跳过原因。需要跨模块或跨仓验收时，从目标项目入口制定场景和检查命令。

## 保存任务与恢复依据

用 `log/runs/` 保存本地任务状态、账本、工单、回执和验证记录。配置同步结果及生命周期日志可按需要独立落盘。跨聊天恢复时先按任务 ID 读取状态及未完成工单，并与当前工作区证据核对。把适合随项目复用的决定和验收经验放到 `log/reference/`，由索引提供入口。
