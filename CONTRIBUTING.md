# 参与 Flow Talk 开发

[项目首页](README.md) · [开发约定](docs/CONVENTIONS.md) · [项目规则](docs/RULES.md) · [测试指南](docs/testing/README.md)

## 先选工作目录

按[克隆和更新](README.md#克隆和更新)检出项目。主仓库、Web 和 Server 有各自的 Git 历史。在准备修改的仓库运行 `git status --short --branch`，确认当前分支和已有改动。如果子模块显示分离的 HEAD，先从配套提交创建自己的开发分支。

| 想改什么 | 从哪里开始 | 同时核对 |
| --- | --- | --- |
| 页面、交互、客户端状态 | [Web 路由表](flow-talk-web/app/routes.ts) | [功能规格](docs/spec/README.md)和对应的组件或逻辑测试 |
| 请求处理、权限、数据存储 | [服务端路由](flow-talk-server/routers/router.go) | 对应控制器、模型和[服务端测试](flow-talk-server/docs/testing/README.md) |
| 接口、消息事件、重连 | [接口目录](docs/api/README.md) | 两端调用、错误分支和[跨端验收](docs/testing/跨端验收.md) |
| 项目文档、流程或模板 | [文档命名](docs/CONVENTIONS.md#文档命名与链接)、[Harness 维护](agent-harness/README.md)、[模板维护](templates/README.md) | 导航、源文件、生成入口与各自适用的检查 |

## 从问题到验证

1. 写清触发步骤、当前结果和期望结果。对照[需求与方案](docs/spec/README.md#需求与方案)确认边界。同一事项更新原页，新事项按[文档约定](docs/CONVENTIONS.md#需求与方案)建档。重启已归档事项时保留[历史原文](docs/CONVENTIONS.md#历史文档)。
2. 在对应仓库修改实现和覆盖这些行为的测试。修复缺陷时，保留能重现问题的输入和断言。例如修复重连漏消息，需要覆盖新消息先到、旧消息随后补齐的顺序。
3. 按[测试指南](docs/testing/README.md)运行受影响的检查。记录工作目录、命令、通过结果及跳过原因。若修改影响用户操作或接口，同步更新相应主题页。
4. 在每个改动过的仓库查看 `git diff`、`git diff --cached` 和 `git status --short`，检查未跟踪文件、意外的子模块指针变化和本地配置。

## 提交审查

说明改动解决的具体问题、受影响的入口、验证证据与仍待检查的场景。页面变化附必要的窗口尺寸和截图，协议变化写明旧客户端行为及发布顺序。

涉及多个仓库时，分别提交两端改动。确认子仓提交可由其他人检出后，再在主仓库更新对应指针。用 `git diff --cached --submodule=log` 核对将要提交的组合，按该组合执行联调。仅修改主仓库文档时无需更新指针。
