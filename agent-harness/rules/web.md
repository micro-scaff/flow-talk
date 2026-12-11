# Web 客户端规则

- 在 `flow-talk-web/` 内运行 Web 命令。项目使用 React Router Framework Mode，启用 SSR，主要应用代码位于 `app/`。
- 使用 npm 和仓库的 `package-lock.json`。所需 Node.js 版本见 `package.json` 的 `engines.node`。按锁文件安装依赖可运行 `npm ci`，依赖变更时同步更新锁文件。
- 新增、修改或修复可观察行为时，在 Web 子仓根 `__test__/` 按源码相对路径补充测试，并执行 `npm test`。按影响运行 `npm run lint` 和 `npm run typecheck`。类型检查包含 React Router 类型生成。涉及路由、SSR、构建配置或依赖时，运行 `npm run build`。 [前端测试文档](../../flow-talk-web/docs/testing/README.md)
- 开发环境的 `/api` 由 Vite 代理至服务端，代理包含 WebSocket。涉及会话、消息或实时通信行为时，使用实际服务端验证对应的页面流程。

## 页面设计

- 新建或重新设计页面时，如果用户没有提供设计稿、截图或明确的视觉要求，且项目中没有可沿用的同类页面，优先使用 `$ui-ux-pro-max`。先明确页面目标和主要操作，再确定布局、信息层级、交互状态和响应式行为，随后实现。
- 符合上述条件时，`main` 先按开发流程派 `ui-designer` 产出页面方案，再将方案交给 `coder` 实现。
- 已有设计稿或同类页面时，优先沿用其设计。新增部分复用项目现有的组件、主题和样式约定，缺少明确参考的部分可用 `$ui-ux-pro-max` 补充。
