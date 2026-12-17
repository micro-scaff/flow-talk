# 项目 Agent 模板

## 生成或更新目标项目

在目标项目的 Codex 会话中输入「生成项目 agent」或「更新项目 agent」。首次生成由技能按真实项目编写角色、规则、同步脚本和工作流。更新已有项目时，先读取项目锁并增量合并适用条目。只需要评审方案时，在同一句话中补充「先出方案」。 [生成技能](skills/project-agent-generator/SKILL.md)

使用同一发布版本的完整 `project-agent-generator/` 目录，包括 `SKILL.md`、`releases.json`、`scripts/`、`references/` 和 `assets/`。可使用已安装的技能或本地模板检出。从已授权的上游获取时，选定同一发布标记或提交，再校验完整包。同步脚本使用 macOS 或 Linux 上的 Python 3.9 及以上版本。

将下例中的两个路径换成实际的绝对路径。命令可从任意目录运行。

```sh
skill_dir=/absolute/path/to/project-agent-generator
project_root=/absolute/path/to/project
python3 -B "$skill_dir/scripts/sync-template.py" check-release
python3 -B "$skill_dir/scripts/sync-template.py" preview "$project_root"
```

根据预览结果合并适用的 `instruction`，通过 `apply` 同步受管资产。完成实际检查后再 `record`，以目标项目已有或已生成的 `agent-harness/scripts/sync-codex.py` 同步 Codex 入口、校验结构并登记版本。项目锁随目标项目提交，记录上次验证通过的模板版本。 [同步步骤和决定文件](skills/project-agent-generator/SKILL.md#匹配模板版本并同步)

新项目的 `docs/README.md` 只包含标题和一个纯文本 `tree` 代码块，列出 `docs/` 下的一级目录和直属文件，简注各自用途。升级时按[文档目录树](skills/project-agent-generator/references/flow-talk.md#文档目录树)增量合并，保留项目已有说明。

新项目在 `docs/` 下使用小写目录名，文件名保持原样。在 [事项索引](skills/project-agent-generator/references/requirements.md) `docs/spec/README.md` 的 `## 需求与方案` 下链接各事项页。旧项目可沿用 `docs/SPEC/README.md`，或保留完整的 `docs/requirements/README.md` 和 `docs/design/README.md`。仅有普通规格说明时，登记仍会提示缺少的归档入口。

历史资料按功能归档，默认路径为 `docs/archive/yyyyMMddHHmmss-功能名称.md`，前缀取项目时区的首次定稿时间。每页保留该功能的需求、方案和验收结论全文。模板升级保留在用事项、既有文件名、索引和定制内容。若旧资料仅剩摘要，先报告缺口，获准后按[历史文档归并](skills/project-agent-generator/references/flow-talk.md#历史文档归并)恢复全文。

## 发布新版本

1. 在 [`releases.json`](skills/project-agent-generator/releases.json) 末尾追加高于当前版本的 `MAJOR.MINOR.PATCH` 发布项。已发布的版本和变更条目按发布时的内容保留。逐项记录目标项目需要同步的变更；仅维护生成工具时可使用空的 `changes`。
2. 可直接分发的文件用 `asset` 条目记录源路径、目标路径和 SHA-256。需要结合项目内容合并的规则或工作流用 `instruction` 条目，写清变更、适用条件和验收。受管资产改到无重叠的新路径时，登记旧 ID 的删除和新 ID 的新增。路径重叠按全部发布历史核对。旧文件路径是新路径的上层目录，或新文件占据旧路径的上层目录时，使用无重叠的资产路径，或以逐项验收的 `instruction` 在目标项目安排迁移。迁移前核对该路径的实际占用和文件归属。
3. 在 Flow Talk 仓库根运行下列命令。将第一条命令输出填入新版本的 `contentSha256`。第二条命令使用已发布提交或标记中提取的清单作为基线，确认历史条目均原样保留、新版本只在末尾追加，同时校验当前包与受管资产。将技能改动和发布项放进同一次提交。

```sh
python3 -B templates/skills/project-agent-generator/scripts/sync-template.py check-release --print-digest
python3 -B templates/skills/project-agent-generator/scripts/sync-template.py check-release --against /absolute/path/to/published-releases.json
```

仓库的模板检查工作流以 PR 目标基线或主分支更新前的提交核对历史。需要核对特定发布时，另从对应已发布提交提取基线后运行相同命令。 [模板检查工作流](../.github/workflows/template-checks.yml)
