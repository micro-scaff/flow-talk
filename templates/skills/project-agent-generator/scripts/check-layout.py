"""只读校验目标项目的 Agent Harness 目录结构。"""

import argparse
import re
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
LEGACY_INDEXES = ("docs/requirements/README.md", "docs/design/README.md")
ITEM_INDEXES = ("docs/spec/README.md", "docs/SPEC/README.md")
HTML_BLOCK = re.compile(
    r" {0,3}</?(?:address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup|"
    r"dd|details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|footer|form|frame|frameset|h[1-6]|"
    r"head|header|hr|html|iframe|legend|li|link|main|menu|menuitem|nav|noframes|ol|optgroup|option|"
    r"p|param|search|section|summary|table|tbody|td|tfoot|th|thead|title|tr|track|ul)(?:\s|/?>|$)",
    re.IGNORECASE,
)
ROLE_SOURCES = Path("agent-harness/agents")
ROLE_CONFIGS = Path(".codex/agents")
REQUIRED_ROLE = "tester"


def has_item_index(project: Path, relative: str) -> bool:
    """逐层核对磁盘名称，避免大小写不敏感的系统把 Spec 或 readme.md 当成约定路径。"""
    path = project
    for name in Path(relative).parts:
        if not any(entry.name == name for entry in path.glob("*")):
            return False
        path /= name
    return has_item_section(path)


def has_item_section(index: Path) -> bool:
    """识别事项索引的二级标题，跳过代码示例、HTML 块和注释。"""
    if not index.is_file():
        return False
    try:
        lines = index.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError):
        return False

    fence = ""
    html_end = ""
    html_block = False
    for line in lines:
        marker = re.fullmatch(r" {0,3}(`{3,}|~{3,})(.*)", line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            continue
        # 普通 HTML 块在空行结束，注释和原始文本元素则等待结束标记。
        if not line.strip():
            html_block = False
            continue
        if html_end:
            if html_end in line.lower():
                html_end = ""
            continue
        if html_block:
            continue
        if marker:
            fence = marker[1]
        elif html := re.match(r" {0,3}(?:<!--|<(pre|script|style|textarea)\b)", line.lower()):
            end = f"</{html[1]}>" if html[1] else "-->"
            if end not in line.lower():
                html_end = end
        elif HTML_BLOCK.match(line):
            html_block = True
        elif re.fullmatch(r" {0,3}##[ \t]+需求与方案(?:[ \t]+#+)?[ \t]*", line):
            return True
    return False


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
    missing = [path for path in LEGACY_INDEXES if not (project / path).is_file()]
    if missing and not any(has_item_index(project, path) for path in ITEM_INDEXES):
        problems.append(
            f"请核对归档入口。按事项归档需在 {' 或 '.join(ITEM_INDEXES)} 设置二级标题「## 需求与方案」。"
            f"沿用旧布局时缺少文件：{'、'.join(missing)}"
        )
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
