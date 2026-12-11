"""在指定模块中运行目标项目缺少的原生 Go 检查。"""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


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
    packages = set()
    for source in go_sources(module):
        path = Path(source)
        if path.parts[0] == TEST_DIRECTORY and path.name.endswith("_test.go"):
            packages.add(f"./{path.parent.as_posix()}")
    return sorted(packages)


def check_format(module: Path) -> bool:
    sources = go_sources(module)
    passed = True
    for offset in range(0, len(sources), 64):
        # Prefix paths so a filename beginning with a dash isn't parsed as an option.
        paths = [f".{os.sep}{source}" for source in sources[offset : offset + 64]]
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


def check_comments(module: Path) -> bool:
    asset = Path(__file__).resolve().with_name("go-comment-checker.go.txt")
    if not asset.is_file():
        raise FileNotFoundError(f"缺少 Go 注释检查资产：{asset}")

    sources = go_sources(module)
    if not sources:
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
            input=json.dumps(sources),
            text=True,
        ).returncode == 0


def check_tests(module: Path) -> bool:
    packages = ["./...", *mirrored_test_packages(module)]
    has_passed_test = False
    with subprocess.Popen(
        ["go", "test", "-json", "-count=1", *packages],
        cwd=module,
        stdout=subprocess.PIPE,
        text=True,
    ) as process:
        for line in process.stdout:
            event = json.loads(line)
            if event.get("Output"):
                print(event["Output"], end="", flush=True)
            if event.get("Action") == "pass" and event.get("Test"):
                has_passed_test = True
        if process.wait() != 0:
            return False
    if not has_passed_test:
        print("Go 没有执行通过的测试用例。", file=sys.stderr)
    return has_passed_test


def run_check(module: Path, check: str) -> bool:
    if check == "format":
        return check_format(module)
    if check == "comments":
        return check_comments(module)
    if check == "test":
        return check_tests(module)
    if check == "build":
        return subprocess.run(["go", "build", "-o", os.devnull, "./..."], cwd=module).returncode == 0
    packages = ["./...", *mirrored_test_packages(module)]
    return subprocess.run(["go", "vet", *packages], cwd=module).returncode == 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module", action="append", type=Path, help="Go 模块目录，可重复")
    parser.add_argument(
        "--check", action="append", choices=CHECKS, required=True, help="检查项，可重复"
    )
    args = parser.parse_args()
    modules = [path.resolve() for path in (args.module or [Path.cwd()])]
    for module in modules:
        if not (module / "go.mod").is_file():
            parser.error(f"模块目录没有 go.mod：{module}")

    passed = True
    for module in modules:
        for check in args.check:
            print(f"{module} [{check}]", flush=True)
            try:
                if run_check(module, check):
                    continue
            except OSError as error:
                print(error, file=sys.stderr)
            print(f"Go 检查失败：{module} [{check}]", file=sys.stderr)
            passed = False
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
