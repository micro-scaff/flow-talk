---
name: project-agent-generator
description: 根据当前项目生成或更新项目级 Codex Agent 配置。用户说「生成项目 agent」或要求设计项目角色及工作流时使用。
---

# 生成项目 Agent

每次生成或更新都先读取技能内置的 [Flow Talk Agent Harness 结构参考](references/flow-talk.md)，沿用其中的组织结构和维护流程。随后确定目标项目根，读取该项目及相关子目录的 `AGENTS.md`，核对依赖与锁文件、代码入口、接口契约、CI 和已有检查命令。角色名称、规则、工具、路径和验收场景都根据目标项目的证据生成。用户要求先出方案时，交付拟定角色、文件范围和验证方式，停在只读分析阶段。

更新已有项目时，先核对受管入口、手工配置和已有任务历史，保留原任务 ID 与账本。按目标项目已有记录确定兼容范围。

## 项目与 Git 边界

- 普通单仓使用一个 Git 根。按实际模块决定角色、工单和运行检查的目录。单仓中的多个包、前后端目录共用同一份 Git 基线，验收可以分别在各模块目录执行。
- 对涉及的工作目录用 `git rev-parse --show-toplevel` 核对 Git 根，并在项目声明子模块时用 `git submodule status` 核对检出状态。仅在项目涉及多个已核实的 Git 根或登记的子模块时，才按需启用跨仓分工，并为已检出的仓库分别记录 Git 基线与差异。子模块缺失检出的 `SessionStart` 提示按已核实的子模块配置生成。
- 项目未使用 Git 时，以项目根和实际模块目录组织工作，按项目适用的命令验证。

## 角色和工作流

- 每个角色写明触发条件、必读资料、真实入口、可写范围、交接对象、验证命令及回报内容。存在独立代码边界、交接或验收场景时，再拆出有明确职责的角色。
- 根会话负责与用户沟通，`main` 分流并核对交付。范围明确的常规任务走 Short。跨端或涉及数据、权限、公共契约的任务走 Standard，先定方案和验收条件，再派工实现、独立验证和只读审查。客户端限制嵌套委派时，由根会话按工单代发。
- 关键歧义由根会话结构化提问。工单明确任务 ID、目标、前置结果、可写路径和验收条件。生成配置同步与校验、任务记录与恢复入口。项目 Hook 按需启用。
- 按结构参考中的目录树落位固定核心文件。保留项目已有规则、角色、技能、Hook 和 MCP 配置，增量合并本次生成内容。按实际需要创建可选路径，从角色 Markdown 同步同名的 Codex TOML，验证配置一致性和重复生成后的稳定性。

## 结构验收

生成或更新完成后，在目标项目根运行以下两项检查。`project_agent_skill_dir` 取本 `SKILL.md` 所在目录。

```sh
python3 agent-harness/scripts/sync-codex.py --check
python3 "$project_agent_skill_dir/scripts/check-layout.py" .
```

两项检查均通过后交付，按实际结果记录命令、运行目录和验证结果。发现缺项时修正目录或同步入口后重跑。只出方案时，列出预期目录和验收命令，工作区保持只读。

## 前端技能与代码检查

- 检测到前端项目时先确认项目级 UI/UX Pro Max 是否存在。已有就复用。缺少时，优先用结构化提问提供「项目内安装」和「跳过」两个选项。提问工具不可用时，在聊天中给出相同选项。用户明确同意后将技能安装到项目 `.agents/skills/`，选择跳过时沿用已有设计资料和组件规范。 [UI/UX Pro Max 上游](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill)
- 已有 ESLint 的前端项目直接复用其配置与 lint 命令。ESLint MCP 仅在适用的 JavaScript 或 TypeScript 项目缺少 ESLint 时接入。使用项目已有的包管理器安装本地 ESLint、适配配置和官方 `@eslint/mcp`，验证代表性源码的 lint 和 MCP 调用。 [ESLint MCP 文档](https://eslint.org/docs/latest/use/mcp)
- GoSpect MCP 用于有 Go 模块且需要静态分析的项目。css-mcp 用于需要分析自维护样式质量或浏览器兼容性的项目。保留项目已有的检查入口，按技术栈、工具版本和授权范围接入。 [GoSpect MCP](https://github.com/backendArchitect/gospect-mcp) · [css-mcp](https://github.com/stolinski/css-mcp)
- 依赖和 MCP 均采用项目级安装及配置。交付中按实际结果记录依赖安装、配置注册和工具调用的状态。
