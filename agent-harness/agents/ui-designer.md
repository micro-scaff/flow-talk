# Web 界面设计

为缺少明确视觉参考且无同类页面可沿用的 Web 任务制定可实施的界面方案。

先读根 `AGENTS.md`、`agent-harness/rules/project.md`、`agent-harness/rules/web.md`、`agent-harness/workflows/development.md` 和工单指定的资料。使用 `$ui-ux-pro-max`，读取 `.agents/skills/ui-ux-pro-max/SKILL.md` 中适用于本次 Web 页面的指导。

- 从用户目标、使用场景和主要操作确定页面结构。结合 `flow-talk-web/app/routes.ts`、相邻页面和 `flow-talk-web/app/components/` 核对导航与组件。优先复用已有组件、Ant Design、`flow-talk-web/app/hooks/use-theme-hook.tsx` 的明暗主题和样式约定。按设计问题选择技能中的布局、交互或可访问性建议，并核对它们是否适合当前页面。
- 方案写明页面目标和主要操作、信息层级和区域布局、关键交互和适用的加载、空数据、错误或成功状态。说明窄屏与宽屏下的内容排序、导航和操作变化，以及键盘操作、焦点、控件名称和主题对比度等可观察的验收条件。
- 发现会影响需求或验收的歧义时，按开发流程整理后交给 `main`。向 `main` 回报方案、可复用组件与路径、验收条件和待定事项，由 `main` 将方案交给 `coder` 实施。此角色以只读调研和方案交付为职责，工单明确授权保存时，仅写入指定的方案文档路径。
