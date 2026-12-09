# 日志与恢复验证

验收日期为 2026-12-09。[设计记录](design.md)

## Python 迁移

| 检查 | 实际结果 |
| --- | --- |
| `python3 agent-harness/scripts/sync-codex.py --check` | 从仓库根执行，六个角色、五个技能和一份 Hook 配置与源文件一致。 |
| `python3 -B -m unittest discover -s agent-harness/tests -v` | Python 3.9.6 下通过 8 项检查，覆盖旧入口接管、自定义 Hook、漂移、占位、幂等、三仓基线、账本回放与并发写入。 |
| 旧账本兼容 | 实际用 Python 恢复本次由 Node 开立的任务，并对照迁移前的 `list` 和 `show` 输出。在临时仓库也双向核对 Node、Python 并发写入及恢复。 |
| Hook 启动 | 在临时仓库运行七种配置中的 shell 命令，并核对字段白名单、超长输入、符号链接、缺少 Python 的回退及 Git 子模块定位。真实 Codex 会话的 Hook 信任状态仍需客户端确认。 |
| 派工演练 | 核对单端缺陷修复、缺设计参考的新页面和跨端接口三种路线。实际任务的试行记录随之后的任务积累。 |

## 原有 Node 实现

| 检查 | 实际结果 |
| --- | --- |
| `sync-codex.mjs` 同步和 `--check` | 生成清单，入口与源一致。临时仓库覆盖干净检出、入口漂移和既有 Hook 保留。 |
| 本机 Codex 离线发现 | 找到根规则、五个角色和五套技能。 |
| 七类模拟 Hook 事件 | 生成的命令写入白名单元数据。 |
| 临时仓库内的任务记录与恢复 | 独立进程验证 Short、Standard、三仓基线、工单、改动记录、多候选提示和阻塞恢复。十六次并发写入均保留，退出进程遗留的写锁可回收。 |

真实会话的生命周期日志通过 `/hooks` 审阅并信任项目 Hook 后启用。[Harness 使用说明](../../../agent-harness/README.md)
