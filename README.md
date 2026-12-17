# Flow Talk（流言）

Flow Talk 是一款浏览器即时通讯应用。用户可以注册或通过外部身份登录，发起单聊、管理群组、收发文本和媒体消息，并通过搜索、未读计数和已读回执跟进会话。

## 文档导航

| 想做什么 | 从这里开始 |
| --- | --- |
| 运行项目 | [克隆和更新](#克隆和更新) · [本地启动](#本地启动) |
| 了解现有功能和规划 | [功能规格](docs/spec/README.md) · [更新日志](CHANGELOG.md) · [待办事项](docs/TODO.md) |
| 理解系统或接入接口 | [系统架构](docs/architecture/README.md) · [HTTP 与 WebSocket](docs/api/README.md) |
| 提交改动 | [贡献指南](CONTRIBUTING.md) · [开发约定](docs/CONVENTIONS.md) · [项目规则](docs/RULES.md) · [测试指南](docs/testing/README.md) |
| 查需求和设计依据 | [按事项查需求与方案](docs/spec/README.md#需求与方案) · [原始 PRD v1.0.0](docs/prd/v1.0.0.md) · [原始 PRD v2.0.0](docs/prd/v2.0.0.md) |
| 回看历史全文 | [按功能查找需求、方案与验收记录](docs/spec/README.md#历史全文) |
| 使用 AI 协作 | [项目 Agent 指南](AGENTS.md) · [开发流程](agent-harness/workflows/development.md) |

## 主要功能

- [账号与会话权限](docs/spec/账号与会话权限.md)涵盖联系人、单聊、群成员管理、管理员权限和设备。
- [消息与已读](docs/spec/消息与已读.md)涵盖附件、撤回、历史记录、搜索、回执和断线恢复。

## 子项目

主仓库通过 Git 子模块记录两端的配套提交。克隆后可直接打开各子仓的说明。

| 子项目 | 技术与职责 | 本地说明 |
| --- | --- | --- |
| [flow-talk-web](https://github.com/micro-scaff/flow-talk-web) | React 和 TypeScript，负责登录、会话和聊天界面 | [Web 开发](flow-talk-web/README.md) |
| [flow-talk-server](https://github.com/micro-scaff/flow-talk-server) | Go、Gin 和 MySQL，负责 HTTP、WebSocket 与消息存储 | [服务端配置](flow-talk-server/README.md) |

## 克隆和更新

首次克隆时，使用以下命令自动检出主仓库记录的 Web 和 Server 子模块版本。

```sh
git clone --recurse-submodules https://github.com/micro-scaff/flow-talk.git
cd flow-talk
```

如果克隆时没有使用 `--recurse-submodules`，在主仓库根目录运行以下命令，初始化并检出 Web 和 Server 子模块。

```sh
git submodule update --init --recursive
```

更新已有工作区时，先在主仓库和两个子模块中分别检查并保存本地改动。在主仓库执行 `git pull --ff-only`，再执行上面的子模块更新命令。子模块会检出主仓库记录的提交，可能处于分离的 HEAD 状态。开始开发前查看[贡献指南](CONTRIBUTING.md)。

## 本地启动

准备 [Go 1.26.11 或更高版本](flow-talk-server/go.mod)、MySQL 8、Make 和 [Node.js 22.23.0 或更高版本](flow-talk-web/package.json) 及 npm。单实例开发可以关闭 Redis。以下两个终端都从主仓库根目录开始。

**终端一，启动服务端。** 按[数据库指南](flow-talk-server/docs/数据库/数据库落地执行指南.md)创建本地库、建表并按编号应用迁移。核对 [conf/app.ini](flow-talk-server/conf/app.ini) 中的地址、库名和用户名，在本地环境设置 `FLOW_TALK_MYSQL_PASSWORD` 和 `FLOW_TALK_JWT_SECRET`。如果已设置 `FLOW_TALK_MYSQL_DSN`，确认它指向同一数据库。

```sh
cd flow-talk-server
make run
```

**终端二，启动 Web。** [Vite 开发代理](flow-talk-web/vite.config.ts)将 `/api` 下的 HTTP 和 WebSocket 请求转发到 `127.0.0.1:8080`。如果服务端使用其他地址，请一并核对代理目标。

```sh
cd flow-talk-web
npm ci
npm run dev
```

打开终端显示的本地地址。新用户在 `/register` 注册后直接进入工作台，已有账号从 `/login` 登录。用普通窗口和隐私窗口分别登录两个账号，从联系人列表发起单聊。双方都能看到同一条新消息即可确认基础收发正常。断线后的恢复流程见[跨端验收](docs/testing/跨端验收.md)。

## 项目文档和任务记录

每个事项的需求、验收条件与技术方案写在同一页。查阅已归档材料时，可从[历史索引](docs/spec/README.md#历史全文)直接打开原文及验收结论。

可复用的维护经验见 [`log/reference/`](log/reference/README.md)。每次任务的[工单](agent-harness/workflows/development.md#派工)、实测证据和[恢复记录](agent-harness/workflows/logging.md)保存在本地 `log/runs/<任务 ID>/`。
