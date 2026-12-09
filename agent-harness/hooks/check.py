"""提示缺失的子仓和 Codex 入口漂移。"""

import json
import subprocess
import sys
from pathlib import Path

from log import read_input


ROOT = Path(__file__).resolve().parents[2]
SYNC_SCRIPT = "agent-harness/scripts/sync-codex.py"
SYNC_INPUTS = (
    "agent-harness/agents", "agent-harness/skills", "agent-harness/hooks/codex.json",
    SYNC_SCRIPT, ".codex/agents", ".codex/hooks.json", ".agents/skills",
)


def run(command, cwd=ROOT):
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=4)


def check(event):
    if event == "SessionStart":
        missing = []
        for name in ("flow-talk-web", "flow-talk-server"):
            path = ROOT / name
            if not (path / ".git").exists():
                missing.append(name)
        if missing:
            return f"Flow Talk 子仓尚未检出（{', '.join(missing)}）。联调前请初始化对应子模块。"
    elif event == "Stop":
        status = run(("git", "status", "--porcelain", "--", *SYNC_INPUTS))
        if status.returncode == 0 and status.stdout and (ROOT / SYNC_SCRIPT).is_file():
            if run((sys.executable, SYNC_SCRIPT, "--check")).returncode:
                return f"Flow Talk Codex 入口检查失败。请运行 python3 {SYNC_SCRIPT} --check 查看详情。"
    return None


def main():
    response = {}
    try:
        event = read_input()
        message = check(event.get("hook_event_name")) if event else None
        if message:
            response["systemMessage"] = message
    except (OSError, ValueError, RecursionError, subprocess.TimeoutExpired):
        pass
    print(json.dumps(response, ensure_ascii=False))


if __name__ == "__main__":
    main()
