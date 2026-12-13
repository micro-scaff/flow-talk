# 前端开发配置与配套技能

先复用项目已有的有效配置和等效检查。适用的缺项优先按项目规则明确指定的兼容配置补齐，其余适用缺项采用 `micro-scaff/micro-tools` 已发布的对应配置包。MT 配置接入与排查使用 `mt-dev-configs`。 [配置包来源](https://github.com/micro-scaff/micro-tools/tree/main/packages-dev) · [配套技能来源](https://github.com/micro-scaff/micro-tools/tree/main/packages-agent/skills/mt-dev-configs)

## 识别规则与选择配置包

先读取目标项目及涉及目录的 `AGENTS.md`、运行时声明、`package.json`、锁文件、CI、`tsconfig` 和现有配置。按实际执行的仓库或 workspace，结合源码类型、框架和脚本逐项判断代码 lint、格式检查、样式 lint 和类型检查的适用性，注意 workspace 根共享配置。记录接入前项目是否已声明或继承 ESLint。

| 项目状态 | 处理方式 |
| --- | --- |
| 已有有效配置、工作区继承或等效检查 | 复用原有入口，保留共享配置、框架生成入口、覆盖和忽略项。 |
| 只缺运行依赖 | 清单和锁文件已有相应依赖时，用原包管理器按锁文件恢复。未声明时添加兼容的项目级开发依赖并更新锁文件。沿用有效配置，在实际执行目录核对命令。 |
| 工具已接入，缺少有效配置或运行入口 | 按项目规则或下表补适用的配置，复用现有脚本。缺少脚本时补可执行入口。 |
| 缺少适用的工具及配置 | 用项目包管理器添加所需开发依赖，更新对应锁文件，在实际执行目录接入配置和命令。 |
| 按技术栈或文件类型不适用 | 记录依据，例如无自维护样式或项目未使用 TypeScript。 |

依赖通过发布包名引用，按目标 Node.js、各工具的 `peerDependencies`、实际包导出和已有锁约束选择兼容版本。缺少兼容版本时，核验项目工具链可用的适配方式并说明依据。依赖、权限或执行条件不足时记录缺项并保留待处理状态。

| 适用缺项 | 模板配置包与选择依据 |
| --- | --- |
| JavaScript 或 TypeScript 代码 lint | ESLint 与 `@mt-kit/eslint-config`。按实际语法选默认配置、`REACT` 或 `VUE`。ESLint MCP 的接入按[生成技能](../SKILL.md#前端技能与代码检查)的适用条件和授权执行。 |
| 文件格式检查 | Prettier 与 `@mt-kit/prettier-config`。按已有 ESLint、Stylelint 的分工选择文件范围。 |
| 自维护样式的 lint | Stylelint 与 `@mt-kit/stylelint-config`。按实际样式文件选通用、React 或 Vue 对应的已发布入口。 |
| TypeScript | `@mt-kit/ts-config`。项目已使用 TypeScript 且缺适用配置时，按应用、运行环境与框架选 `base.json`、`app.json`、`node.json`、`react.json` 或 `vue.json`。保留已有路径别名和项目引用。 |

## 将对应技能加入目标项目

目标项目当前采用或本次新增任一 MT 配置包时，使用同一套 `mt-dev-configs`。目标项目已有可用 `.agents/skills/mt-dev-configs/SKILL.md` 就复用。缺少时，从目标项目根运行与该项目包管理器相配的 `@mt-kit/skills` 已发布兼容版本，只初始化 `mt-dev-configs`。下列命令中的 `mt_skills_version` 是已核实的发布版本。

```sh
npx --yes "@mt-kit/skills@$mt_skills_version" init --ai codex --skill mt-dev-configs
pnpm dlx "@mt-kit/skills@$mt_skills_version" init --ai codex --skill mt-dev-configs
```

使用默认的同名保留行为。若 CLI 与目标环境不兼容，可从已核实版本的上游复制完整 `mt-dev-configs` 目录到 `.agents/skills/`。确认入口、展示元数据与引用齐全，读取其中的 `references/package-map.md`、`references/external-usage.md` 和适用工具说明后再落地具体配置。

## 源码与测试说明

在本次新增或修改的手写 JavaScript、TypeScript 源码和测试中，文件头、具名函数、方法及组件声明采用 `/**` 开头、` * 说明` 正文、` */` 结尾的多行说明。文件头说明用途，声明说明职责、行为或适用边界，spec 文件说明所覆盖的场景。注释紧邻对应声明并沿用项目语言与术语。保留版权、框架指令等必要内容的原位置。Vue 和 Svelte 的 JavaScript 或 TypeScript 注释放在各自合法的脚本区域。

## 测试目录与入口

- 沿用目标项目已有可运行的测试目录、命名和发现配置。缺少目录约定时，在被测源码同目录为业务单测新建文件，例如 `src/utils.ts` 对应 `src/utils.spec.ts`。按测试语法和运行器配置使用 `.spec.js`、`.spec.ts`、`.spec.jsx` 或 `.spec.tsx` 等可发现的命名。
- JS、TS 纯逻辑用例适用 Node 测试环境，组件测试按框架选择相应工具。复用现有 Vitest、Jest、`node:test` 或项目的其他可用入口。仅缺用例时在该入口写业务断言。缺少可用框架或原生入口时，用项目包管理器接入 Vitest，按 `engines.node`、项目工具链、锁文件及实际 Vite 和框架版本的兼容约束选版本。按需要接入 DOM、组件、网络或浏览器工具，更新依赖清单和锁文件，保留源码别名与框架转换。
- 首次生成或增量同步时按[业务单测基线](testing.md#业务单测基线)补齐缺少的有效业务用例。新增、修改或修复可观察行为时，按[前端分层方案](testing.md#前端)核对受影响的单元分支和其他层级。
- 按需扩充测试发现范围，将新增用例纳入项目脚本、CI、lint 和适用的类型检查。CI 使用一次性运行入口，发现零个可运行用例或断言失败时返回失败。浏览器套件沿用项目的端到端测试目录和独立运行入口，新增入口按实际测试环境配置。

## 验收

在实际 workspace 运行受影响的现有命令或新增检查脚本，核对代表性文件的有效配置与检查结果。对新接入的检查，用能触发一条规则的隔离样例确认命令实际报错，再运行正常检查。按影响验证类型或构建结果。实际运行新增和改动的 spec，核对用例名称、断言结果和测试发现范围。只在本次接入 MCP 时验证 MCP 调用。

在目标项目规则中写明适用的配置来源、运行目录和命令。记录依赖版本、锁文件、技能路径、命令结果及未覆盖原因。各项适用检查取得实际证据后，再将对应的模板条目标为 `satisfied`。
