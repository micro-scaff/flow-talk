# Harness 维护记录

| 主题 | 查阅入口 | 主要读者 |
| --- | --- | --- |
| 派工与需求澄清 | [澄清与交接](dispatch/clarification.md) · [角色分工](dispatch/roles.md) | 根会话、`main`、执行角色 |
| Python 维护脚本、日志与任务恢复 | [设计决定](logging/design.md) · [验证结果](logging/verification.md) | 根会话、`main`、`coder` |
| 项目 Agent 模板版本和同步 | [版本约定与验收](templates/versioning.md) · [模板审查与修复](<../../docs/archive/20261214013635-项目 Agent 模板审查修复与优化.md#技术方案>) · [分层测试方案](../../templates/skills/project-agent-generator/references/testing.md) | 根会话、`main`、`coder`、`tester` |
| 需求与方案整理 | [事项索引](../../docs/spec/README.md#需求与方案) · [归档约定](../../docs/CONVENTIONS.md#需求与方案) · [文档整合记录](../../docs/archive/20261215110039-项目文档整合与规范化.md) | 根会话、`main`、`solution-designer` |
| 头像与实时消息缺陷回归 | [验收条件](../../docs/testing/缺陷回归.md#头像消息与搜索) · [前端测试](../../flow-talk-web/docs/testing/README.md) · [头像与登录接口](../../flow-talk-server/docs/前端对接文档.md) | `coder`、`tester`、`code-reviewer` |

本地头像通过现有媒体会话代理读取，登录响应和浏览器持久会话仅保留短地址。实时消息可以先于重连校准到达，缓存中的实时消息不构成历史连续的证据。回归验收关注先收到新消息再加载漏收历史，以及旧消息回执。

任务验收后，按主题归档可复用的决定、当前维护命令和实测证据，并在这里登记入口和适用角色。使用仓库相对链接。历史任务仍按原任务 ID 从本地账本查阅。[日志和恢复流程](../../agent-harness/workflows/logging.md)
