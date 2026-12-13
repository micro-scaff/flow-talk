# Flow Talk（流言）

Flow Talk 是一个即时通讯项目，由 Web 客户端和服务端组成，支持浏览器中的实时单聊和群聊。

## 克隆和更新

首次克隆时，使用以下命令自动检出主仓库记录的 Web 和 Server 子模块版本。

```sh
git clone --recurse-submodules https://github.com/micro-scaff/flow-talk.git
```

如果已经普通克隆了主仓库，且尚未初始化子模块，在主仓库目录运行以下命令。

```sh
git submodule update --init --recursive
```

已有工作区可以运行 `./scripts/pull.sh` 更新主仓库与子模块。

## 主要功能

- 账号注册、登录和外部身份登录
- 联系人列表、单聊与群聊、群成员和管理员管理
- 文本与图片消息实时收发、撤回、历史消息查询与搜索
- 在线状态、未读计数、已读回执和设备管理

## 子项目

- Web 客户端使用 React 和 TypeScript，提供聊天界面、会话列表和群管理功能。[flow-talk-web](https://github.com/micro-scaff/flow-talk-web)
- 服务端使用 Go、Gin 和 MySQL，提供 HTTP API、消息存储和 WebSocket 实时投递。[flow-talk-server](https://github.com/micro-scaff/flow-talk-server)
