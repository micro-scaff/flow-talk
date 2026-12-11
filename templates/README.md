# 项目 Agent 模板

更新目标项目时，使用同一版本的完整 `skills/project-agent-generator/` 目录，包括 `releases.json`、`scripts/`、`references/` 和 `assets/`。同步脚本使用 macOS 或 Linux 上的 Python 3.9 及以上版本。可使用已安装的技能，或通过模板目录中的脚本直接预览。项目锁随目标项目提交，记录上次验证通过的模板版本。

```sh
python3 -B templates/skills/project-agent-generator/scripts/sync-template.py preview /path/to/project
```

## 发布新版本

1. 在 [`releases.json`](skills/project-agent-generator/releases.json) 末尾追加高于当前版本的 `MAJOR.MINOR.PATCH` 发布项。已发布的版本和变更条目按发布时的内容保留。逐项记录目标项目需要同步的变更；仅维护生成工具时可使用空的 `changes`。
2. 可直接分发的文件用 `asset` 条目记录源路径、目标路径和 SHA-256。需要结合项目内容合并的规则或工作流用 `instruction` 条目，写清具体变更、适用条件和验收。沿用同一能力的 ID。受管资产改路径时，登记旧 ID 的删除和新 ID 的新增。跳过中间版本的项目会按顺序读取待应用的说明，并核对每个资产的最终状态。
3. 内容修改完成后，运行下列第一条命令，将输出填入新版本的 `contentSha256`。第二条命令校验当前技能内容、版本清单和可复制资产。将技能改动和发布项放进同一次提交。

```sh
python3 -B templates/skills/project-agent-generator/scripts/sync-template.py check-release --print-digest
python3 -B templates/skills/project-agent-generator/scripts/sync-template.py check-release
```

同步方法和决定文件的格式见[生成技能](skills/project-agent-generator/SKILL.md#匹配模板版本并同步)。
