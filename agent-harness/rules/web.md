# Web 客户端规则

- 在 `flow-talk-web/` 内运行 Web 命令。项目使用 React Router Framework Mode，启用 SSR，主要应用代码位于 `app/`。
- 使用 npm 和仓库的 `package-lock.json`。所需 Node.js 版本见 `package.json` 的 `engines.node`。按锁文件安装依赖可运行 `npm ci`，依赖变更时同步更新锁文件。
- 应用代码改动按影响运行 `npm run lint` 和 `npm run typecheck`。类型检查包含 React Router 类型生成。涉及路由、SSR、构建配置或依赖时，运行 `npm run build` 验证构建。当前 `package.json` 未提供 `test` 脚本。
- 开发环境的 `/api` 由 Vite 代理至服务端，代理包含 WebSocket。涉及会话、消息或实时通信行为时，使用实际服务端验证对应的页面流程。
