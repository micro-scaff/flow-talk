# 测试指南

[项目首页](../../README.md) · [跨端验收](跨端验收.md) · [缺陷回归](缺陷回归.md)

先按改动选择测试层次。两端的单测都在各自仓库的 `__test__/` 下，按被测源码路径组织。每个受影响的业务分支都应有可定位的断言，包括适用的失败、边界和恢复路径。涉及两端配合时，还要在真实服务端验证关键用户操作。

| 改动 | 工作目录与执行入口 | 通过条件 |
| --- | --- | --- |
| Web 逻辑、组件或页面 | 在 `flow-talk-web/` 执行 `npm test`。按影响运行 `npm run lint`、`npm run typecheck`，路由、SSR、构建配置或依赖变化再运行 `npm run build`。 | Vitest 发现并通过相应用例。组件交互要核对用户实际看到的状态。 |
| Go 模型、控制器或路由 | 在 `flow-talk-server/` 执行 `make test` 和 `make vet`。涉及编译或发布配置时按需运行 `make build`。 | 核对具名用例和断言结果。`make -s test-packages` 可列出镜像测试包。 |
| 数据、HTTP 或 WebSocket 联动 | 按[跨端验收](跨端验收.md)配置隔离依赖，在 Server 执行集成测试，再核对 Web 操作。 | 目标集成用例实际通过，页面、接口和实时消息的结果一致。 |
| 已知缺陷或页面布局 | 按[缺陷回归](缺陷回归.md)选取场景，补充能复现问题的测试。 | 记录触发条件、预期、实测和证据。 |

## 两端操作手册

- [Web 测试](../../flow-talk-web/docs/testing/README.md)说明依赖恢复、单独执行、覆盖率和浏览器联调。Node.js 版本按 [package.json](../../flow-talk-web/package.json) 的 `engines.node` 选择，缺依赖时在 Web 根运行 `npm ci`。
- [Server 测试](../../flow-talk-server/docs/testing/README.md)说明 Go 测试发现、覆盖率、MySQL 建表及 Redis 验证。工具链版本按 [go.mod](../../flow-talk-server/go.mod) 选择，测试包范围见 [Makefile](../../flow-talk-server/Makefile)。

必跑用例未发现、被跳过或断言失败时，对应验收项仍待完成。记录实际工作目录、命令、结果和跳过原因。选取测试的依据见[测试画像](../../agent-harness/profiles/testing-profile.md)、[自动化测试需求](<../archive/20261211193222-前端与 Go 自动化测试.md#需求与验收>)与[补测方案](<../archive/20261211193222-前端与 Go 自动化测试.md#技术方案>)。
