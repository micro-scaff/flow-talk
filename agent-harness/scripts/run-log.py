"""记录任务阶段、工单和验收结果，并从账本恢复工作进度。"""

import errno
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[2]
LOG_ROOT = ROOT / "log"
RUNS_ROOT = LOG_ROOT / "runs"
DOCUMENTS = ("plan", "design", "spec", "tasks", "test-cases", "verification", "review", "summary")
STAGES = ("active", "passed", "failed", "skipped", "blocked")
RECEIPT_OUTCOMES = ("completed", "failed", "skipped", "blocked", "canceled")
FINISH_OUTCOMES = ("completed", "failed", "canceled", "blocked")
UNFINISHED = ("active", "blocked")
UNFINISHED_ORDERS = ("pending", "blocked")
IDENTIFIER = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,95}")
LOCK_OWNER = re.compile(r"([1-9][0-9]*)-[a-f0-9-]{36}")
LOCK_TIMEOUT_SECONDS = 2
LOCK_RETRY_SECONDS = 0.025
GIT_OUTPUT_LIMIT = 16 * 1024 * 1024

JsonObject = dict[str, Any]


@dataclass
class WorkOrder:
    dispatch: JsonObject
    status: str = "pending"


@dataclass
class Run:
    path: Path
    events: list[JsonObject]
    status: JsonObject
    baseline: JsonObject
    orders: dict[str, WorkOrder]
    docs: dict[str, str]
    receipts: list[JsonObject]


def identifier(value: Any, label: str) -> str:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError(f"{label} 只能使用字母、数字、连字符或下划线")
    return value


def nonempty_text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} 必须是非空字符串")
    return value.strip()


def choice(value: Any, values: tuple[str, ...], label: str) -> str:
    if value not in values:
        raise ValueError(f"{label} 必须为 {'、'.join(values)} 之一")
    return value


def string_list(value: Any, label: str) -> list[str]:
    if not isinstance(value, list):
        raise ValueError(f"{label} 必须是字符串数组")
    return [nonempty_text(item, label) for item in value]


def relative_change_path(value: str) -> str:
    # 记录统一使用从项目根目录起算的 POSIX 路径，拒绝绝对路径、目录回退和盘符。
    if re.search(r"^[a-zA-Z]:|[\\\0]", value) or any(
        part in ("", ".", "..") for part in value.split("/")
    ):
        raise ValueError(f"改动路径必须相对于仓库根目录 {value}")
    return value


def relative_to_root(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def mode_at(path: Path) -> Optional[int]:
    try:
        return path.lstat().st_mode
    except FileNotFoundError:
        return None


def directory(path: Path, *, create: bool = False) -> bool:
    if create:
        path.mkdir(mode=0o700, exist_ok=True)
    mode = mode_at(path)
    # lstat 检查入口本身，避免把日志层级下的符号链接当作真实目录处理。
    if mode is not None and not stat.S_ISDIR(mode):
        raise ValueError(f"日志目录必须是实际目录 {relative_to_root(path)}")
    return mode is not None


def regular_file(path: Path) -> bool:
    mode = mode_at(path)
    if mode is not None and not stat.S_ISREG(mode):
        raise ValueError(f"日志文件必须是普通文件 {relative_to_root(path)}")
    return mode is not None


def read_log_bytes(path: Path) -> bytes:
    # 打开时也禁止跟随符号链接，并检查实际打开的文件；非阻塞标志防止 FIFO 卡住进程。
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError(f"日志文件必须是普通文件 {relative_to_root(path)}")
        return stream.read()


def write_atomic(path: Path, content: str) -> None:
    """先写入权限为 0600 的同目录临时文件，再原子替换目标。"""
    data = content.encode("utf-8", errors="backslashreplace")
    if regular_file(path) and read_log_bytes(path) == data:
        return

    # 临时文件与目标在同一文件系统。读者只会看到替换前后的完整版本。
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def iso_utc() -> str:
    # 保留旧账本的 UTC 毫秒时间戳，例如 2026-12-09T09:59:24.678Z。
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def pretty_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def reject_json_constant(value: str) -> None:
    raise ValueError(f"无效的 JSON 值 {value}")


def read_request() -> JsonObject:
    value = json.loads(sys.stdin.buffer.read().decode("utf-8"), parse_constant=reject_json_constant)
    if not isinstance(value, dict):
        raise ValueError("输入必须为 JSON 对象")
    return value


def git(path: Path, *args: str) -> Optional[subprocess.CompletedProcess]:
    try:
        result = subprocess.run(
            ["git", "-C", str(path), *args],
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
            capture_output=True,
            check=False,
        )
    except OSError:
        return None
    if max(len(result.stdout), len(result.stderr)) > GIT_OUTPUT_LIMIT:
        return None
    return result


def git_value(result: Optional[subprocess.CompletedProcess]) -> Optional[str]:
    if result is None or result.returncode != 0:
        return None
    return result.stdout.decode("utf-8", errors="replace").strip()


def git_changes(output: bytes) -> JsonObject:
    changes = {"staged": [], "unstaged": [], "untracked": []}
    # porcelain -z 用 NUL 分隔，文件名可以包含空格或换行。对重命名、复制，先给新路径再给旧路径。
    entries = iter(output.decode("utf-8", errors="replace").split("\0")[:-1])
    for entry in entries:
        staged, unstaged = entry[:2]
        path = entry[3:]
        if staged == "?" and unstaged == "?":
            changes["untracked"].append(path)
            continue

        item = {"path": path}
        if staged in ("R", "C") or unstaged in ("R", "C"):
            item["previousPath"] = next(entries)
        if staged != " ":
            changes["staged"].append({**item, "status": staged})
        if unstaged != " ":
            changes["unstaged"].append({**item, "status": unstaged})
    return changes


def git_baseline(location: str) -> JsonObject:
    path = ROOT / location
    mode = mode_at(path)
    if mode is None or not stat.S_ISDIR(mode):
        return {"path": location, "status": "missing"}
    top = git(path, "rev-parse", "--show-toplevel")
    if top is None:
        return {"path": location, "status": "unavailable"}
    # Git 会从普通子目录向上找仓库。核对根目录，防止把根仓状态误记到 Web 或 Server。
    if git_value(top) != str(path.resolve()):
        return {"path": location, "status": "not-repository"}

    head = git_value(git(path, "rev-parse", "--verify", "HEAD"))
    branch = git_value(git(path, "symbolic-ref", "--quiet", "--short", "HEAD"))
    scope = ("--", ".", ":(top,exclude)log", ":(top,exclude)log/**") if location == "." else ()
    status = git(path, "status", "--porcelain=v1", "-z", "--untracked-files=all", *scope)
    captured = status is not None and status.returncode == 0
    baseline = {"path": location, "status": "captured" if captured else "unavailable", "head": head, "branch": branch}
    if captured:
        baseline.update(git_changes(status.stdout))
    return baseline


def run_path(run_id: str) -> Path:
    return RUNS_ROOT / identifier(run_id, "Run ID")


def existing_run_path(run_id: str) -> Path:
    path = run_path(run_id)
    if not directory(LOG_ROOT) or not directory(RUNS_ROOT) or not directory(path):
        raise ValueError(f"找不到任务 {run_id}")
    return path


def release_lock(path: Path, owner: str) -> None:
    try:
        (path / owner).unlink()
    except FileNotFoundError:
        return
    try:
        path.rmdir()
    except OSError as error:
        # 另一个进程可能已经移除空目录，或已用原子重命名换成自己的非空锁目录。
        if error.errno not in (errno.ENOENT, errno.ENOTEMPTY, errno.EEXIST):
            raise


def reclaim_lock(path: Path) -> None:
    try:
        if not directory(path):
            return
        owners = list(path.iterdir())
    except FileNotFoundError:
        return
    if not owners:
        return

    owner = owners[0].name
    match = LOCK_OWNER.fullmatch(owner)
    if len(owners) != 1 or match is None:
        raise ValueError("任务写锁格式不正确")
    try:
        # 信号 0 只检查进程是否存在。权限不足表示进程可能仍存活，必须保留其锁。
        os.kill(int(match[1]), 0)
    except ProcessLookupError:
        release_lock(path, owner)
    except PermissionError:
        pass
    except OverflowError as error:
        raise ValueError("任务写锁格式不正确") from error


@contextmanager
def run_lock(path: Path) -> Iterator[None]:
    """持有某个任务的独立写锁，覆盖读取、校验和保存整个过程。"""
    lock = path / "write.lock"
    owner = f"{os.getpid()}-{uuid4()}"
    pending = Path(tempfile.mkdtemp(prefix=".lock-", dir=path))
    acquired = False
    try:
        descriptor = os.open(pending / owner, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(descriptor)
        deadline = time.monotonic() + LOCK_TIMEOUT_SECONDS
        while not acquired:
            try:
                # 先放入持有者标记，再原子发布非空目录。竞争者无法用 rename 覆盖已持有的非空锁。
                pending.rename(lock)
                acquired = True
            except OSError as error:
                if error.errno not in (errno.EEXIST, errno.ENOTEMPTY):
                    raise
                reclaim_lock(lock)
                if time.monotonic() >= deadline:
                    raise ValueError("任务正在写入，请稍后重试") from error
                time.sleep(LOCK_RETRY_SECONDS)
        yield
    finally:
        if acquired:
            release_lock(lock, owner)
        else:
            shutil.rmtree(pending)


def changes_markdown(changes: list[JsonObject]) -> str:
    sections = []
    for event in changes:
        headings = [f"## {event['at']} · {event['seq']}"]
        if event.get("workOrderId"):
            headings.append(f"工单 `{event['workOrderId']}`")
        headings.append(event["summary"])
        if event["paths"]:
            escaped_paths = [path.replace("`", r"\`") for path in event["paths"]]
            headings.append("\n".join(f"- `{path}`" for path in escaped_paths))
        sections.append("\n\n".join(headings))
    return "# 改动记录\n\n" + "\n\n".join(sections)


def replay(path: Path, events: list[JsonObject]) -> Run:
    """按事件重建任务当前状态、回执和文档，账本是唯一事实来源。"""
    if not events or events[0].get("type") != "open":
        raise ValueError("任务账本缺少 open 事件")
    opening = events[0]
    status = {
        "id": opening["id"],
        "title": opening["title"],
        "route": opening["route"],
        "outcome": "active",
        "createdAt": opening["at"],
        "updatedAt": events[-1]["at"],
        "eventCount": len(events),
        "stage": None,
    }
    orders = {}
    docs = {}
    receipts = []
    changes = []
    for event in events[1:]:
        event_type = event.get("type")
        if event_type == "stage":
            outcome = event["status"]
            stage = {"name": event["stage"], "status": outcome}
            if event.get("summary"):
                stage["summary"] = event["summary"]
            status["stage"] = stage
            if outcome in ("blocked", "failed"):
                status["outcome"] = "blocked"
        elif event_type == "dispatch":
            orders[identifier(event.get("id"), "工单 ID")] = WorkOrder(event)
        elif event_type == "receipt":
            orders[identifier(event.get("id"), "工单 ID")].status = event["status"]
            receipts.append(event)
        elif event_type == "document":
            docs[choice(event.get("name"), DOCUMENTS, "name")] = event["content"]
        elif event_type == "change":
            changes.append(event)
        elif event_type == "finish":
            status["outcome"] = event["status"]
            status["summary"] = event["summary"]
        elif event_type == "resume":
            status["outcome"] = "active"
            status.pop("summary", None)
        else:
            raise ValueError(f"任务账本含未知事件 {event_type}")

    if changes:
        docs["changes"] = changes_markdown(changes)
    return Run(path, events, status, opening["baseline"], orders, docs, receipts)


def read_run(run_id: str) -> Run:
    path = existing_run_path(run_id)
    ledger = path / "ledger.jsonl"
    if not regular_file(ledger):
        raise ValueError(f"找不到任务账本 {run_id}")

    # 账本每个物理行对应一个事件。只按 LF 切分，保留 JSON 字符串中的 Unicode 行分隔符。
    contents = read_log_bytes(ledger).decode("utf-8")
    events = [json.loads(line, parse_constant=reject_json_constant) for line in contents.rstrip().split("\n")]
    if any(not isinstance(event, dict) for event in events) or events[0].get("id") != run_id:
        raise ValueError(f"任务账本身份或事件顺序有误 {run_id}")
    if any(type(event.get("seq")) is not int or event["seq"] != seq for seq, event in enumerate(events, 1)):
        raise ValueError(f"任务账本身份或事件顺序有误 {run_id}")
    return replay(path, events)


def unfinished_orders(run: Run) -> Iterator[tuple[str, WorkOrder]]:
    return ((order_id, order) for order_id, order in run.orders.items() if order.status in UNFINISHED_ORDERS)


def describe(run: Run) -> JsonObject:
    docs_path = run.path / "docs"
    orders_path = run.path / "work-orders"
    directory(docs_path)
    directory(orders_path)
    document_paths = [docs_path / f"{name}.md" for name in sorted(run.docs)]
    order_paths = [orders_path / f"{order_id}.json" for order_id, _ in unfinished_orders(run)]
    return {
        "status": run.status,
        "documents": [relative_to_root(path) for path in document_paths if regular_file(path)],
        "unfinishedWorkOrders": [relative_to_root(path) for path in order_paths if regular_file(path)],
    }


def append_event(path: Path, events: list[JsonObject], values: JsonObject) -> JsonObject:
    event = {**values, "at": iso_utc(), "seq": len(events) + 1}
    run = replay(path, [*events, event])
    orders_path = path / "work-orders"
    receipts_path = path / "receipts"
    docs_path = path / "docs"
    for folder in (orders_path, receipts_path, docs_path):
        directory(folder, create=True)

    projections = [(path / "baseline.json", pretty_json(run.baseline))]
    for order_id, order in run.orders.items():
        projections.append((orders_path / f"{order_id}.json", pretty_json(order.dispatch)))
    for receipt in run.receipts:
        projections.append((receipts_path / f"{receipt['seq']:04d}-{receipt['id']}.json", pretty_json(receipt)))
    for name, content in run.docs.items():
        projections.append((docs_path / f"{name}.md", content if content.endswith("\n") else content + "\n"))
    projections.append((path / "status.json", pretty_json(run.status)))
    for file, _ in projections:
        regular_file(file)

    # 先校验全部派生文件，再提交账本，最后逐个原子刷新派生文件。
    # 若进程在提交后中断，进行中或阻塞的任务可用 resume 从账本重建这些文件。
    ledger = "".join(
        json.dumps(entry, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n"
        for entry in run.events
    )
    write_atomic(path / "ledger.jsonl", ledger)
    for file, content in projections:
        write_atomic(file, content)
    return describe(run)


def open_run(request: JsonObject) -> JsonObject:
    title = nonempty_text(request.get("title"), "title")
    route = choice(request.get("route"), ("Short", "Standard"), "route")
    captured_at = iso_utc()
    baseline = {
        "capturedAt": captured_at,
        "repositories": [git_baseline(location) for location in (".", "flow-talk-web", "flow-talk-server")],
    }
    run_id = f"{re.sub(r'[-:.]', '', captured_at)}-{uuid4()}"
    directory(LOG_ROOT, create=True)
    directory(RUNS_ROOT, create=True)
    path = run_path(run_id)
    path.mkdir(mode=0o700)
    event = {"type": "open", "id": run_id, "route": route, "title": title, "baseline": baseline}
    with run_lock(path):
        return append_event(path, [], event)


def list_runs() -> list[JsonObject]:
    if not directory(LOG_ROOT) or not directory(RUNS_ROOT):
        return []
    statuses = []
    for path in RUNS_ROOT.iterdir():
        mode = mode_at(path)
        if mode is None or not stat.S_ISDIR(mode) or mode_at(path / "ledger.jsonl") is None:
            continue
        status = read_run(path.name).status
        if status["outcome"] in UNFINISHED:
            statuses.append(status)
    return sorted(statuses, key=lambda status: (status["updatedAt"], status["id"]), reverse=True)


def record_values(run: Run, request: JsonObject) -> JsonObject:
    """验证一条记录并保留旧 CLI 的字段名称与可选字段约定。"""
    event_type = request.get("type")
    if event_type == "stage":
        event = {
            "type": event_type,
            "stage": identifier(request.get("stage"), "stage"),
            "status": choice(request.get("status"), STAGES, "status"),
        }
        if "summary" in request:
            event["summary"] = nonempty_text(request["summary"], "summary")
        return event

    if event_type == "dispatch":
        order_id = identifier(request.get("id"), "工单 ID")
        if order_id in run.orders:
            raise ValueError(f"工单已存在 {order_id}")
        return {
            "type": event_type,
            "id": order_id,
            "role": identifier(request.get("role"), "role"),
            "goal": nonempty_text(request.get("goal"), "goal"),
            "inputs": string_list(request.get("inputs"), "inputs"),
            "writes": string_list(request.get("writes"), "writes"),
            "acceptance": string_list(request.get("acceptance"), "acceptance"),
        }

    if event_type == "receipt":
        order_id = identifier(request.get("id"), "工单 ID")
        order = run.orders.get(order_id)
        if order is None:
            raise ValueError(f"工单不存在 {order_id}")
        if order.status not in UNFINISHED_ORDERS:
            raise ValueError(f"工单已结束 {order_id}")
        if "details" in request and not isinstance(request["details"], dict):
            raise ValueError("details 必须是 JSON 对象")
        event = {
            "type": event_type,
            "id": order_id,
            "status": choice(request.get("status"), RECEIPT_OUTCOMES, "status"),
            "summary": nonempty_text(request.get("summary"), "summary"),
        }
        if "details" in request:
            event["details"] = request["details"]
        return event

    if event_type == "document":
        nonempty_text(request.get("content"), "content")
        return {"type": event_type, "name": choice(request.get("name"), DOCUMENTS, "name"), "content": request["content"]}

    if event_type == "change":
        order_id = identifier(request["workOrderId"], "工单 ID") if "workOrderId" in request else None
        if order_id and order_id not in run.orders:
            raise ValueError(f"工单不存在 {order_id}")
        event = {
            "type": event_type,
            "summary": nonempty_text(request.get("summary"), "summary"),
            "paths": [relative_change_path(path) for path in string_list(request.get("paths", []), "paths")],
        }
        if order_id:
            event["workOrderId"] = order_id
        return event

    if event_type == "finish":
        status = choice(request.get("status"), FINISH_OUTCOMES, "status")
        if status == "completed" and next(unfinished_orders(run), None) is not None:
            raise ValueError("仍有未结束的工单")
        return {"type": event_type, "status": status, "summary": nonempty_text(request.get("summary"), "summary")}

    raise ValueError(f"不支持的记录类型 {event_type}")


def write_run(run_id: str, request: Optional[JsonObject] = None) -> JsonObject:
    path = existing_run_path(run_id)
    with run_lock(path):
        # 读取和校验放在锁内，保证下一条事件的状态和序号基于刚提交的账本。
        run = read_run(run_id)
        if run.status["outcome"] not in UNFINISHED:
            raise ValueError(f"任务已结束 {run_id}")
        event = {"type": "resume"} if request is None else record_values(run, request)
        return append_event(path, run.events, event)


def resume_run(run_id: Optional[str]) -> JsonObject:
    if not run_id:
        candidates = list_runs()
        if not candidates:
            raise ValueError("没有未结束的任务")
        if len(candidates) > 1:
            return {"candidates": candidates}
        run_id = candidates[0]["id"]
    return write_run(run_id)


def main(args: list[str]) -> Any:
    if args == ["open"]:
        return open_run(read_request())
    if args == ["list"]:
        return list_runs()
    if args == ["resume"]:
        return resume_run(None)
    if len(args) == 2:
        command, run_id = args
        if command == "show" and run_id:
            return describe(read_run(run_id))
        if command == "resume":
            return resume_run(run_id)
        if command == "record" and run_id:
            return write_run(run_id, read_request())
    raise ValueError("用法 python3 agent-harness/scripts/run-log.py open|list|show <id>|resume [id]|record <id>")


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(pretty_json(main(sys.argv[1:])).encode("utf-8", errors="backslashreplace"))
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
