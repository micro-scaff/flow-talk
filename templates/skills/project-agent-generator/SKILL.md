---
name: project-agent-generator
description: 根据当前项目生成或增量同步项目级 Codex Agent 配置。用户说「生成项目 agent」「同步项目 agent」「更新项目 agent」或要求设计项目角色及工作流时使用。
---

# 生成项目 Agent

每次生成或更新都先读取技能内置的 [Flow Talk Agent Harness 结构参考](references/flow-talk.md)，沿用其中的组织结构和维护流程。随后确定目标项目根，读取该项目及相关子目录的 `AGENTS.md`，核对依赖与锁文件、代码入口、接口契约、CI 和已有检查命令。角色名称、规则、工具、路径和验收场景都根据目标项目的证据生成。用户要求先出方案时，交付拟定角色、文件范围和验证方式。目标项目现有规则授权保存技术方案时，按项目规则写入方案文档。用户明确要求只读或目标项目未授权保存时，在会话中交付方案。

更新已有项目时，先核对受管入口、手工配置和已有任务历史，保留原任务 ID 与账本。按目标项目已有记录确定兼容范围。

## 匹配模板版本并同步

`project_agent_skill_dir` 取本 `SKILL.md` 所在目录，`project_root` 取已核实的目标项目根。模板的发布版本和逐项更新由 [版本清单](releases.json) 提供，成功同步后将 `agent-harness/template-lock.json` 随项目源码提交。`log/compile/` 下的清单用于核对项目源发布到 Codex 的入口。

匹配发布条目时，按当前[业务单测目录](references/testing.md#业务单测目录)确定落位和验收方式。从早于 `1.4.0` 的版本直接升级时，同样使用当前策略覆盖历史条目中固定使用根 `__test__/` 或迁移测试文件的要求。沿用目标项目已有的有效路径和工具，缺少约定时在被测源码同目录新建独立测试文件。其他适用的历史要求按发布顺序核对。

首次生成和跨版本升级时，按[当前归档约定](references/requirements.md)核验历史条目中的需求、方案与索引路径。新项目在 `docs/` 下使用小写目录名，文件名保持原样。升级沿用已有目录、索引与定制，不另建仅大小写不同的目录。逐项核验等效内容后再登记。

1. 修改前运行 `python3 -B "$project_agent_skill_dir/scripts/sync-template.py" preview "$project_root"`，查看 `currentVersion`、`targetVersion` 和 `changes`。没有项目锁时会从首版列出待检查条目。已同步的项目按待处理版本列出更新。用户只要求方案时，结合预览给出拟议改动与验收方法。
2. 用目标项目证据核对各项的 `when`、`instruction` 和 `path`。适用的条件 `asset` 记为 `applicable`，条件不满足的条目记为 `not-applicable`。将决定放入临时 JSON 对象，带 `--decisions` 再次预览资产增删、更新和 `conflict`。条件资产已有受管基线时，预览会核对实际文件。项目条件发生变化时重新匹配此前未应用的条目。
3. 确认冲突的处理结果，按发布顺序增量合并适用的 `instruction`，保留项目约定。已有等效内容时直接核验。确认到位后将该条目的 `key` 记为 `satisfied`，例如 `{"1.0.0:project-entry":"satisfied","1.0.0:go-check-script":"applicable"}`，然后执行 `apply` 同步资产。技能中文和前端工具条目须先通过各自的专项检查，再标为 `satisfied`。缺少证据的条目继续保留待确认状态。
4. 运行每项更新要求的实际检查，包括依赖刚同步的资产执行的检查。适用的业务单测在目标项目实际入口运行，并按[业务单测基线](references/testing.md#业务单测基线)记录结果。全部必跑检查通过后用 `record` 同步和校验 Codex 入口、校验目录结构并登记新版本。失败后按预览和错误修正，再次执行。已到位且字节相同的资产可用于重试。

`template_decisions` 取上一步的临时 JSON 文件路径。在没有待登记决定时可省略 `--decisions`。

```sh
python3 -B "$project_agent_skill_dir/scripts/sync-template.py" preview "$project_root" --decisions "$template_decisions"
python3 -B "$project_agent_skill_dir/scripts/sync-template.py" apply "$project_root" --decisions "$template_decisions"
python3 -B "$project_agent_skill_dir/scripts/sync-template.py" record "$project_root" --decisions "$template_decisions"
```

## 项目与 Git 边界

- 普通单仓使用一个 Git 根。按实际模块决定角色、工单和运行检查的目录。单仓中的多个包、前后端目录共用同一份 Git 基线，验收可以分别在各模块目录执行。
- 对涉及的工作目录用 `git rev-parse --show-toplevel` 核对 Git 根，并在项目声明子模块时用 `git submodule status` 核对检出状态。仅在项目涉及多个已核实的 Git 根或登记的子模块时，才按需启用跨仓分工，并为已检出的仓库分别记录 Git 基线与差异。子模块缺失检出的 `SessionStart` 提示按已核实的子模块配置生成。
- 项目未使用 Git 时，以项目根和实际模块目录组织工作，按项目适用的命令验证。

## 角色和工作流

- 每个项目必须提供 `tester`。按[测试角色参考](references/tester.md)补齐 `agent-harness/agents/tester.md`，用目标项目的验收入口完善覆盖设计和独立验证职责，并同步出 `.codex/agents/tester.toml`。已有 `tester` 时核对职责与入口，保留项目定制。
- 每个角色写明触发条件、必读资料、真实入口、可写范围、交接对象、验证命令及回报内容。存在独立代码边界、交接或验收场景时，再拆出有明确职责的角色。
- 根会话负责与用户沟通，`main` 分流并核对交付。范围明确的常规任务走 Short。跨端或涉及数据、权限、公共契约的任务走 Standard，先定方案和验收条件，再派工实现、独立验证和只读审查。客户端限制嵌套委派时，由根会话按工单代发。
- 将[需求澄清规则](references/flow-talk.md#需求澄清)写进目标项目的开发流程，并从根 `AGENTS.md` 索引。需要用户决定的关键歧义必须由根会话使用 Codex 的 `request_user_input` 交互式提问。当前会话只提供异步版本时，调用 `request_user_input_async`。
- 从根 `AGENTS.md` 和开发流程引用项目归档索引。新项目在 `docs/spec/README.md` 的 `## 需求与方案` 下登记 `docs/spec/<事项名>.md`。首次定稿时间写入正文，同一事项按需维护「需求与验收」和「技术方案」章节。 [事项归档](references/requirements.md)
- 仅交付方案时，设计工单限写对应方案章节或已有方案文档。实施与验收工单引用具体章节，任务日志保存摘要和链接。 [技术方案归档](references/flow-talk.md#技术方案归档)
- 将[历史文档归并](references/flow-talk.md#历史文档归并)规则纳入开发流程，由根 `AGENTS.md` 引用。新增历史文档按功能归档，默认路径为 `docs/archive/yyyyMMddHHmmss-功能名称.md`，使用项目时区的首次定稿时间，修订沿用原名。需求、方案和验收结论全文保留在项目 `docs/`，`agent-harness/` 只提供通用规则与入口。同步不自动改名、迁移、删除或重写已有原件和索引。发现旧版仅留摘要时，报告缺口并在获准后恢复全文。
- 将[项目文档语言约定](references/flow-talk.md#项目文档和任务记录)合并到目标项目规则。新生成的 `docs/` 文档优先使用简体中文，保留原始 PRD 和版本命名，遵从用户指定语言及项目命名约定。
- 按[文档目录树](references/flow-talk.md#文档目录树)维护 `docs/README.md`。新建时只写标题和一个纯文本 `tree` 代码块，列出 `docs/` 的一级目录和直属文件并简注用途。将一级条目变动时同步更新目录树的要求写入项目规则。升级时保留已有定制内容。
- 在目标项目的根 README 或已有材料索引维护[项目文档和任务记录](references/flow-talk.md#项目文档和任务记录)的链接。区分定稿需求中的验收条件、验收记录中的执行证据，以及随项目共享和保留在本地的记录。
- 工单明确任务 ID、目标、前置结果、可写路径和验收条件。生成配置同步与校验、任务记录与恢复入口。项目 Hook 按需启用。
- 按结构参考中的目录树落位固定核心文件。保留项目已有规则、角色、技能、Hook 和 MCP 配置，增量合并本次生成内容。按实际需要创建可选路径，从角色 Markdown 同步同名的 Codex TOML，验证配置一致性和重复生成后的稳定性。
- 首次生成或增量同步时，按[分层测试方案](references/testing.md)盘点目标项目的业务源码、实际测试入口和已有断言。缺少有效用例时按风险补齐代表性业务单测，并在实际项目入口验证。沿用已有可用的框架、发现配置和命令，按目标项目的版本声明与锁文件补所需依赖。在每个具备测试的独立 Git 根维护 `docs/testing/README.md`。 [验收与工具参考](references/verification.md)
- 目标项目采用 VS Code 或用户明确请求时，按[VS Code 测试文件折叠](references/testing.md#vs-code-测试文件折叠)识别实际打开的工作区与同目录测试命名。在工作区层设置默认折叠，按文件夹合并资源级规则。

## 项目技能的简体中文要求

- 每次生成或增量同步时，模板新编写或改写的技能文案必须使用简体中文。覆盖 `SKILL.md` 的 `description`、标题和说明正文、自编引用文档，以及已有或本次创建的 `agents/openai.yaml` 展示文案。技能 ID、`name`、`$skill-id`、命令、代码和技术标识符沿用原格式。
- 按[技能维护与验收](references/flow-talk.md#技能维护与验收)将要求写入目标项目的 Harness 维护说明。核对本次生成或改写的文案、引用与发布入口，保留原样复用的第三方技能及未改动的手写技能。验收通过后登记对应条目。

## Go 项目

检测到目标项目有 `go.mod` 或 `go.work` 时，读取 [Go 代码风格与检查](references/go.md)。按实际模块与 workspace 的 `go`、`toolchain` 声明和项目工具链核对 Go 版本。逐项核对模块规则、现有风格和格式、测试、`vet` 及适用的构建命令。为缺失项补充目标项目的规则和可执行入口，按受影响模块实际验证。

将 Go 文件头、具名函数和方法的多行 JavaDoc 注释规范及行为测试要求写入目标项目规则。新增 `*_test.go` 沿用已有有效布局，缺少约定时放在被测源码同目录。项目采用 `__test__/` 镜像时，测试及 `vet` 入口继续显式包含镜像测试包。按[业务单测基线](references/testing.md#业务单测基线)补测试并实际执行。

缺少等效的 Go 注释检查时，将版本清单中的两个 Go 检查资产标为适用，同步到 `agent-harness/scripts/`，登记并执行 `check-go.py --check comments`，分别验收缺失和格式不符两类问题。生成或更新测试后，用 `go test -count=1` 或项目的等效非缓存命令确认对应测试实际执行。

## 结构验收

模板同步的 `record` 会在目标项目根执行项目入口同步和以下两项检查。可单独运行这些命令诊断失败。

```sh
python3 agent-harness/scripts/sync-codex.py --check
python3 "$project_agent_skill_dir/scripts/check-layout.py" .
```

按实际结果记录命令、运行目录、验证结果和跳过原因。发现缺项时修正目录或同步入口后重跑。只出方案时，列出预期目录和验收命令，按适用的技术方案归档规则交付。

## 前端技能与代码检查

- 检测到前端时读取 [前端开发配置与配套技能](references/frontend.md)。按实际工作区逐项核对 ESLint、Prettier、Stylelint 和 TypeScript 的适用性及缺项。复用现有可用入口和等效检查。适用的缺项按项目明确指定的兼容配置补齐，其余采用前端参考中的对应 MT 配置。项目采用 MT 配置时，确认目标项目内有对应的 `mt-dev-configs` 技能。
- 将多行源码注释和[测试目录规则](references/frontend.md#测试目录与入口)写入目标项目。保留已有有效测试目录及入口，缺少约定时在被测源码同目录新建独立业务单测文件，按需扩充发现范围。按[业务单测基线](references/testing.md#业务单测基线)补测试并实际执行。
- 根据目标项目的运行时声明、包管理器和锁文件，在实际目录补齐并运行适用的检查。将配置来源、运行入口和结果写入项目验收记录。适用检查未完成时保留待处理状态。修改路由、渲染、构建配置或依赖时，检查相关的构建结果。涉及页面与服务端共同工作时，用实际代理、接口和测试入口验证用户流程。
- 检测到前端项目时先确认项目级 UI/UX Pro Max 是否存在。已有就复用。缺少且用户尚未明确选择时，按[需求澄清规则](references/flow-talk.md#需求澄清)交互式询问「项目内安装」或「跳过」。用户明确同意后将技能安装到项目 `.agents/skills/`，选择跳过时沿用已有设计资料和组件规范。 [UI/UX Pro Max 上游](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill)
- 在 JavaScript 或 TypeScript 项目中，按前端参考确认确需新增本地 ESLint 后，才在授权范围内同时接入官方 ESLint MCP 包 `@eslint/mcp`。验证代表性源码的 lint 和本次接入的 MCP 调用。 [ESLint MCP 文档](https://eslint.org/docs/latest/use/mcp)
- GoSpect MCP 用于有 Go 模块且需要静态分析的项目。css-mcp 用于需要分析自维护样式质量或浏览器兼容性的项目。保留项目已有的检查入口，按技术栈、工具版本和授权范围接入。 [GoSpect MCP](https://github.com/backendArchitect/gospect-mcp) · [css-mcp](https://github.com/stolinski/css-mcp)
- 依赖和 MCP 均采用项目级安装及配置。交付中按实际结果记录依赖安装、配置注册和工具调用的状态。
