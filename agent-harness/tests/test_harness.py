"""用临时检出目录运行真实 CLI，覆盖入口同步、Hook 与任务恢复。"""

import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor


HARNESS = Path(__file__).resolve().parents[1]
EVENTS = (
    "SessionStart", "UserPromptSubmit", "Stop", "SubagentStart",
    "SubagentStop", "SessionEnd", "Interrupt",
)


class TemporaryCheckout(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory(prefix="flow-talk harness ")
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)

    def write(self, path, contents):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")
        return target

    def copy(self, path):
        target = self.root / "agent-harness" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HARNESS / path, target)
        return target

    def read_json(self, path):
        return json.loads((self.root / path).read_text(encoding="utf-8"))

    def run_command(self, *args, data=None, cwd=None, env=None, expected=0):
        result = subprocess.run(
            args,
            cwd=cwd or self.root,
            env=env,
            input=data,
            encoding="utf-8",
            capture_output=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(result.returncode, expected, (result.stdout, result.stderr))
        return result


class SyncTests(TemporaryCheckout):
    def setUp(self):
        super().setUp()
        self.script = self.copy("scripts/sync-codex.py")
        self.copy("hooks/codex.json")
        self.write("agent-harness/agents/worker.md", '# 执行\n\n核对目标。\n\n处理 `path`、"引用" 与 \\ 字符。\n')
        self.write("agent-harness/skills/example/SKILL.md", "# Example\n")

    def sync(self, *args, expected=0):
        return self.run_command(sys.executable, self.script, *args, expected=expected)

    def test_repairs_drift_and_preserves_custom_entries(self):
        obsolete_source = self.write("agent-harness/agents/obsolete.md", "# 临时角色\n\n验证清理。\n\n检查入口。\n")
        self.sync()
        worker = self.root / ".codex/agents/worker.toml"
        worker_expected = worker.read_bytes()
        worker_drifted = worker_expected + b"# Drifted\n"
        worker.write_bytes(worker_drifted)
        obsolete = self.root / ".codex/agents/obsolete.toml"
        obsolete_source.unlink()
        custom_agent = self.write(".codex/agents/custom.toml", 'name = "custom"\n')
        hook_path = ".codex/hooks.json"
        generated_hook_groups = self.read_json(hook_path)["hooks"]
        managed_hook = generated_hook_groups["SessionStart"][0]["hooks"][0]
        custom_hook = {"type": "command", "command": "echo {}", "timeout": 7}
        custom_group = {"matcher": "custom", "hooks": [custom_hook], "label": "保留"}
        custom_event = [{"hooks": [custom_hook]}]
        drifted = {
            "metadata": {"source": "custom"},
            "hooks": {
                **generated_hook_groups,
                "SessionStart": [
                    {**custom_group, "hooks": [custom_hook, {**managed_hook, "timeout": 42}]},
                    *generated_hook_groups["SessionStart"][1:],
                ],
                "PreToolUse": custom_event,
                "PostToolUse": [{"hooks": [managed_hook]}],
            },
        }
        hook_output = self.write(hook_path, json.dumps(drifted))
        hook_drifted = hook_output.read_bytes()
        manifest = self.root / "log/compile/generated-manifest.json"
        manifest_before = manifest.read_bytes()

        # 校验要报告漂移和待清理入口，实际文件由下一次同步修复。
        message = self.sync("--check", expected=1).stderr
        for path in ("worker.toml", "obsolete.toml", hook_path):
            self.assertIn(path, message)
        self.assertEqual(worker.read_bytes(), worker_drifted)
        self.assertTrue(obsolete.is_file())
        self.assertEqual(hook_output.read_bytes(), hook_drifted)
        self.assertEqual(manifest.read_bytes(), manifest_before)

        self.sync()
        self.sync("--check")
        self.assertEqual(worker.read_bytes(), worker_expected)
        self.assertFalse(obsolete.exists())
        self.assertEqual(custom_agent.read_text(encoding="utf-8"), 'name = "custom"\n')
        self.assertEqual(self.read_json(hook_path), {
            "metadata": drifted["metadata"],
            "hooks": {
                **generated_hook_groups,
                "SessionStart": [custom_group, *generated_hook_groups["SessionStart"]],
                "PreToolUse": custom_event,
            },
        })
        link = self.root / ".agents/skills/example"
        self.assertEqual(os.readlink(link), "../../agent-harness/skills/example")
        generated_paths = [worker, hook_output, manifest]
        before = [path.stat().st_mtime_ns for path in generated_paths]
        self.sync()
        self.assertEqual([path.stat().st_mtime_ns for path in generated_paths], before)

    def test_occupied_output_fails_before_replacing_any_entry(self):
        occupied = self.write(".codex/agents/worker.toml", "# user file\n")
        self.sync(expected=1)
        self.assertEqual(occupied.read_text(encoding="utf-8"), "# user file\n")
        self.assertFalse((self.root / ".codex/hooks.json").exists())


class RunLogTests(TemporaryCheckout):
    def setUp(self):
        super().setUp()
        self.script = self.copy("scripts/run-log.py")

    def cli(self, *args, payload=None, expected=0):
        data = json.dumps(payload, ensure_ascii=False) if payload is not None else None
        result = self.run_command(sys.executable, self.script, *args, data=data, expected=expected)
        if expected:
            return result.stderr
        return json.loads(result.stdout)

    def open_run(self, route="Short"):
        return self.cli("open", payload={"route": route, "title": "迁移回归"})["status"]["id"]

    def git(self, folder, *args):
        return self.run_command("git", "-C", str(self.root / folder), *args)

    def test_baseline_captures_three_git_roots_and_nul_rename(self):
        for folder in (".", "flow-talk-web", "flow-talk-server"):
            (self.root / folder).mkdir(exist_ok=True)
            self.git(folder, "init", "-q")
        # 文件名里的 CRLF 是路径的一部分，Git 输出不能使用通用换行转换。
        old_name, new_name = "原有\r\n文件", "新 文件"
        self.write(f"flow-talk-web/{old_name}", "before\n")
        self.git("flow-talk-web", "add", ".")
        self.git("flow-talk-web", "-c", "user.name=Harness test",
                 "-c", "user.email=harness@example.invalid", "-c", "commit.gpgsign=false",
                 "commit", "-qm", "baseline")
        self.git("flow-talk-web", "mv", old_name, new_name)
        self.write(f"flow-talk-web/{new_name}", "changed\n")
        self.write("flow-talk-server/新建", "new\n")
        self.write("log/ignored", "local history\n")
        run_id = self.open_run("Standard")
        root, web, server = self.read_json(f"log/runs/{run_id}/baseline.json")["repositories"]
        self.assertEqual([item["status"] for item in (root, web, server)], ["captured"] * 3)
        self.assertFalse(any(path.startswith("log/") for path in root["untracked"]))
        self.assertEqual(web["staged"], [{"path": new_name, "previousPath": old_name, "status": "R"}])
        self.assertEqual(web["unstaged"], [{"path": new_name, "previousPath": old_name, "status": "M"}])
        self.assertIn("新建", server["untracked"])

    def test_replays_existing_ledger_and_rebuilds_missing_files(self):
        # 只写入沿用现有字段、UTC 毫秒格式和顺序的账本，验证恢复会补齐状态、工单、回执与文档。
        run_id = "20261209T090000000Z-legacy"
        folder = Path("log/runs") / run_id
        baseline = {"capturedAt": "2026-12-09T09:00:00.000Z", "repositories": []}
        events = [
            {"type": "open", "id": run_id, "route": "Standard", "title": "旧任务", "baseline": baseline},
            {"type": "document", "name": "plan", "content": "# 旧方案\n包含\u2028行分隔符\n"},
            {"type": "dispatch", "id": "web", "role": "coder", "goal": "改页面",
             "inputs": [], "writes": ["flow-talk-web/"], "acceptance": ["行为通过"]},
            {"type": "receipt", "id": "web", "status": "blocked", "summary": "等测试数据"},
            {"type": "change", "workOrderId": "web", "summary": "处理验证入口", "paths": ["app/`test`.tsx"]},
            {"type": "stage", "stage": "verify", "status": "blocked"},
        ]
        content = "".join(json.dumps({**event, "at": f"2026-12-09T09:00:0{index}.000Z",
                                      "seq": index}, ensure_ascii=False, separators=(",", ":")) + "\n"
                          for index, event in enumerate(events, start=1))
        ledger = self.write(folder / "ledger.jsonl", content)
        self.assertEqual(self.cli("show", run_id)["status"]["outcome"], "blocked")
        self.assertEqual(ledger.read_text(encoding="utf-8"), content)
        resumed = self.cli("resume")
        self.assertEqual(resumed["status"]["outcome"], "active")
        self.assertEqual(resumed["status"]["eventCount"], 7)
        self.assertEqual(resumed["unfinishedWorkOrders"], [(folder / "work-orders/web.json").as_posix()])
        self.assertEqual(self.read_json(folder / "baseline.json"), baseline)
        self.assertEqual(self.read_json(folder / "receipts/0004-web.json")["status"], "blocked")
        self.assertIn("\u2028", (self.root / folder / "docs/plan.md").read_text(encoding="utf-8"))
        self.assertIn("app/\\`test\\`.tsx", (self.root / folder / "docs/changes.md").read_text(encoding="utf-8"))

    def test_multiple_candidates_and_invalid_records_are_read_only(self):
        first, second = self.open_run(), self.open_run()
        picked = {item["id"] for item in self.cli("resume")["candidates"]}
        self.assertEqual(picked, {first, second})
        ledger = self.root / "log/runs" / first / "ledger.jsonl"
        original = ledger.read_bytes()
        self.cli("record", first, payload={"type": "change", "summary": "invalid",
                                           "paths": ["../outside"]}, expected=1)
        self.assertEqual(ledger.read_bytes(), original)

    def test_recovers_dead_writer_and_keeps_parallel_records(self):
        run_id = self.open_run()
        folder = self.root / "log/runs" / run_id
        # 用已退出的真实进程 PID 模拟残留的锁目录，避免依赖特定系统的 PID 上限。
        process = subprocess.Popen([sys.executable, "-c", "pass"], cwd=self.root)
        process.wait(timeout=5)
        lock = folder / "write.lock"
        lock.mkdir()
        (lock / f"{process.pid}-00000000-0000-0000-0000-000000000000").touch()

        def record(index):
            return self.cli("record", run_id, payload={"type": "change", "summary": f"批次 {index}"})

        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(record, range(16)))
        self.assertFalse(lock.exists())
        ledger = (folder / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
        entries = [json.loads(line) for line in ledger]
        self.assertEqual([item["seq"] for item in entries], list(range(1, 18)))
        self.assertEqual({item["summary"] for item in entries[1:]}, {f"批次 {i}" for i in range(16)})
        self.assertEqual(stat.S_IMODE((folder / "ledger.jsonl").stat().st_mode), 0o600)


class HookTests(TemporaryCheckout):
    def setUp(self):
        super().setUp()
        self.copy("hooks/log.py")
        self.copy("hooks/check.py")
        self.copy("hooks/codex.json")

    def event(self, name, data, env=None):
        config = self.read_json("agent-harness/hooks/codex.json")
        command = config["hooks"][name][0]["hooks"][0]["command"]
        result = self.run_command("/bin/sh", "-c", command, data=data, env=env)
        self.assertEqual(result.stdout, "{}\n")
        self.assertEqual(result.stderr, "")

    def records(self):
        return [json.loads(line) for path in sorted((self.root / "log/codex").glob("*.jsonl"))
                for line in path.read_text(encoding="utf-8").splitlines()]

    def check_event(self, name):
        config = self.read_json("agent-harness/hooks/codex.json")
        command = config["hooks"][name][1]["hooks"][0]["command"]
        result = self.run_command("/bin/sh", "-c", command, data=json.dumps({"hook_event_name": name}))
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def test_startup_reports_missing_submodules(self):
        self.run_command("git", "init", "-q")
        self.run_command("git", "init", "-q", "flow-talk-web")
        message = self.check_event("SessionStart")["systemMessage"]
        self.assertIn("flow-talk-server", message)
        self.assertNotIn("flow-talk-web", message)
        self.run_command("git", "init", "-q", "flow-talk-server")
        self.assertEqual(self.check_event("SessionStart"), {})

    def test_stop_checks_sync_only_when_relevant_entries_change(self):
        self.run_command("git", "init", "-q")
        script = self.copy("scripts/sync-codex.py")
        role_path = "agent-harness/agents/worker.md"
        role = "# 执行\n\n核对目标。\n\n按工单执行。\n"
        self.write(role_path, role)
        self.write("agent-harness/skills/example/SKILL.md", "# Example\n")
        self.run_command(sys.executable, script)
        self.run_command("git", "add", "agent-harness", ".agents", ".codex")
        self.run_command("git", "-c", "user.name=Tester", "-c", "user.email=test@example.com",
                         "commit", "-qm", "Sync fixture")
        self.write("README.md", "# Unrelated change\n")
        self.assertEqual(self.check_event("Stop"), {})
        self.write(role_path, role + "更新指令。\n")
        self.assertIn("sync-codex.py --check", self.check_event("Stop")["systemMessage"])
        self.run_command(sys.executable, script)
        self.assertEqual(self.check_event("Stop"), {})

    def test_shell_entry_logs_seven_events_with_allowlisted_fields(self):
        self.run_command("git", "init", "-q")
        for event in EVENTS:
            data = {"hook_event_name": event, "session_id": "test-session", "turn_id": "turn-1",
                    "agent_id": "agent-1", "agent_type": "coder", "source": "resume",
                    "reason": "other", "prompt": "private input"}
            self.event(event, json.dumps(data))
        records = self.records()
        self.assertEqual([record["event"] for record in records], list(EVENTS))
        fields = {"SessionStart": {"source"}, "SessionEnd": {"reason"},
                  "SubagentStart": {"turnId", "agentId", "agentType"},
                  "SubagentStop": {"turnId", "agentId", "agentType"}}
        for record in records:
            self.assertEqual(set(record), {"timestamp", "event", "sessionId"} |
                             fields.get(record["event"], {"turnId"}))
        self.event("Stop", "{")
        self.event("Stop", " " * (1024 * 1024 + 1))
        self.assertEqual(len(self.records()), len(EVENTS))
        # 保留可用的 Git，刻意去掉 python3，验证解释器缺失也会正常返回。
        git = shutil.which("git")
        self.assertIsNotNone(git)
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        (bin_dir / "git").symlink_to(git)
        stop = '{"hook_event_name":"Stop","session_id":"test-session"}'
        self.event("Stop", stop, env={**os.environ, "PATH": str(bin_dir)})
        self.assertEqual(len(self.records()), len(EVENTS))

    def test_refuses_to_write_through_a_log_directory_symlink(self):
        self.run_command("git", "init", "-q")
        elsewhere = self.root / "elsewhere"
        elsewhere.mkdir()
        (self.root / "log").symlink_to(elsewhere, target_is_directory=True)
        self.event("Stop", '{"hook_event_name":"Stop","session_id":"test-session"}')
        self.assertEqual(list(elsewhere.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
