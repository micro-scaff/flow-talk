# 项目 Agent 模板 1.10.0 审查与优化清单

## 审查范围

检查 `templates/` 的生成入口、参考规则、发布清单、项目锁、结构校验与 Go 检查资产。使用正式 `1.10.0` 包和隔离的小型项目验证相关行为。VS Code 多根工作区结论来自模板规则与官方设置定义对照。 [模板入口](../../templates/README.md) · [生成技能](../../templates/skills/project-agent-generator/SKILL.md) · [发布清单](../../templates/skills/project-agent-generator/releases.json)

## 已复现的缺陷和恢复问题

| 优先级 | 问题与证据 | 建议与验收 |
| --- | --- | --- |
| P1 | **Go 测试可能在没有实际子用例通过时误报成功。** 唯一子用例调用 `t.Skip`，父级仍产生具名 `pass`，模板返回 `0`。筛选不存在的子用例时，Go 打印 `no tests to run`，检查也返回 `0`。普通顶层用例全部跳过时会正确返回失败。 [测试结果判定](../../templates/skills/project-agent-generator/assets/check-go.py#L105-L124) | 在 JSON 事件中区分组织子用例的父项和实际通过的用例，处理筛选零匹配。验证独立顶层通过、子用例通过、全部跳过、筛选无匹配及真实失败。 |
| P1 | **未启用的 Go 构建标签会使镜像包干扰正常检查。** 临时模块的普通单测通过，但 `__test__/integration` 只有标记为 `integration` 的测试文件时，默认 `test` 和 `vet` 均失败。启用该标签后均通过。脚本按文件名收集镜像包，没有按当前 Go 构建配置判断包是否参与检查。 [镜像包枚举](../../templates/skills/project-agent-generator/assets/check-go.py#L44-L50) · [测试与 vet](../../templates/skills/project-agent-generator/assets/check-go.py#L105-L137) | 使用与后续命令一致的 Go 工具链、构建标签和平台选择镜像包。只排除当前构建条件下没有可用文件的包。验证标签开关均符合预期，真实编译和加载错误仍会失败。 |
| P1 | **技术方案目录说明缺失仍可登记模板版本。** `docs/design/README.md` 在 `1.7.0` 起属于目标项目的必需文件，结构脚本的固定文件列表没有它。在不含该文件的隔离项目中，正式 `1.10.0` 接受验收决定并成功登记版本。 [固定文件校验](../../templates/skills/project-agent-generator/scripts/check-layout.py#L8-L18) · [技术方案规则](../../templates/skills/project-agent-generator/references/flow-talk.md#技术方案归档) | 加入固定结构检查，并让曾登记但缺文件的项目能通过新版本补齐。回归应覆盖缺文件拒绝登记、旧锁保持和补齐后重试成功。 |
| P2 | **Go 注释校验误判混合 SPDX 与用途说明的文件头。** 一个格式正确的多行块同时含 SPDX 声明和文件用途时，检查器报缺少文件头。将许可证和用途拆成两个块后可以通过。 [注释内容判定](../../templates/skills/project-agent-generator/assets/go-comment-checker.go.txt#L20-L46) | 识别许可证行后继续判断其余正文。验证纯许可证块不能代替用途说明，混合说明块和独立说明块均可通过。 |
| P2 | **升级中断后遇到上游移除资产，项目无法直接继续同步。** 在临时发布包登记 `1.0.0`、执行 `1.1.0 apply` 后保留旧锁，再预览删除该资产的 `1.2.0`，得到 `conflict`。资产字节与中间发布一致，项目锁和文件均受到保护。 [资产更新和移除判定](../../templates/skills/project-agent-generator/scripts/sync-template.py#L339-L371) | 明确中断恢复策略。确认已有归属、路径一致且内容吻合可信中间发布时，允许完成恢复或提供明确的修复入口。无归属或本地改写时继续保留冲突。 |
| P3 | **普通角色入口的大小写不一致可通过结构校验。** 在不区分大小写的卷上，`coder.md` 配 `Coder.toml` 会通过，`tester.md` 配 `Tester.toml` 会失败。脚本仅对 `tester` 使用实际文件名精确比较。 [角色同名检查](../../templates/skills/project-agent-generator/scripts/check-layout.py#L38-L52) | 对全部受管角色按实际目录项精确匹配。用同名、大小写不一致、缺入口三个场景验收。 |

## 需要补充约定和优化的地方

| 顺序 | 优化项 | 具体改法 |
| --- | --- | --- |
| 1 | **把发布校验和历史校验都自动化。** 在临时副本中修改已发布的早期指令文本，`check-release` 仍返回 `1.10.0`。技能内容摘要不包含 `releases.json`，清单当前通过结构校验。 | 按已发布提交或标签对照历史版本记录，CI 拒绝修改或删除历史条目。 [发布流程](../../templates/README.md#发布新版本) · [摘要范围](../../templates/skills/project-agent-generator/scripts/sync-template.py#L116-L136) |
| 2 | **统一入口和首次使用步骤。** README 的相对命令从 Flow Talk 仓库根可以运行，从 `templates/` 或其他项目根直接照抄会找不到脚本。 | 补命令执行目录和完整技能包路径示例，说明首次生成由技能写入目标项目，`apply` 负责同步受管资产，`record` 要用项目已有或生成的 `sync-codex.py`。将「更新项目 agent」同时写进技能触发描述，说明怎样识别或指定上游发布。 [模板 README](../../templates/README.md) · [关键词](../../templates/AGENTS.md#生成项目-agent) · [技能描述](../../templates/skills/project-agent-generator/SKILL.md#生成项目-agent) |
| 3 | **写清受管资产的路径迁移限制。** README 建议旧 ID 删除、新 ID 添加。临时发布包把 `tools/check` 改为 `tools/check/main` 时，历史祖先路径重叠会被拒绝。 | 补充可直接迁移的范围与分阶段处理方式。若后续支持这种迁移，再补跳过中间版本和重试用例。 [资产发布说明](../../templates/README.md#发布新版本) · [资产路径检查](../../templates/skills/project-agent-generator/scripts/sync-template.py#L271-L277) |
| 4 | **给 Go 注释检查补文件范围入口。** 实测一个新文件注释合格时，模块中一份未改的历史文件仍可使全模块注释检查失败。 | 支持传入工单文件清单，保留全模块验收入口。先验收本次范围，再将历史存量治理单独安排。 [Go 检查脚本](../../templates/skills/project-agent-generator/assets/check-go.py#L72-L101) · [范围约定](../../templates/skills/project-agent-generator/references/go.md#只补缺项) |
| 5 | **区分 VS Code 单文件夹和多根工作区。** 当前模板按 `.vscode/settings.json` 统一配置。官方定义中，`explorer.fileNesting.expand` 属于窗口级配置。在多根工作区只写某个文件夹的设置时，默认折叠可能无法生效。 | 为多根工作区使用 `.code-workspace` 的共享 `settings` 配置默认折叠，资源级匹配继续按目录合并。该项为源码和官方文档对照，待实际多根 Explorer 验收。 [模板折叠规则](../../templates/skills/project-agent-generator/references/testing.md#vs-code-测试文件折叠) · [官方设置定义](https://github.com/microsoft/vscode/blob/main/src/vs/workbench/contrib/files/browser/files.contribution.ts#L637-L650) · [多根工作区规则](https://code.visualstudio.com/docs/editing/workspaces/multi-root-workspaces#settings) |
| 6 | **分开固定结构、可选能力和回归夹具。** | 固定文件由结构脚本统一核对。将 VS Code、Go 资产、第三方技能和 MCP 的适用条件留在对应参考。补无锁项目、旧锁升级、中断后重试、Go 标签与全跳过、VS Code 两种工作区形态的隔离用例。把可在脚本判断的结果加入验收，技能文案和项目约定按实际交付复核。 [结构参考](../../templates/skills/project-agent-generator/references/flow-talk.md) · [同步回归](../../agent-harness/tests/test_template_sync.py) |

优先修复三项 P1，再处理 Go 注释、资产恢复和大小写误判。发布入口与 README 的整理可与回归用例一起交付。涉及已发布行为的修改按模板流程追加新版本。

## 检查结果

- 正式模板 `check-release`、根仓 `check-layout.py`、Harness 全量 29 项及 `git diff --check` 均通过。核对了模板内 46 个相对文档链接及锚点。
- 缺陷复现使用临时项目和临时模板副本。Go 用例在禁用依赖网络获取的小模块运行。模板文件和前后端仓库未写入本次审查改动。

## 实施安排

[实施需求](<../requirements/20261214013635-项目 Agent 模板审查修复与优化.md>)

| 工单 | 改动与验收 |
| --- | --- |
| Go 检查 | 以实际通过的测试用例为依据，按生效的 Go 构建条件选择镜像包。格式和注释检查可接收模块相对文件路径。覆盖无匹配、全跳过、编译失败、镜像标签和混合许可证块。 |
| 结构、资产和版本 | 验收技术方案目录和角色入口的精确名称。允许删除受管且仍与可信中间版本匹配的资产。用追加发布前的清单比较历史，CI 从分支基线读取清单。确认旧锁可补齐结构并登记新版。 |
| 模板文档和工作区 | 补首次生成与更新入口、资产迁移约束及工作区设置层。已有镜像目录或用户设置继续沿用。新增登记条目并用单文件夹、多根和旧锁夹具验证。 |

本次按兼容更新登记 `1.11.0`，保留到 `1.10.0` 的历史发布项。结构修复、VS Code 规则和文档语言作为升级指令分发，Go 检查脚本和注释资产以源文件摘要分发。历史路径仍按文件占位与祖先关系验收，存在重叠时选择无重叠的新资产路径或在目标项目通过指令迁移。

## 1.11.0 实施验收

- 发布包与实际 `1.10.0` 基线对照通过，Harness 全量 46 项通过。CI 配置的发布历史检查已用同一命令在本地验证。
- 在隔离 Go 项目复用真实 `1.10.0` 资产完成升级。同步前登记被拒绝，应用新资产后通过指定文件的格式与注释检查，分别验证默认和显式启用集成标签的测试及 `vet`。登记后重复同步，资产与锁均无改写。
- 单文件夹和多根工作区的测试均通过，覆盖登记门槛、已有配置层级和保留原文件。当前环境启动 VS Code 未成功，实际多根 Explorer 折叠待界面验证。
- Go 复合过滤同时选入不存在的子用例和被跳过的独立用例时，Go 可能只输出父项通过而省略零匹配提示。该场景按规则拆开筛选或核对目标子用例的事件。 [Go 验收规则](../../templates/skills/project-agent-generator/references/go.md)
