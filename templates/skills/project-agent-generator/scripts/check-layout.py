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
    "docs/requirements/README.md",
    "log/reference/README.md",
)
ROLE_SOURCES = Path("agent-harness/agents")
ROLE_CONFIGS = Path(".codex/agents")
REQUIRED_ROLE = "tester"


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
    if not any(source.stem == REQUIRED_ROLE for source in roles):
        tester_source = ROLE_SOURCES / f"{REQUIRED_ROLE}.md"
        problems.append(f"缺少必备测试角色源：{tester_source.as_posix()}")

    for source in roles:
        config = ROLE_CONFIGS / f"{source.stem}.toml"
        if source.stem == REQUIRED_ROLE:
            # 比较目录中的实际文件名，大小写不敏感的文件系统也要求精确名称。
            exists = any(
                entry.name == config.name and entry.is_file()
                for entry in (project / ROLE_CONFIGS).glob("*.toml")
            )
        else:
            exists = (project / config).is_file()
        if not exists:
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
