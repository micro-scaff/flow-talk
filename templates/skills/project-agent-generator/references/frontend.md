# 前端开发配置与配套技能

前端项目缺少适用规则时，优先选用 `micro-scaff/micro-tools` 的已发布配置包。配置接入与排查使用其中的 `mt-dev-configs`。 [配置包来源](https://github.com/micro-scaff/micro-tools/tree/main/packages-dev) · [配套技能来源](https://github.com/micro-scaff/micro-tools/tree/main/packages-agent/skills/mt-dev-configs)

## 识别规则与选择配置包

- 先读目标项目近处的 `AGENTS.md`、运行时版本、`package.json`、锁文件、CI、`tsconfig` 和现有工具配置。根据真实框架、样式源码及任务范围，逐项确认工具和规则，包含 workspace 根继承或共享的配置。记录接入前是否已有 ESLint。
- 保留有效的配置、框架生成入口、本地覆盖、忽略项和项目脚本。在实际运行该工具的项目根或 workspace/package 补适用缺项。在目标 Node 版本、各工具的 `peerDependencies`、实际发布导出和现有锁约束之间选择兼容的发布版本。使用目标包管理器添加项目开发依赖并更新对应锁文件。
- 通过 npm 发布包名引用。缺少兼容版本时，沿用项目工具链可用的适配方式并说明依据。按实际问题选择包，区分代码质量检查、格式化、样式 lint 和类型检查的范围。

| 缺少的适用规则 | 优先配置包与选择依据 |
| --- | --- |
| ESLint | `@mt-kit/eslint-config`。按实际语法选默认配置、`REACT` 或 `VUE`。已有 ESLint 时补缺规则并复用已有命令。仅当适用项目接入前缺少 ESLint 时，安装 ESLint 及官方 `@eslint/mcp`。 |
| Prettier | `@mt-kit/prettier-config`。用于需要格式检查的文件。按项目现有 ESLint、Stylelint 分工选择文件范围。 |
| Stylelint | `@mt-kit/stylelint-config`。对项目维护的样式按实际文件选通用、React 或 Vue 对应的已发布入口。 |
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

## 镜像测试

- 以实际被测源码相对目标项目根的路径映射测试文件。保留目录层级、去掉最后一个源扩展名，在根 `__test__/` 下生成同名 `.spec.ts`。`src/components/Button.tsx` 对应 `__test__/src/components/Button.spec.ts`，`packages/site/src/slug.ts` 对应 `__test__/packages/site/src/slug.spec.ts`。同目录的源文件名发生冲突时可保留源扩展名区分，测试文件仍以 `.spec.ts` 结尾。测试文件本身无需生成对应测试。
- 新建或改变可观察行为时，新增或更新相应断言。初次生成项目 Agent、目标范围有实际源码却缺少测试时，按获准范围选代表性的真实入口补齐。复用能覆盖行为的已有用例和命令，保留已有测试位置，新增 `.spec.ts` 采用镜像路径。按实际需求覆盖正常、错误或边界行为。纯类型和样式从可观察的类型约束或消费效果选择适用场景。
- 复用项目已有的测试框架和执行入口。当前配置无法发现镜像目录时，按项目框架在测试发现配置或脚本中纳入 `__test__/**/*.spec.ts`，并验证解析和转换。缺少测试工具时，通过现有包管理器采用与目标技术栈兼容的项目级方案。测试文件保持合法 TypeScript，组件测试可使用项目已有的渲染 helper 或 API。

## 验收

按目标范围运行受影响的现有命令或补出的检查脚本，确认配置解析、代表性文件、类型或构建结果。实际运行新增和改动的 spec，核对用例名称、断言结果和测试发现范围。只在本次接入 MCP 时验证 MCP 调用。交付记录实际 workspace、包版本、锁文件、技能路径、命令结果及因版本或环境限制尚未覆盖的项。
