# 开发约定

[项目首页](../README.md) · [项目规则](RULES.md) · [贡献指南](../CONTRIBUTING.md)

## Web 客户端

| 内容 | 写法和位置 | 现有示例 |
| --- | --- | --- |
| 路由与页面 | 在路由表登记入口。页面放在 `app/pages/<功能>/`，页面专用组件和 Hook 就近组织。 | [路由表](../flow-talk-web/app/routes.ts) · [会话工作台](../flow-talk-web/app/pages/home/index.tsx) |
| 组件与 Hook | 组件使用 PascalCase。Hook 函数以 `use` 开头，文件沿用小写连字符命名。 | [AuthShell.tsx](../flow-talk-web/app/components/auth/AuthShell.tsx) · [use-websocket-hook.ts](../flow-talk-web/app/hooks/use-websocket-hook.ts) |
| HTTP 请求 | 沿用 `app/api/data-<操作>/`，在 `index.ts` 中调用共享客户端，在 `type.ts` 中定义请求和结果类型。保留接口字段的拼写。 | [消息分页](../flow-talk-web/app/api/data-message-list/index.ts) · [参数类型](../flow-talk-web/app/api/data-message-list/type.ts) |

TypeScript 沿用所在模块的两空格缩进和类型导入方式，检查项见 [ESLint 配置](../flow-talk-web/eslint.config.js)。认证页复用 `AuthShell`，工作台沿用现有组件和[主题样式](../flow-talk-web/app/styles/redesign/base.css)。新增控件要能看见键盘焦点。检查浅色、深色和窄屏下的长内容换行，相关场景见[布局回归](testing/缺陷回归.md#认证页和聊天布局)。

## Go 服务端

按现有包的职责组织修改。以消息为例，[路由层](../flow-talk-server/routers/router.go)绑定方法、路径和中间件，[控制器](../flow-talk-server/controllers/message_controller.go)解析请求并组织响应，[模型层](../flow-talk-server/models/message_model.go)处理业务和持久化。文件名用小写单词和下划线，例如 `message_model.go`。导出名称用大写字母开头，保持 `ID`、`HTTP` 等缩写的现有写法，使用 `gofmt` 格式化 Go 源码。

## 测试文件

两端都在各自仓库根目录的 `__test__/` 下按源码相对路径放置测试。Web 示例为 [utils.ts](../flow-talk-web/app/pages/home/utils.ts) 与 [utils.spec.ts](../flow-talk-web/__test__/app/pages/home/utils.spec.ts)。Go 在对应包目录使用 `*_test.go`，例如 [message_model_test.go](../flow-talk-server/__test__/models/message_model_test.go)。执行方式见[测试指南](testing/README.md)。

## 文档命名与链接

- `docs/` 下各级英文目录名使用小写，英文文件主名沿用大写，扩展名为 `.md`。主题入口统一为 `README.md`，例如 [api/http/README.md](api/http/README.md)。专题页优先使用简体中文，例如[消息查询与回执](api/http/消息查询与回执.md)。
- 先在已有页面补充章节。独立主题拆页时，父级索引直接链接子页，子页提供返回入口。使用相对路径并核对大小写，含空格的目标用尖括号包裹或编码为 `%20`。
- 原始 PRD 在 `prd/` 中保留原文和版本文件名。当前功能、接口和测试步骤在各主题维护，规划中的功能标明进度。

## 需求与方案

先查[事项索引](spec/README.md#需求与方案)。同一事项只维护一页，例如[管理后台](spec/管理后台.md)。修订时沿用原文件名和首次定稿时间。

- 新事项使用 `docs/spec/<事项名>.md`。文件名只替换路径分隔符等无效字符，正文标题保留事项名。标题下记录首次定稿的上海时间（`Asia/Shanghai`，精确到秒）。
- 「需求与验收」写明目标、范围和可验证的验收条件，按需补充约束与依赖。影响交付的歧义按[需求澄清流程](../agent-harness/workflows/development.md#需求澄清)处理。
- 「技术方案」记录实现选择、受影响的模块、验证方式和必要的迁移步骤。仅交付方案时也写在这一节。实施与验收工单直接链接对应章节，实测证据按[任务记录流程](../agent-harness/workflows/logging.md)保存。

## 历史文档

历史文档统一保存为 `docs/archive/yyyyMMddHHmmss-功能名称.md`，例如 [20261213122700-主仓库拉取脚本.md](archive/20261213122700-主仓库拉取脚本.md)。

- 采用功能首次定稿的上海时间（`Asia/Shanghai`），按年月日、24 小时制时分秒写满 14 位。迁移时沿用原时间，后续补充或重启时更新同一文件。
- 每个功能一页，保留需求、技术方案和所附验收结论的完整正文。文件名只替换路径分隔符等无效字符，标题保留功能名称。若目标路径已有其他内容，保留原件并核对归属。
- 经授权归档时，逐份核对原文、来源和链接，在[历史索引](spec/README.md#历史全文)登记。原文无法核实或仍有任务依赖原路径时，保留原件。未完成的检查列入[待办事项](TODO.md)。
