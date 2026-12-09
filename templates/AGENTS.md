# 我的 Codex 全局说明

## 本机已安装的工具

- 开发工具链：Homebrew、Docker、nvm、Node.js、pnpm、GVM、Go、Java
- 编辑器与协作工具：Trea、Visual Studio Code、ChatGPT、WorkBuddy、Sourcetree
- 浏览器与调试工具：Chrome、Whistle
- 数据库客户端：Navicat、Another Redis Desktop Manager

## 本地开发环境

### MySQL

- Docker 容器：`mysql8`
- 镜像：`mysql:8.4`
- 连接地址：`127.0.0.1:3306`
- 用户：`root`
- 密码：`root`
- 项目未指定数据库时，默认使用 `app_db`。
- 需要新建数据库时，使用当前项目的根目录名作为数据库名。

### Redis

- Docker 容器：`redis`
- 镜像：`redis:7`
- 连接地址：`127.0.0.1:6379`
- 认证：无需密码

### Docker

- 本地开发优先连接现有的 `mysql8` 和 `redis` 容器。
- 已有镜像满足项目要求时，优先复用。仅在项目确实需要时构建镜像。
- 需要构建镜像时，优先使用当前项目的根目录名作为镜像名。项目名不适用时，依次使用 `test-01`、`test-02` 等可用名称。
- 如果项目需要单独的 MySQL 实例或其他版本，先说明原因、拟使用的版本和镜像，以及能否复用本机已有镜像，等我明确确认后再继续。
- 未经我明确确认，不得切换 MySQL 版本、创建新的 MySQL 容器，也不得拉取或构建新的 MySQL 镜像。

## 本机配置与安装权限

- 未经我明确确认，不得修改 macOS 系统设置、用户级配置文件或环境变量，包括 `PATH` 和 `~/.zshrc`。不得在全局安装或升级工具、插件或依赖。项目需要的依赖、插件和工具，只能使用项目级安装方式，并沿用项目已有的包管理器。如果必须改动本机配置或进行全局安装，先说明原因、拟执行的操作和影响范围，等我明确确认后再执行。

## 生成项目 Agent

收到「生成项目 agent」时，从本文件所在的 Codex 全局目录（默认 `~/.codex`）读取 [项目 Agent 生成技能](skills/project-agent-generator/SKILL.md)。每个项目均参考技能内置的 Flow Talk Agent Harness 组织结构，按目标项目的实际情况生成或更新角色、规则与工作流。用户要求先出方案时，按技能的只读流程交付。生成过程中遵循上述本机配置与安装权限。
