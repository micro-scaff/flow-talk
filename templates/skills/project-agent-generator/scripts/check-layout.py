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
    "log/reference/README.md",
)
ROLE_SOURCES = Path("agent-harness/agents")
ROLE_CONFIGS = Path(".codex/agents")


def check_layout(project: Path) -> list[str]:
    problems = [
        f"缺少必需文件或路径不指向文件：{relative_path}"
        for relative_path in REQUIRED_FILES
        if not (project / relative_path).is_file()
    ]
    roles = sorted(
        source for source in (project / ROLE_SOURCES).glob("*.md")
        if source.is_file() and source.name.lower() != "readme.md"
    )
    if not roles:
        problems.append(f"缺少 Markdown 角色源：{ROLE_SOURCES.as_posix()}/<role>.md")

    for source in roles:
        config = ROLE_CONFIGS / f"{source.stem}.toml"
        if not (project / config).is_file():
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
