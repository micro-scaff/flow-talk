# 项目业务单元测试补齐方案

[前端与 Go 自动化测试需求](<../requirements/20261211193222-前端与 Go 自动化测试.md>)

## 测试文件位置

前端和 Go 缺少测试目录约定时，默认将业务单测写成与被测源码同目录的独立文件，方便在修改业务代码时同时找到对应断言。例如 `src/utils.ts` 对应 `src/utils.spec.ts`，`models/message_model.go` 对应 `models/message_model_test.go`。Vitest 默认可发现同目录的 `.spec.*` 或 `.test.*`，Go 使用与源码同目录的 `*_test.go`。 [Vitest 文件布局](https://vitest.dev/guide/learn/testing-in-practice#file-layout) · [Go 测试约定](https://go.dev/doc/faq#How_do_I_write_a_unit_test)

已有可用的测试布局和发现规则时沿用，因此 Flow Talk 两端仍按各自规则使用 `__test__/`。集成测试和端到端测试按项目的执行入口及隔离需求组织。其他技术栈参考项目和测试工具的原生目录惯例。

## VS Code 文件折叠

在实际打开的工作区 `.vscode/settings.json` 启用文件嵌套并默认折叠。按源码扩展名将同目录的 `*.spec.*`、`*.test.*` 或 `*_test.go` 归到匹配的源码文件下。合并既有工作区设置和嵌套子模式，保留镜像目录本身及测试发现配置。VS Code 的文件嵌套匹配同一目录下的文件。 [VS Code 文件嵌套](https://code.visualstudio.com/docs/editing/getting-started/userinterface#file-nesting)

## Flow Talk Web

沿用 `npm test`、Vitest 配置和 `__test__/` 镜像目录，新增直接调用业务实现的用例。两组用例在 Node 测试环境运行，使用隔离的存储替身验证登录态，不依赖后端服务。

| 业务实现 | 补充用例 |
| --- | --- |
| `app/pages/home/utils.ts` | 服务端确认替换本地临时消息，重复投递幂等，撤回和发送失败只影响对应消息。旧未读版本不会覆盖新状态，未读计数只在符合条件的新消息到达时增加。 |
| `app/utils/auth-session/index.ts` | 本地用户头像写入和读取时使用短地址，第三方头像保留来源，无 token、损坏存储和退出登录按各自边界处理。 |

用项目锁文件恢复已有依赖，运行 `npm test`、`npm run test:coverage`、`npm run lint` 和 `npm run typecheck`。覆盖率报告用于定位业务分支，保留现有项目阈值。Web 测试说明从 `package.json` 的 `engines.node` 和实际工具链声明取版本。

## Flow Talk Server

在 `__test__/models/` 用 Go 标准库 `testing` 验证生产模型的可观察结果。单聊唯一键覆盖双方顺序互换、无效成员和发起人与接收人为同一人。成员管理覆盖群主、管理员、普通成员和已退出或移除的成员状态。消息模型覆盖无效输入，以及正常消息与撤回消息间的正文可见性差异。

按 `go.mod` 的要求选择当前工具链，用 `make test` 和 `make vet` 发现并验证镜像目录。上述单元用例可独立执行。依赖 MySQL 或 Redis 的既有集成用例按隔离服务条件执行并单独记录结果。

## 项目 Agent 模板

- 在首次生成及增量同步时，先核对目标项目的业务源码、项目测试命令和真正覆盖的行为。已有有效的 Vitest、Jest 或原生测试入口可复用。前端缺适用运行器时，用项目包管理器引入兼容的 Vitest，更新清单及锁文件。
- 首次接入、只有演示用例或核心行为缺少断言时，优先补代表性的业务用例。记录正常、边界、失败或回归中的适用分支，关联源码、测试文件、真实命令与结果。依赖、工具或环境未就绪时保留验收待处理状态。
- 从目标项目的运行时声明选择工具版本。Node.js 核对 `engines.node` 及项目工具链声明，Go 核对 `go.mod`、`go.work` 及适用的 `toolchain`。JVM、Python 等其他技术栈核对项目声明和既有测试入口，按需使用 Maven、Gradle、pytest、`unittest` 等项目已采用的工具。
- 将新增适用规则登记到模板 `1.9.0`。验证 `1.8.0` 项目预览能识别更新，前端和 Go 的项目命令能发现同目录测试，已有测试也能通过原入口运行。临时项目运行带真实业务断言的用例，覆盖运行通过、断言失败和未发现用例的结果。测试全部跳过时核对实际通过数量，保持验收待完成。
