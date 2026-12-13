"""比较项目与已发布的 Agent 模板，应用受管资产并记录验收版本。"""

import argparse
import fcntl
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Iterator, Optional


SKILL = Path(__file__).resolve().parents[1]
TEMPLATE_ID = "project-agent-generator"
LOCK_PATH = "agent-harness/template-lock.json"
ASSET_WRITES = {"add", "update", "remove"}
VERSION = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")


class SyncError(Exception):
    """同步前提未满足。"""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_mode(path: Path) -> Optional[int]:
    try:
        return path.lstat().st_mode
    except FileNotFoundError:
        return None


def safe_path(root: Path, relative: str, directory: bool = False) -> Path:
    """逐级检查路径，拒绝符号链接和与预期类型不一致的占位。"""
    current = root
    parts = relative.split("/")
    for index, part in enumerate(parts):
        current /= part
        mode = file_mode(current)
        expected = stat.S_ISDIR if directory or index < len(parts) - 1 else stat.S_ISREG
        if mode is not None and not expected(mode):
            raise SyncError(f"路径包含符号链接或类型不符：{current}")
    return current


def read_optional(root: Path, relative: str) -> Optional[bytes]:
    path = safe_path(root, relative)
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def relative_path(value: object, label: str, *, directory: bool = False) -> str:
    if isinstance(value, str) and directory and value.endswith("/"):
        value = value[:-1]
    if (
        not isinstance(value, str)
        or any(part in {"", ".", ".."} for part in value.split("/"))
        or any(character in "\\:" or ord(character) < 32 for character in value)
    ):
        raise SyncError(f"{label} 必须使用安全的相对路径：{value!r}")
    return value


def sha256_value(value: object, label: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise SyncError(f"{label} 需要小写 SHA-256 摘要")
    return value


def version_tuple(value: object) -> tuple[int, ...]:
    if not isinstance(value, str) or not VERSION.fullmatch(value):
        raise SyncError(f"模板版本必须是三段数字：{value!r}")
    return tuple(int(part) for part in value.split("."))


def unique_json_fields(fields: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in fields:
        if key in result:
            raise SyncError(f"JSON 字段重复：{key}")
        result[key] = value
    return result


def reject_json_constant(value: str) -> None:
    raise SyncError(f"非法 JSON 常量：{value}")


def parse_json(data: bytes, label: str) -> dict:
    try:
        result = json.loads(data, object_pairs_hook=unique_json_fields, parse_constant=reject_json_constant)
    except (ValueError, RecursionError, SyncError) as error:
        raise SyncError(f"{label} JSON 格式无效：{error}") from error
    if not isinstance(result, dict):
        raise SyncError(f"{label} 需要 JSON 对象")
    return result


def validate_header(data: dict, label: str) -> None:
    if type(data.get("schemaVersion")) is not int or data["schemaVersion"] != 1:
        raise SyncError(f"{label} 的 schemaVersion 必须为 1")
    if data.get("templateId") != TEMPLATE_ID:
        raise SyncError(f"{label} 的 templateId 必须为 {TEMPLATE_ID}")


def content_digest() -> str:
    """用排序后的相对路径与文件摘要生成跨环境一致的发布指纹。"""
    description = safe_path(SKILL, "SKILL.md")
    files = {"SKILL.md": digest(description.read_bytes())}
    for section in ("assets", "references", "scripts"):
        start = safe_path(SKILL, section, directory=True)
        if not start.exists():
            continue
        for directory, subdirectories, names in os.walk(start, onerror=raise_walk_error):
            subdirectories[:] = [name for name in subdirectories if name != "__pycache__"]
            parent = Path(directory)
            for name in subdirectories:
                relative = (parent / name).relative_to(SKILL).as_posix()
                safe_path(SKILL, relative, directory=True)
            for name in names:
                if name == ".DS_Store" or name.endswith((".pyc", ".pyo")):
                    continue
                relative = (parent / name).relative_to(SKILL).as_posix()
                files[relative] = digest(safe_path(SKILL, relative).read_bytes())
    serialized = json.dumps(sorted(files.items()), ensure_ascii=False, separators=(",", ":"))
    return digest(serialized.encode("utf-8"))


def raise_walk_error(error: OSError) -> None:
    raise error


@dataclass(frozen=True)
class Change:
    version: str
    fields: dict

    @property
    def key(self) -> str:
        return f"{self.version}:{self.fields['id']}"

    @property
    def asset(self) -> bool:
        return self.fields["kind"] == "asset"

    @property
    def conditional(self) -> bool:
        return "when" in self.fields

    @property
    def path(self) -> str:
        return self.fields["path"]


@dataclass
class Releases:
    versions: list[str]
    changes: dict[str, Change]
    latest_assets: dict[str, Change]
    asset_history: dict[str, list[Change]]
    payloads: dict[str, bytes]

    def known_asset(
        self, identifier: str, path: str, sha256: str, through: str, *, after: Optional[str] = None,
    ) -> bool:
        lower = version_tuple(after) if after is not None else (0, 0, 0)
        upper = version_tuple(through)
        return any(
            change.path == path
            and change.fields.get("sha256") == sha256
            and lower < version_tuple(change.version) <= upper
            for change in self.asset_history.get(identifier, ())
        )


def validate_change(fields: object, version: str) -> Change:
    if not isinstance(fields, dict):
        raise SyncError(f"发布 {version} 的变更需要 JSON 对象")
    identifier = fields.get("id")
    if not isinstance(identifier, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", identifier):
        raise SyncError(f"发布 {version} 的变更 ID 无效：{identifier!r}")
    change = Change(version, fields)
    if fields.get("kind") not in ("instruction", "asset") or fields.get("operation") not in ("add", "update", "remove"):
        raise SyncError(f"{change.key} 的 kind 或 operation 无效")
    relative_path(fields.get("path"), change.key, directory=not change.asset)
    text_fields = ("instruction", "verification", "when") if change.conditional else ("instruction", "verification")
    for key in text_fields:
        value = fields.get(key)
        if not isinstance(value, str) or not value.strip():
            raise SyncError(f"{change.key} 需要非空 {key}")

    if change.asset:
        if change.path.split("/")[0].casefold() == ".git" or (
            change.path.casefold() == LOCK_PATH
            or change.path.casefold().startswith(f"{LOCK_PATH}/")
            or LOCK_PATH.startswith(f"{change.path.casefold()}/")
        ):
            raise SyncError(f"{change.key} 的资产路径与项目元数据冲突：{change.path}")
        if fields["operation"] == "remove":
            if "source" in fields or "sha256" in fields:
                raise SyncError(f"{change.key} 的删除项不能提供 source 或 sha256")
        else:
            source = relative_path(fields.get("source"), f"{change.key} source")
            if not source.startswith("assets/"):
                raise SyncError(f"{change.key} 的 source 必须位于 assets/ 下")
            sha256_value(fields.get("sha256"), change.key)
    return change


def read_release_history(path: Path) -> tuple[Releases, list[dict]]:
    """读取并校验已发布的版本及变更记录。

    Args:
        path: 当前发布清单或历史对照清单所在路径。

    Returns:
        发布索引和完整发布对象列表，供资源校验及历史对照使用。
    """
    label = str(path)
    manifest = parse_json(path.read_bytes(), label)
    validate_header(manifest, label)
    history = manifest.get("releases")
    if not isinstance(history, list) or not history:
        raise SyncError(f"{label} 需要非空 releases 列表")
    releases = Releases([], {}, {}, {}, {})
    kinds, paths = {}, {}
    previous = (0, 0, 0)
    for release in history:
        if not isinstance(release, dict):
            raise SyncError("每个模板发布需要 JSON 对象")
        version = release.get("version")
        number = version_tuple(version)
        if (not releases.versions and number != (1, 0, 0)) or number <= previous:
            raise SyncError(f"首版必须为 1.0.0，后续版本必须递增：{version}")
        previous = number
        releases.versions.append(version)
        sha256_value(release.get("contentSha256"), version)
        if not isinstance(release.get("changes"), list):
            raise SyncError(f"发布 {version} 的 changes 需要列表")
        for fields in release["changes"]:
            change = validate_change(fields, version)
            identifier = fields["id"]
            if change.key in releases.changes:
                raise SyncError(f"发布中存在重复变更：{change.key}")
            if kinds.setdefault(identifier, fields["kind"]) != fields["kind"]:
                raise SyncError(f"变更 ID {identifier} 不能更改 kind")
            releases.changes[change.key] = change
            if change.asset:
                older_changes = releases.asset_history.setdefault(identifier, [])
                if older_changes and older_changes[-1].path != change.path:
                    raise SyncError(f"资产 {identifier} 不能更改路径，请删除原资产并使用新 ID")
                owner = paths.setdefault(change.path.casefold(), identifier)
                if owner != identifier:
                    raise SyncError(f"资产 {owner} 和 {identifier} 的目标路径重复：{change.path}")
                older_changes.append(change)
                releases.latest_assets[identifier] = change

    validate_asset_paths(paths)
    return releases, history


def verify_release_prefix(history: list[dict], baseline: Path) -> None:
    """核对当前清单是否按原顺序完整保留对照清单中的发布记录。

    Args:
        history: 当前包中已校验的完整发布对象列表。
        baseline: 包含已发布历史的对照清单路径。
    """
    _, previous_history = read_release_history(baseline)
    for index, previous_release in enumerate(previous_history):
        version = previous_release["version"]
        if index >= len(history):
            raise SyncError(f"当前清单缺少已发布版本 {version}（对照清单：{baseline}）")
        # 以 JSON 表示比较完整对象，忽略空白和键顺序，同时区分布尔值与数字。
        if json.dumps(previous_release, sort_keys=True) != json.dumps(history[index], sort_keys=True):
            raise SyncError(f"当前清单与已发布版本 {version} 的记录不一致（对照清单：{baseline}）")


def load_releases(baseline: Optional[Path] = None) -> Releases:
    """校验当前技能包的发布记录、包摘要及可复制资产。

    Args:
        baseline: 可选的已发布历史对照清单，仅核对其记录。

    Returns:
        已核对的发布索引及当前包内的受管资产内容。
    """
    releases, history = read_release_history(safe_path(SKILL, "releases.json"))
    if baseline is not None:
        verify_release_prefix(history, baseline)
    version = releases.versions[-1]
    if content_digest() != history[-1]["contentSha256"]:
        raise SyncError(f"模板内容与版本 {version} 的发布摘要不一致，请更新完整的模板发布包")
    for identifier, change in releases.latest_assets.items():
        if change.fields["operation"] != "remove":
            payload = safe_path(SKILL, change.fields["source"]).read_bytes()
            if digest(payload) != change.fields["sha256"]:
                raise SyncError(f"资产 {change.key} 的源文件摘要不匹配：{change.fields['source']}")
            releases.payloads[identifier] = payload
    return releases


def validate_asset_paths(paths: dict[str, str]) -> None:
    for path in paths:
        parts = path.split("/")
        for end in range(1, len(parts)):
            ancestor = "/".join(parts[:end])
            if ancestor in paths:
                raise SyncError(f"资产目标路径重叠：{ancestor} 和 {path}")


def load_lock(data: Optional[bytes], releases: Releases) -> dict:
    if data is None:
        return {"version": None, "applied": [], "assets": {}}
    lock = parse_json(data, LOCK_PATH)
    validate_header(lock, LOCK_PATH)
    version = lock.get("version")
    if version_tuple(version) > version_tuple(releases.versions[-1]):
        raise SyncError(f"项目已同步 {version}，请更新已安装的模板，不能将项目降级")
    if version not in releases.versions:
        raise SyncError(f"发布历史缺少项目已同步的版本：{version}")
    if not isinstance(lock.get("applied"), list) or not isinstance(lock.get("assets"), dict):
        raise SyncError(f"{LOCK_PATH} 中的 applied 或 assets 格式无效")
    seen = set()
    for key in lock["applied"]:
        change = releases.changes.get(key) if isinstance(key, str) else None
        if change is None or change.asset or version_tuple(change.version) > version_tuple(version) or key in seen:
            raise SyncError(f"{LOCK_PATH} 包含无效的已应用变更：{key!r}")
        seen.add(key)
    for identifier, entry in lock["assets"].items():
        if not isinstance(entry, dict):
            raise SyncError(f"{LOCK_PATH} 中的资产 {identifier} 格式无效")
        path = relative_path(entry.get("path"), identifier)
        sha256 = sha256_value(entry.get("sha256"), identifier)
        if not releases.known_asset(identifier, path, sha256, version):
            raise SyncError(f"{LOCK_PATH} 中的资产 {identifier} 缺少已发布的基线")
    return lock


def load_decisions(path: Optional[Path], releases: Releases) -> dict:
    if path is None:
        return {}
    decisions = parse_json(path.read_bytes(), str(path))
    for key, decision in decisions.items():
        change = releases.changes.get(key)
        if change is None:
            raise SyncError(f"决策对应的变更不存在：{key}")
        if change.asset:
            allowed = ("applicable", "not-applicable") if change.conditional else ()
        else:
            allowed = ("satisfied", "not-applicable") if change.conditional else ("satisfied",)
        if decision not in allowed:
            raise SyncError(f"{key} 的决策无效：{decision!r}")
    return decisions


@dataclass(frozen=True)
class PlannedChange:
    change: Change
    status: str
    observed: Optional[str] = None
    reason: Optional[str] = None

    def as_json(self) -> dict:
        result = {**self.change.fields, "key": self.change.key, "status": self.status}
        if self.reason is not None:
            result["reason"] = self.reason
        return result


def plan_asset(project: Path, change: Change, releases: Releases, lock: dict, decision: Optional[str]) -> PlannedChange:
    """比较项目资产、登记基线和发布历史，规划安全的资产变更。

    Args:
        project: 目标项目根目录。
        change: 当前发布要求应用的资产变更。
        releases: 当前包中已验证的发布索引及资产历史。
        lock: 本项目已登记的模板状态和资产基线。
        decision: 条件资产的适用决定，未提供时为 None。

    Returns:
        资产的计划状态，以及写入前用于重新比较的观察摘要。
    """
    identifier = change.fields["id"]
    baseline = lock["assets"].get(identifier)
    if decision == "not-applicable":
        return PlannedChange(change, "not-applicable")
    if change.conditional and decision is None and baseline is None:
        return PlannedChange(change, "review")
    try:
        current_bytes = read_optional(project, change.path)
    except SyncError as error:
        return PlannedChange(change, "conflict", reason=str(error))
    current = digest(current_bytes) if current_bytes is not None else None
    action = change.fields["operation"]
    baseline_digest = baseline["sha256"] if baseline is not None else None

    if action == "remove":
        if current is None:
            return PlannedChange(change, "satisfied")
        # 项目锁证明该资产归属，锁后已发布的内容可来自一次尚未登记的升级。
        if baseline is not None and baseline["path"] == change.path and (
            current == baseline_digest
            or releases.known_asset(identifier, change.path, current, change.version, after=lock["version"])
        ):
            return PlannedChange(change, "remove", current)
    else:
        if current == change.fields["sha256"]:
            return PlannedChange(change, "satisfied", current)
        if current is None and baseline is None:
            return PlannedChange(change, "add")
        if current is not None and (
            current == baseline_digest
            # 若上次升级已写资产但没来得及提交项目锁，也可直接补齐更新的发布。
            or releases.known_asset(identifier, change.path, current, change.version, after=lock["version"])
        ):
            return PlannedChange(change, "update", current)
    return PlannedChange(change, "conflict", current, "项目内容与可验证的模板基线不一致")


def plan(project: Path, releases: Releases, lock: dict, decisions: dict) -> list[PlannedChange]:
    applied = set(lock["applied"])
    pending = []
    for change in releases.changes.values():
        decision = decisions.get(change.key)
        if change.asset:
            if change is releases.latest_assets[change.fields["id"]]:
                pending.append(plan_asset(project, change, releases, lock, decision))
        elif change.key not in applied:
            pending.append(PlannedChange(change, decision or "review"))
    return pending


def require_ready(pending: list[PlannedChange], *, recording: bool) -> None:
    blocked = {"review", "conflict"}
    if recording:
        blocked.update(ASSET_WRITES)
    unfinished = [
        f"{item.change.key} {item.status} {item.change.path} {item.reason or ''}".rstrip()
        for item in pending if item.status in blocked
    ]
    if unfinished:
        raise SyncError("模板同步还有待处理项目：\n" + "\n".join(unfinished))


def write_atomic(destination: Path, data: bytes) -> None:
    with TemporaryDirectory(prefix=".template-sync-", dir=destination.parent) as scratch:
        staged = Path(scratch) / "output"
        staged.write_bytes(data)
        mode = file_mode(destination)
        if mode is not None and stat.S_ISREG(mode):
            staged.chmod(stat.S_IMODE(mode))
        os.replace(staged, destination)


@contextmanager
def project_write_lock(project: Path) -> Iterator[None]:
    """让同一个项目中的模板写操作互斥，不创建临时锁文件。"""
    descriptor = os.open(project, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield
    finally:
        os.close(descriptor)


def apply_assets(project: Path, releases: Releases, pending: list[PlannedChange]) -> None:
    for item in pending:
        if item.status not in ASSET_WRITES:
            continue
        change = item.change
        current = read_optional(project, change.path)
        if (digest(current) if current is not None else None) != item.observed:
            raise SyncError(f"项目文件在同步期间发生变化，请重新预览：{change.path}")
        destination = safe_path(project, change.path)
        if item.status == "remove":
            destination.unlink()
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            write_atomic(safe_path(project, change.path), releases.payloads[change.fields["id"]])


def verify_project(project: Path) -> None:
    # 项目内的同步器会写入这些目录。目录内仍可有正常受管的技能链接。
    for relative in (".codex/agents", ".agents/skills", "log/compile"):
        safe_path(project, relative, directory=True)
    sync = safe_path(project, "agent-harness/scripts/sync-codex.py")
    layout = safe_path(SKILL, "scripts/check-layout.py")
    for script in (sync, layout):
        if not script.is_file():
            raise SyncError(f"缺少项目验收脚本：{script}")
    for command in ((sync,), (sync, "--check"), (layout, project)):
        result = subprocess.run([sys.executable, *map(str, command)], cwd=project, stdout=sys.stderr, check=False)
        if result.returncode != 0:
            name = " ".join(map(str, command))
            raise SyncError(f"项目校验失败（退出码 {result.returncode}）：{name}")


def record(project: Path, releases: Releases, lock_data: Optional[bytes], lock: dict, decisions: dict) -> None:
    verify_project(project)
    pending = plan(project, releases, lock, decisions)
    require_ready(pending, recording=True)
    applied = set(lock["applied"])
    assets = dict(lock["assets"])
    for item in pending:
        if item.status != "satisfied":
            continue
        change = item.change
        if not change.asset:
            applied.add(change.key)
        elif change.fields["operation"] == "remove":
            assets.pop(change.fields["id"], None)
        else:
            assets[change.fields["id"]] = {"path": change.path, "sha256": change.fields["sha256"]}
    updated = {
        "schemaVersion": 1,
        "templateId": TEMPLATE_ID,
        "version": releases.versions[-1],
        "applied": [key for key in releases.changes if key in applied],
        "assets": dict(sorted(assets.items())),
    }
    document = (json.dumps(updated, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    current = read_optional(project, LOCK_PATH)
    if document == current:
        return
    if current != lock_data:
        raise SyncError(f"同步期间 {LOCK_PATH} 发生变化，请重新预览")
    destination = safe_path(project, LOCK_PATH)
    destination.parent.mkdir(parents=True, exist_ok=True)
    write_atomic(safe_path(project, LOCK_PATH), document)


def main() -> int:
    """运行模板预览、资产同步、版本登记或发布校验，返回进程退出码。"""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    release = commands.add_parser("check-release", help="检查技能包与最新发布记录")
    release_options = release.add_mutually_exclusive_group()
    release_options.add_argument("--print-digest", action="store_true", help="只输出当前技能包摘要")
    release_options.add_argument("--against", type=Path, help="对照已发布的历史清单")
    for command in ("preview", "apply", "record"):
        operation = commands.add_parser(command)
        operation.add_argument("project", type=Path)
        operation.add_argument("--decisions", type=Path)
    args = parser.parse_args()

    try:
        if args.command == "check-release" and args.print_digest:
            print(content_digest())
            return 0
        if args.command == "check-release":
            releases = load_releases(args.against)
            print(json.dumps({"templateId": TEMPLATE_ID, "version": releases.versions[-1]}))
            return 0

        releases = load_releases()
        project = args.project.resolve(strict=True)
        if not project.is_dir():
            raise SyncError(f"项目根路径需要普通目录：{project}")
        decisions = load_decisions(args.decisions, releases)
        transaction = nullcontext() if args.command == "preview" else project_write_lock(project)
        with transaction:
            lock_data = read_optional(project, LOCK_PATH)
            lock = load_lock(lock_data, releases)
            pending = plan(project, releases, lock, decisions)
            if args.command == "apply":
                require_ready(pending, recording=False)
                if read_optional(project, LOCK_PATH) != lock_data:
                    raise SyncError(f"同步期间 {LOCK_PATH} 发生变化，请重新预览")
                apply_assets(project, releases, pending)
            elif args.command == "record":
                require_ready(pending, recording=True)
                record(project, releases, lock_data, lock, decisions)

        output = {
            "currentVersion": lock["version"],
            "targetVersion": releases.versions[-1],
            "changes": [item.as_json() for item in pending],
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0
    except (SyncError, OSError, ValueError, RuntimeError) as error:
        print(f"模板同步失败：{error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
