"""记录 Codex 生命周期事件的有限元数据，并始终返回空 Hook 响应。"""

import json
import os
import re
import stat
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


LOG_ROOT = Path(__file__).resolve().parents[2] / "log"
LOG_DIRECTORY = LOG_ROOT / "codex"
MAX_INPUT_BYTES = 1024 * 1024
IDENTIFIER = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}")
SESSION_SOURCES = ("startup", "resume", "clear", "compact", "fork")
EVENTS = (
    "SessionStart",
    "UserPromptSubmit",
    "Stop",
    "SubagentStart",
    "SubagentStop",
    "SessionEnd",
    "Interrupt",
)


def reject_json_constant(value: str) -> None:
    raise ValueError(f"非法 JSON 常量 {value}")


def read_input() -> Optional[dict]:
    # 对 Hook 请求设置内存上限。输入超限后仍读完管道，但分块丢弃，
    # 既不保存过长的请求数据，也不会提前关闭 Codex 的事件输入管道。
    data = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
    if len(data) > MAX_INPUT_BYTES:
        while sys.stdin.buffer.read(64 * 1024):
            pass
        return None
    value = json.loads(
        data.decode("utf-8", errors="replace"), parse_constant=reject_json_constant
    )
    return value if isinstance(value, dict) else None


def identifier(value: object) -> Optional[str]:
    if isinstance(value, str) and IDENTIFIER.fullmatch(value):
        return value
    return None


def ensure_log_directory(path: Path) -> None:
    # lstat 要求目录本身是真实目录。已存在的符号链接不能把日志重定向到别处。
    path.mkdir(mode=0o700, exist_ok=True)
    if not stat.S_ISDIR(path.lstat().st_mode):
        raise OSError("日志目录需要实际目录")


def append_event(event_input: dict) -> None:
    event = event_input.get("hook_event_name")
    session_id = identifier(event_input.get("session_id"))
    if event not in EVENTS or session_id is None:
        return

    timestamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    record = {"timestamp": timestamp, "event": event, "sessionId": session_id}
    # 只选取已知的事件字段。提示文本、路径、命令输出及其他任意字段都不会落盘。
    # 可选标识失效时只省略该字段，仍保留事件与会话的关联。
    if event == "SessionStart":
        source = event_input.get("source")
        if source in SESSION_SOURCES:
            record["source"] = source
    elif event == "SessionEnd":
        if event_input.get("reason") == "other":
            record["reason"] = "other"
    else:
        turn_id = identifier(event_input.get("turn_id"))
        if turn_id is not None:
            record["turnId"] = turn_id

    if event in ("SubagentStart", "SubagentStop"):
        agent_id = identifier(event_input.get("agent_id"))
        agent_type = identifier(event_input.get("agent_type"))
        if agent_id is not None:
            record["agentId"] = agent_id
        if agent_type is not None:
            record["agentType"] = agent_type

    ensure_log_directory(LOG_ROOT)
    ensure_log_directory(LOG_DIRECTORY)
    path = LOG_DIRECTORY / f"{timestamp[:10]}.jsonl"
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK
    descriptor = os.open(path, flags, 0o600)
    try:
        # 不跟随末级链接，也不等待命名管道。打开后在同一描述符上检查类型，
        # 然后一次追加一条 JSONL，避免多个并发 Hook 将一条记录拆开写入。
        if stat.S_ISREG(os.fstat(descriptor).st_mode):
            line = json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
            os.write(descriptor, line.encode("utf-8"))
    finally:
        os.close(descriptor)


def main() -> None:
    try:
        event_input = read_input()
        if event_input is not None:
            append_event(event_input)
    except (OSError, ValueError, RecursionError):
        # 日志不是会话的前置条件。请求格式无效、日志不可用时也返回空对象。
        pass
    sys.stdout.write("{}\n")


if __name__ == "__main__":
    main()
