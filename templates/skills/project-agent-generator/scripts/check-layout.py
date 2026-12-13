"""只读校验目标项目的 Agent Harness 目录结构。"""

import argparse
import sys
from pathlib import Path


REQUIRED_FILES = (
    "AGENTS.md",
    "agent-harness/README.md",
    "agent-harness/rules/project.md",
    "agent-harness/workflows/development.md",
    "agent-harness/workflows/logging.md",
    "agent-harness/scripts/sync-codex.py",
    "agent-harness/scripts/run-log.py",
    "docs/design/README.md",
    "docs/requirements/README.md",
    "log/reference/README.md",
)
ROLE_SOURCES = Path("agent-harness/agents")
ROLE_CONFIGS = Path(".codex/agents")
REQUIRED_ROLE = "tester"


def check_layout(project: Path) -> list[str]:
    """核对固定结构和角色入口，返回需要修正的问题列表。

    Args:
        project: 待检查的项目根目录。

    Returns:
        空列表表示固定结构和角色入口均通过检查。
    """
    problems = [
        f"缺少必需文件或路径不指向文件：{relative_path}"
        for relative_path in REQUIRED_FILES
        if not (project / relative_path).is_file()
    ]
    roles = sorted(
        source for source in (project / ROLE_SOURCES).glob("*.md")
        if source.is_file() and source.name.lower() != "readme.md"
    )
    if not any(source.stem == REQUIRED_ROLE for source in roles):
        tester_source = ROLE_SOURCES / f"{REQUIRED_ROLE}.md"
        problems.append(f"缺少必备测试角色源：{tester_source.as_posix()}")

    # 大小写不敏感的文件系统也应检查磁盘上实际保留的名称。
    config_names = {entry.name for entry in (project / ROLE_CONFIGS).glob("*.toml") if entry.is_file()}
    for source in roles:
        config = ROLE_CONFIGS / f"{source.stem}.toml"
        if config.name not in config_names:
            problems.append(
                f"角色源 {source.relative_to(project).as_posix()} 缺少同名 TOML 文件："
                f"{config.as_posix()}"
            )
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_root", type=Path, help="目标项目根目录")
    project = parser.parse_args().project_root
    if not project.is_dir():
        parser.error(f"项目根目录不存在或路径不是目录：{project}")

    problems = check_layout(project)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1

    print("项目 Agent 目录结构校验通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
