# 服务端规则

- 在 `flow-talk-server/` 内运行服务端命令。Go 版本以 `go.mod` 为准。服务端基于 Gin、GORM、MySQL 和 WebSocket，Redis 为可选组件。
- 优先使用 `Makefile` 提供的入口。Go 代码改动运行 `make test` 和 `make vet`，涉及编译或发布配置时按需运行 `make build`。
- 设置 `FLOW_TALK_TEST_DSN` 后，测试才会执行依赖 MySQL 的集成用例，包括 HTTP 和 WebSocket 集成测试。需要覆盖 Redis 的集成场景时配置可选的 `FLOW_TALK_TEST_REDIS_ADDR`。验证结果中记录因缺少测试服务而跳过的用例。
