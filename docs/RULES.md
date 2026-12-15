# 项目规则

[项目首页](../README.md) · [命名与代码风格](CONVENTIONS.md) · [测试指南](TESTING/README.md)

下表按改动范围列出检查条件。各项细则由对应规则文件维护。

| 适用范围 | 开发与检查要求 | 依据 |
| --- | --- | --- |
| 主仓库 | 区分主仓库、Web 与 Server 的工作树。核对两端的 Git 根、提交和差异，按仓库记录改动与验证结果。 | [项目规则](../agent-harness/rules/project.md) |
| Web | 在客户端根目录用 npm 和锁文件管理依赖。可观察行为变化要补充测试。路由、SSR、构建配置或依赖变化还要检查生产构建。 | [Web 规则](../agent-harness/rules/web.md) |
| Server | 在服务端根目录运行检查。Go 改动使用包含镜像测试目录的 Make 目标。数据库集成用例需要隔离的测试服务。 | [Server 规则](../agent-harness/rules/server.md) |
| HTTP 与 WebSocket | 同时核对路由、控制器、接口定义、前端封装和调用。契约变化时同步维护文档和用例。 | [接口目录](API/README.md) · [跨端验收](TESTING/跨端验收.md) |
| 会话成员、附件或鉴权 | 验证退群或权限撤销后的历史访问、附件读取和实时接收范围。重连时检查握手票据与漏收补齐。 | [审查规则](../AGENTS.md#code-review-rules) |
| 项目 Agent | 在 Harness 源文件中维护角色、技能和 Hook，按维护说明同步并检查生成入口。通用模板变更另按发布流程登记。 | [维护命令](../agent-harness/README.md) · [模板发布](../templates/README.md#发布新版本) |

## 运行前提与结果记录

- 服务端启动前完成建表和迁移。通过本地环境提供凭据，检查所用数据库与运行模式。参见[本地启动](../README.md#本地启动)与[服务端配置加载](../flow-talk-server/models/database.go)。
- 运行写入数据的测试前，核对隔离库和可选 Redis 环境。必跑用例需实际执行并通过。记录缺少的依赖、未执行的场景及影响。详见[测试画像](../agent-harness/profiles/testing-profile.md)。
- 更新主仓库的子模块指针时，按锁定的两个提交验证兼容性。提交审查时给出适用的验证结果。任务记录的存放位置见[日志与恢复](../agent-harness/workflows/logging.md)。
