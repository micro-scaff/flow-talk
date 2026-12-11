# Flow Talk 测试画像

- 在 `flow-talk-web/` 运行 `npm test`，以 Vitest 验证纯逻辑，用 React Testing Library 和 jsdom 验证组件交互。需要恢复已声明依赖时运行 `npm ci`。涉及路由、状态或请求协作时补相应集成断言，涉及关键跨端流程时启动实际服务端做浏览器验收。 [前端测试文档](../../flow-talk-web/docs/testing/README.md)
- 在 `flow-talk-server/` 运行 `make test`，以 Go 原生 `testing` 验证业务逻辑，用 `httptest` 验证 HTTP 行为。按场景使用 `FLOW_TALK_TEST_DSN` 启用隔离 MySQL 用例，用 `FLOW_TALK_TEST_REDIS_ADDR` 验证 Redis 跨实例投递。解析与输入约束或性能变更分别评估模糊测试、基准测试的需要。 [服务端测试文档](../../flow-talk-server/docs/testing/README.md)
- 共同验收时，从各自子仓运行测试，记录两端 Git 提交、工作目录、依赖和实际执行结果。根仓变更子模块指针时，使用新指针锁定的提交组合验收。 [跨端验收流程](../workflows/codex-tools.md#跨端浏览器验收)
- 按工单记录覆盖清单。Go 镜像测试需要生成覆盖报告时，用 `-coverpkg` 明确包括被测生产包。缺少集成环境时记录受影响场景和跳过原因，必跑项留待验收。 [测试者规则](../agents/tester.md)
