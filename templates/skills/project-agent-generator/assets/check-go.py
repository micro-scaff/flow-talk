"""在指定模块中运行目标项目缺少的原生 Go 检查。"""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Optional


CHECKS = ("format", "comments", "test", "vet", "build")
TEST_DIRECTORY = "__test__"


def raise_walk_error(error: OSError) -> None:
    raise error


def go_sources(module: Path) -> list[str]:
    sources = []
    for root, directories, filenames in os.walk(module, onerror=raise_walk_error):
        folder = Path(root)
        directories[:] = sorted(
            name
            for name in directories
            if name not in {"testdata", "vendor"}
            and (not name.startswith((".", "_")) or (folder == module and name == TEST_DIRECTORY))
            and not (folder / name / "go.mod").exists()
        )
        for name in sorted(filenames):
            path = folder / name
            if (
                path.suffix == ".go"
                and not name.startswith((".", "_"))
                and not path.is_symlink()
                and path.is_file()
            ):
                sources.append(str(path.relative_to(module)))
    return sources


def mirrored_test_packages(module: Path) -> list[str]:
    """列出当前 Go 构建条件下需要显式检查的镜像测试包。

    @param module Go 模块根目录。
    @returns 交给原生 test 和 vet 的包路径。
    """
    packages = set()
    for source in go_sources(module):
        path = Path(source)
        if path.parts[0] == TEST_DIRECTORY and path.name.endswith("_test.go"):
            packages.add(f"./{path.parent.as_posix()}")
    if not packages:
        return []

    # 使用与 test 和 vet 一致的构建环境，只排除 Go 明确判为不适用的包。
    result = subprocess.run(
        ["go", "list", "-e", "-find", "-json", *sorted(packages)],
        cwd=module,
        stdout=subprocess.PIPE,
        text=True,
        check=True,
    )
    decoder = json.JSONDecoder()
    remaining = result.stdout.lstrip()
    candidates = {str(module / package): package for package in packages}
    while remaining:
        package, offset = decoder.raw_decode(remaining)
        remaining = remaining[offset:].lstrip()
        message = (package.get("Error") or {}).get("Err", "")
        active_sources = any(package.get(field) for field in (
            "GoFiles", "CgoFiles", "TestGoFiles", "XTestGoFiles", "InvalidGoFiles",
        ))
        if (not active_sources and package.get("IgnoredGoFiles")
                and message.startswith("build constraints exclude all Go files in ")):
            candidate = candidates.get(package.get("Dir"))
            if candidate is not None:
                packages.discard(candidate)
    return sorted(packages)


def selected_go_sources(module: Path, files: list[Path]) -> list[str]:
    """验证显式选中的普通 Go 文件属于当前模块。

    @param module Go 模块根目录。
    @param files 需要检查的模块相对文件路径。
    @returns 保留指定顺序且去重的模块相对路径。
    """
    sources = []
    for file in files:
        path = module / file
        if (file.is_absolute() or ".." in file.parts or file.suffix != ".go"
                or path.resolve() != path or not path.is_file()):
            raise ValueError(f"--file 需要模块内的普通 Go 源文件相对路径：{file}")
        for parent in path.parents:
            if parent == module:
                break
            if (parent / "go.mod").exists():
                raise ValueError(f"--file 属于其他 Go 模块：{file}")
        sources.append(str(file))
    return list(dict.fromkeys(sources))


def check_format(module: Path, files: list[str]) -> bool:
    """检查指定 Go 文件是否符合 gofmt 输出。

    @param module Go 模块根目录。
    @param files 需要检查的模块相对文件路径。
    @returns 文件格式符合要求时为 True。
    """
    passed = True
    for offset in range(0, len(files), 64):
        # Prefix paths so a filename beginning with a dash isn't parsed as an option.
        paths = [f".{os.sep}{source}" for source in files[offset : offset + 64]]
        result = subprocess.run(
            ["gofmt", "-l", *paths],
            cwd=module,
            stdout=subprocess.PIPE,
            text=True,
        )
        if result.stdout:
            print(result.stdout, end="", flush=True)
        if result.returncode or result.stdout:
            passed = False
    return passed


def check_comments(module: Path, files: list[str]) -> bool:
    """在宿主机上运行 Go 注释检查器。

    @param module Go 模块根目录。
    @param files 需要检查的模块相对文件路径。
    @returns 所有文件的注释检查通过时为 True。
    """
    asset = Path(__file__).resolve().with_name("go-comment-checker.go.txt")
    if not asset.is_file():
        raise FileNotFoundError(f"缺少 Go 注释检查资产：{asset}")

    if not files:
        return True

    # The temporary checker depends only on the installed toolchain's standard library.
    # Project cross-compilation and module settings apply to tests and builds, not this helper.
    environment = {
        **os.environ,
        "GOENV": "off",
        "GOFLAGS": "",
        "GO111MODULE": "off",
        "GOWORK": "off",
        "GOTOOLCHAIN": "local",
    }
    environment.pop("GOOS", None)
    environment.pop("GOARCH", None)
    with tempfile.TemporaryDirectory(prefix="agent-go-comments-") as temporary:
        checker = Path(temporary) / "go-comment-checker.go"
        shutil.copyfile(asset, checker)
        return subprocess.run(
            ["go", "run", str(checker)],
            cwd=module,
            env=environment,
            input=json.dumps(files),
            text=True,
        ).returncode == 0


def check_tests(module: Path) -> bool:
    """按包和测试实例核对 Go 的真实通过用例。

    @param module Go 模块根目录。
    @returns 原生命令成功且至少有一个实际用例通过时为 True。
    """
    packages = ["./...", *mirrored_test_packages(module)]
    active: dict[str, dict[str, bool]] = {}
    passed_packages = set()
    unmatched_packages = set()
    with subprocess.Popen(
        ["go", "test", "-json", "-count=1", *packages],
        cwd=module,
        stdout=subprocess.PIPE,
        text=True,
    ) as process:
        for line in process.stdout:
            event = json.loads(line)
            package = event.get("Package")
            action = event.get("Action")
            name = event.get("Test")
            output = event.get("Output")
            if output:
                print(output, end="", flush=True)
            if not package:
                continue
            if not name:
                # 被筛选掉的子测试可能只产生父级 pass，零匹配告警随后才出现。
                if action == "output" and output and output.strip() == "testing: warning: no tests to run":
                    unmatched_packages.add(package)
                continue
            tests = active.setdefault(package, {})
            if action == "run":
                tests[name] = False
                # 子测试名本身也可含斜线。只标记当前存在的祖先实例。
                parent, _, _ = name.rpartition("/")
                while parent:
                    if parent in tests:
                        tests[parent] = True
                    parent, _, _ = parent.rpartition("/")
            elif action in ("pass", "fail", "skip"):
                has_children = tests.pop(name, None)
                if action == "pass" and has_children is False:
                    passed_packages.add(package)
        if process.wait() != 0:
            return False
    has_passed_test = bool(passed_packages - unmatched_packages)
    if not has_passed_test:
        print("Go 没有执行通过的测试用例。", file=sys.stderr)
    return has_passed_test


def run_check(module: Path, check: str, files: Optional[list[str]]) -> bool:
    """运行选定的模块检查，按需限制格式和注释检查的文件范围。

    @param module Go 模块根目录。
    @param check 要运行的检查名称。
    @param files 显式文件路径。为 None 时使用模块默认范围。
    @returns 检查通过时为 True。
    """
    if check == "format":
        return check_format(module, go_sources(module) if files is None else files)
    if check == "comments":
        return check_comments(module, go_sources(module) if files is None else files)
    if check == "test":
        return check_tests(module)
    if check == "build":
        return subprocess.run(["go", "build", "-o", os.devnull, "./..."], cwd=module).returncode == 0
    packages = ["./...", *mirrored_test_packages(module)]
    return subprocess.run(["go", "vet", *packages], cwd=module).returncode == 0


def main() -> int:
    """解析检查请求并汇总结果。

    @returns 检查通过时为 0，检查失败时为 1。
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module", action="append", type=Path, help="Go 模块目录，可重复")
    parser.add_argument(
        "--file", action="append", type=Path, help="只限制 format 和 comments 的模块相对文件，可重复"
    )
    parser.add_argument(
        "--check", action="append", choices=CHECKS, required=True, help="检查项，可重复"
    )
    args = parser.parse_args()
    modules = [path.resolve() for path in (args.module or [Path.cwd()])]
    for module in modules:
        if not (module / "go.mod").is_file():
            parser.error(f"模块目录没有 go.mod：{module}")

    files = None
    if args.file:
        if len(modules) != 1:
            parser.error("--file 只支持一个 Go 模块")
        try:
            files = selected_go_sources(modules[0], args.file)
        except (OSError, RuntimeError, ValueError) as error:
            parser.error(str(error))

    passed = True
    for module in modules:
        for check in args.check:
            print(f"{module} [{check}]", flush=True)
            try:
                if run_check(module, check, files):
                    continue
            except (OSError, subprocess.SubprocessError, ValueError) as error:
                print(error, file=sys.stderr)
            print(f"Go 检查失败：{module} [{check}]", file=sys.stderr)
            passed = False
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
