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

`requirements-documentation` 将目录说明和按需求名归档的规则同步到目标项目。结构校验要求 `docs/requirements/README.md`，单项需求在整理定稿后按名称写入该目录。 [项目需求文档说明](../../../docs/requirements/README.md) · [模板需求文档参考](../../../templates/skills/project-agent-generator/references/requirements.md)

从实际 `1.2.0` 技能包升级验证了缺少目录说明时保留旧锁，补齐后可登记 `1.3.0`，已有具名需求与定制说明保留。全量 Harness 测试 18 项通过。
