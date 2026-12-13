# Flow Talk（流言）

Flow Talk 是一个即时通讯项目，由 Web 客户端和服务端组成，支持浏览器中的实时单聊和群聊。

## 克隆和更新

首次克隆时，使用以下命令自动检出主仓库记录的 Web 和 Server 子模块版本。

```sh
git clone --recurse-submodules https://github.com/micro-scaff/flow-talk.git
```

如果克隆时没有使用 `--recurse-submodules`，在主仓库根目录运行以下命令，初始化并检出 Web 和 Server 子模块。

```sh
git submodule update --init --recursive
```

该命令检出主仓库当前提交记录的子模块版本。如果当前提交仅有 `.gitmodules` 配置，需要先在主仓库登记并提交子模块指针。

已有工作区可以运行 `./scripts/pull.sh` 更新主仓库与子模块。

## 主要功能

- 账号注册、登录和外部身份登录
- 联系人列表、单聊与群聊、群成员和管理员管理
- 文本与图片消息实时收发、撤回、历史消息查询与搜索
- 在线状态、未读计数、已读回执和设备管理

## 子项目

- Web 客户端使用 React 和 TypeScript，提供聊天界面、会话列表和群管理功能。[flow-talk-web](https://github.com/micro-scaff/flow-talk-web)
- 服务端使用 Go、Gin 和 MySQL，提供 HTTP API、消息存储和 WebSocket 实时投递。[flow-talk-server](https://github.com/micro-scaff/flow-talk-server)

## 项目文档和任务记录

| 材料 | 内容和位置 |
| --- | --- |
| 原始 PRD | 产品目标和最初的功能范围，保存在 [`docs/prd/`](docs/prd/)。 |
| 定稿需求 | 经确认的范围、边界和可验证的验收条件，保存在 [`docs/requirements/`](docs/requirements/README.md)。 |
| 技术方案 | 实现方式、接口、迁移与发布顺序，保存在 [`docs/design/`](docs/design/README.md)，并链接对应需求。 |
| 工单 | 目标、依赖、可改范围及负责的验收项，保存在 `log/runs/<任务 ID>/work-orders/`。 [派工流程](agent-harness/workflows/development.md#派工) |
| 验收 | 实际执行的用例、结果和证据写入 `log/runs/<任务 ID>/docs/verification.md`。可跨任务复用的结论归档到 [`log/reference/`](log/reference/README.md)。 |
| 任务日志 | 基线、阶段、回执、改动和交付摘要保存在 `log/runs/<任务 ID>/`，用于本地追溯和恢复。 [日志和恢复流程](agent-harness/workflows/logging.md) |

前三类文档和 `log/reference/` 随 Git 保存，`log/runs/` 是当前检出目录的本地记录。实施时用相对链接串起需求、方案和工单，验收记录引用对应条件并补上实际证据。
