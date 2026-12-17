# 项目 Agent 模板版本和同步

`1.0.0` 建立完整能力基线。生成技能在目标项目读取 `agent-harness/template-lock.json`，按项目情况核对规则与工作流，并用历史发布摘要匹配可复制资产。未采用的条件条目在项目情况变化后仍可同步。命令与维护步骤见[模板发布流程](../../../templates/README.md)和[生成技能](../../../templates/skills/project-agent-generator/SKILL.md#匹配模板版本并同步)。

项目锁随目标项目提交。入口同步、入口校验和目录检查通过后才登记新版本。已有锁的项目重试时可识别之前已写入且匹配发布摘要的资产。删除资产以项目锁中的归属和当前文件摘要为依据。项目 `log/compile/generated-manifest.json` 继续记录 Codex 生成入口。

## 2026-12-11 验收

- `check-release` 核实随技能分发的 `1.0.0` 清单和两个 Go 资产。发布校验也纳入 Harness 单元测试。
- 在 macOS 使用 Python 3.9.6 从仓库根执行 `python3 -B -m unittest discover -s agent-harness/tests -v`，16 项通过。专项覆盖旧项目、跨版本、上游删除与本地定制、失败重试、条件变化、已登记版本的重复同步以及发布内容漂移。
- 在隔离项目使用正式 `1.0.0` 预览和同步两个 Go 资产，实际运行 `check-go.py --check comments`。验证了已有规则与手工 Hook、生成入口以及重复同步的锁稳定性。

## 1.1.0 必备测试角色

`tester-role` 适用于所有项目。以 `agent-harness/agents/tester.md` 为源，通过现有同步器生成 `.codex/agents/tester.toml`。项目已有 `tester` 时按验收职责核对并保留定制。 [通用角色参考](../../../templates/skills/project-agent-generator/references/tester.md)

在隔离项目从实际 `1.0.0` 包升级到 `1.1.0`，验证缺少 `tester` 时保留旧版本，补齐角色后生成入口并登记新版。全量 Harness 测试 17 项通过，涵盖已有项目定制和重新登记时的文件稳定性。

## 1.3.0 需求文档归档

`requirements-documentation` 将目录说明和按需求名归档的规则同步到目标项目。当时的结构校验要求 `docs/requirements/README.md`，单项需求在整理定稿后按名称写入该目录。 [现行文档约定](../../../docs/CONVENTIONS.md#需求与方案) · [模板需求文档参考](../../../templates/skills/project-agent-generator/references/requirements.md)

从实际 `1.2.0` 技能包升级验证了缺少目录说明时保留旧锁，补齐后可登记 `1.3.0`，已有具名需求与定制说明保留。全量 Harness 测试 18 项通过。

## 1.4.0 测试目录与验证入口

单项目在仓库根维护 `__test__/` 和 `docs/testing/README.md`，独立 Git 子模块在各自根目录维护。Go 工具跳过下划线开头的通配目录，测试与静态检查显式列出镜像测试包。更新后的 Go 检查资产也将镜像目录纳入格式和注释检查。 [需求与验收](<../../../docs/archive/20261211193222-前端与 Go 自动化测试.md#需求与验收>) · [两端入口](../../../agent-harness/profiles/testing-profile.md)

在临时模块验证镜像用例可执行，只有跳过时返回失败。模拟 `1.3.0` 项目升级，预览识别新规则，已受管 Go 检查脚本更新为 `1.4.0`，项目版本仍在完成验收后登记。

## 1.5.0 分层测试与受影响行为覆盖

`tester-role` 和 `verification-workflow` 为各项目补齐覆盖清单、依赖检查和实际执行证据。前端与 Go 的测试规则按项目技术栈接入。单元用例覆盖受影响的可达业务分支，高层测试按风险选取代表性场景。 [分层测试方案](../../../templates/skills/project-agent-generator/references/testing.md) · [测试者规则](../../../agent-harness/agents/tester.md)

在无测试运行器的临时项目中，从已验证的锁文件恢复 Vitest，分页用例覆盖有效输入、边界与非法输入。七项断言通过，空测试目录和故意失败均退出非零。Flow Talk 的 Web 通过 `npm run test:coverage` 生成 `app/` 覆盖报告，Go 镜像测试传入生产包列表生成覆盖报告。 [本仓测试入口](../../../agent-harness/profiles/testing-profile.md)

使用实际 1.4.0 和 1.5.0 发布包在隔离项目执行 `preview`、`apply` 和 `record`。确认条目未完成或目录缺项时保留原锁，完成升级后保留 `node --test`、角色定制和手写 Hook，重复同步时受管文件与锁无变化。发布校验与 Harness 全量 18 项通过。

## 1.6.0 需求归档时间前缀

`requirements-documentation` 将命名格式更新为 `yyyyMMddHHmmss-<需求名>.md`。新需求以项目时区的首次定稿时间命名，后续更新沿用原文件。Flow Talk 采用 `Asia/Shanghai`，已入库需求按首次入库时间补前缀，并同步更新仓库内的引用。 [项目需求整理](../../../docs/archive/20261211180404-需求整理.md#需求与验收) · [模板需求文档参考](../../../templates/skills/project-agent-generator/references/requirements.md)

使用锁定在 `1.5.0` 的临时项目执行 `preview`，确认预览列出 `1.6.0` 的命名规则更新，读取后项目锁、目录说明和已有需求均保持原内容。模板发布校验通过，Harness 全量 18 项通过。

## 1.8.0 技能语言与前端检查配置

`generated-skill-language` 将简体中文要求写入目标项目的技能维护说明。`frontend-rules` 要求逐项复用已有有效配置，按项目规则或模板前端参考接入适用缺项，以实际检查证据确认同步。 [技术方案](<../../../docs/archive/20261213201041-项目 Agent 模板技能中文化与前端检查工具接入.md#技术方案>) · [前端配置](../../../templates/skills/project-agent-generator/references/frontend.md)

使用实际版本清单验证从 `1.7.0` 预览升级，两条适用指令未验收时项目锁保持原版本。登记后重复同步的项目锁保持稳定，原有英文技能通过原 ID 访问。无锁项目以中文样例验证技能说明、引用、展示字段与发布入口，确认非前端规则按需匹配。发布校验与 Harness 全量 19 项通过。

按 Flow Talk Web 锁文件中的版本在临时项目离线验收 ESLint `10.16.0` 和 `@mt-kit/eslint-config` `3.2.0`，有效配置启用了 `unused-imports/no-unused-imports`，正常样例通过，违规样例返回非零。安装时上游 `eslint-plugin-react-hooks@5.2.0` 对 ESLint 10 有 peer 依赖警告，默认 JavaScript 样例正常执行。TypeScript `5.9.3` 与 `@mt-kit/ts-config` `1.2.4` 的样例验证了 `strict` 继承与类型不匹配的 `TS2322`。Prettier 和 Stylelint 依据模板配置映射核对。

## 1.9.0 业务单测基线与目录约定

首次生成或增量同步时核对目标项目的实际业务用例及通过数量。缺用例时按风险补齐。前端和 Go 无现有约定时，单测默认以独立文件放在被测源码旁；已有测试位置和运行入口按项目惯例维护。运行时和测试工具从目标项目的声明、配置与锁文件核对。 [业务单测方案](<../../../docs/archive/20261211193222-前端与 Go 自动化测试.md#技术方案>)

用隔离项目验证 Vitest 能发现同目录的 6 个用例，Go 能用 `go test ./...` 发现同目录的独立测试包。已验证 Vitest 在全部跳过时可返回 0，因此登记前同时核对实际通过数量。Flow Talk 的既有镜像入口验证了 Web 全量 21 项与 Go 新增 4 组、36 个子场景。Go 的 3 项集成测试因没有配置隔离数据库而跳过。

## 1.10.0 VS Code 同名单测折叠

目标项目使用 VS Code 或明确要求配置时，按实际工作区的 `.vscode/settings.json` 增量合并文件嵌套设置，默认折叠同目录的同名单测。保留已有工作区配置及子模式。 [模板折叠规则](../../../templates/skills/project-agent-generator/references/testing.md#vs-code-测试文件折叠) · [Flow Talk 工作区设置](../../../.vscode/settings.json)

使用本机 VS Code 的文件嵌套实现验证 Flow Talk 配置。TS、TSX、JS、JSX 和 Go 同目录样例匹配，其他文件名和跨目录样例各自显示。

## 1.11.0 模板结构、Go 检查与项目文档

发布时使用 `check-release --against <基线清单>`，从受信任的基线提交取得清单，允许追加发布并保留之前的记录。项目登记要求 `docs/design/README.md` 和与角色源大小写完全一致的 TOML 入口。恢复中断的资产移除时核对原有归属、路径和可信发布摘要。 [模板维护入口](../../../templates/README.md) · [实施方案和验收](<../../../docs/archive/20261214013635-项目 Agent 模板审查修复与优化.md#技术方案>)

新生成的 `docs/` 文档优先使用简体中文，保留特殊语言要求及原始 PRD。VS Code 单文件夹配置继续使用项目设置，多根默认折叠放在实际工作区的共享设置中。 [项目文档](../../../templates/skills/project-agent-generator/references/flow-talk.md#项目文档和任务记录) · [VS Code 设置规则](../../../templates/skills/project-agent-generator/references/testing.md#vs-code-测试文件折叠)

Harness 全量 46 项提供历史清单、结构、工作区和 Go 回归证据。隔离项目从真实 `1.10.0` 资产升级并验收默认和启用集成标签的 Go 检查，再次同步时资产和登记文件保持原样。复合 `-run` 的个别组合须核对实际子用例，多根 Explorer 展示待界面验证。 [Go 检查规则](../../../templates/skills/project-agent-generator/references/go.md)

## 1.12.0 历史文档归并

`documentation-retention` 将[历史文档归并规则](../../../templates/skills/project-agent-generator/references/flow-talk.md#历史文档归并)加入目标项目的开发流程。模板升级保留项目原件和定制说明。用户授权整理后，按[项目流程](../../../agent-harness/workflows/development.md#历史文档归并)记录验收边界、设计决定、原路径与可恢复版本。

在隔离项目从 `1.11.0` 升级，预览识别新增指令。未确认时保留旧锁，验收后登记新版本，重复登记时锁保持稳定。原始 PRD、需求、方案和两份定制目录说明逐字节不变。发布清单通过与旧版基线的对照校验。

## 1.13.0 历史文档全文保留

`documentation-retention` 更新了[归并规则](../../../templates/skills/project-agent-generator/references/flow-talk.md#历史文档归并)。历史需求、方案和所附验收结论的全文保留在项目 `docs/`。模板升级保留原件和索引。发现旧索引仅有摘要时，报告缺口，获准后再补回全文。

发布清单与 `1.11.0`、`1.12.0` 基线对照通过。隔离项目验证了升级预览、未验收时保留旧锁和重复登记，原有正文与定制索引保持原样。Harness 全量 48 项通过。

## 1.14.0 按事项归档

`item-documentation` 支持在[事项索引](../../../docs/spec/README.md#需求与方案)下按主题查阅需求、验收和技术方案。每个事项用一页记录首次定稿时间和各章节。当时的[结构校验](../../../templates/skills/project-agent-generator/scripts/check-layout.py)接受含「需求与方案」二级标题的 `docs/SPEC/README.md`，也兼容完整的旧版需求和方案索引。具体规则见[模板约定](../../../templates/skills/project-agent-generator/references/requirements.md)。

在两个隔离项目中从 `1.13.0` 升级，分别验证保留旧索引和改用事项索引。预览、应用、登记和重复登记均通过。未确认规则或缺少有效索引时保留旧锁。首次登记事项索引时未创建旧目录。Harness 全量 51 项通过。

## 1.15.0 历史文档命名

`documentation-retention` 更新[历史归档规则](../../../templates/skills/project-agent-generator/references/flow-talk.md#历史文档归并)。新增历史文档按 `yyyyMMddHHmmss-功能名称.md` 命名，时间取项目时区的首次定稿时间。同一功能的需求、方案和验收结论保存在一页，修订沿用原名。[本项目历史索引](../../../docs/spec/README.md#历史全文)

从 `1.14.0` 升级的两个隔离项目分别使用旧索引和事项索引。未确认规则时保留旧锁，确认后登记和重复登记通过。已有归档、在用文档、原始 PRD 和定制内容的文件名、内容及修改时间均未改变。Harness 全量 52 项通过。

## 1.16.0 文档目录树

`docs-readme-tree` 在生成和升级时提示核对[文档目录树](../../../templates/skills/project-agent-generator/references/flow-talk.md#文档目录树)。新建的 [docs/README.md](../../../docs/README.md) 只写标题和一个纯文本 `tree` 代码块，列出一级目录和直属文件并简注用途。各专题索引维护下级文档。同步脚本保留已有定制内容。

两个隔离项目从 `1.15.0` 升级，分别验证了保留旧索引和定制首页、按事项索引补建一级目录树。未核验时保留旧锁，核验后重复预览、应用和登记均未改动文档及锁文件。Harness 全量 54 项通过。

## 1.17.0 文档目录小写

`item-documentation` 更新[事项归档约定](../../../templates/skills/project-agent-generator/references/requirements.md)。新项目使用 `docs/spec/README.md` 和 `docs/archive/`，只将目录名改为小写。文件名沿用原有大小写。已有项目可继续使用 `docs/SPEC/README.md` 或早期的需求与方案双索引。模板升级保留原目录、文件及项目定制。

三个隔离项目从 `1.16.0` 升级，分别保留双索引、大写目录和已改为小写的目录。另用小写目录验证首次登记。未核验时保留旧锁，重复同步后文档与锁文件的内容和修改时间均不变。Harness 全量 55 项通过。
