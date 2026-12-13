"""直接验证模板同步的版本、决策和登记边界。"""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "templates/skills/project-agent-generator/scripts/sync-template.py"
LANGUAGE = "1.8.0:generated-skill-language"
FRONTEND = "1.8.0:frontend-rules"
GO_ASSET = "1.4.0:go-check-script"


def load_sync_module():
    """按实际文件名加载模板同步脚本，返回供测试直接调用的模块。"""
    spec = importlib.util.spec_from_file_location("flow_talk_template_sync", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {spec.name: module}):
        spec.loader.exec_module(module)
    return module


SYNC = load_sync_module()


def lock_bytes(version, applied=(), assets=None):
    """构造项目锁的 JSON 字节。

    Args:
        version: 项目已登记的模板版本。
        applied: 锁中登记的指令键。
        assets: 锁中登记的资产基线。

    Returns:
        供锁解析与登记测试使用的项目锁字节。
    """
    return json.dumps({
        "schemaVersion": 1,
        "templateId": SYNC.TEMPLATE_ID,
        "version": version,
        "applied": list(applied),
        "assets": assets if assets is not None else {},
    }).encode("utf-8")


class TemplateSyncUnitTests(unittest.TestCase):
    """加载正式模板清单，隔离验证核心函数。"""

    @classmethod
    def setUpClass(cls):
        """加载已发布的指令、资产和已知版本。"""
        cls.releases = SYNC.load_releases()

    def setUp(self):
        """为每条用例提供独立的项目目录和锁路径。"""
        temporary = tempfile.TemporaryDirectory(prefix="flow-talk template unit ")
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name)
        self.lock = self.project / SYNC.LOCK_PATH
        self.lock.parent.mkdir()

    def test_version_parser_compares_numeric_segments_and_rejects_invalid_formats(self):
        """确保两位版本号按数字比较，并拒绝非正式发布版本。"""
        self.assertGreater(SYNC.version_tuple("1.10.0"), SYNC.version_tuple("1.8.0"))
        for invalid in ("v1.8.0", "1.08.0", "1.8", "1.8.0-rc.1", 18):
            with self.subTest(version=invalid):
                with self.assertRaisesRegex(SYNC.SyncError, "模板版本必须是三段数字"):
                    SYNC.version_tuple(invalid)

    def test_load_decisions_distinguishes_required_rules_and_conditional_items(self):
        """验证中文规则、前端规则和条件资产接受各自的合法决策。"""
        decisions_file = self.project / "decisions.json"
        self.assertEqual(SYNC.load_decisions(None, self.releases), {})
        for frontend, asset in (("not-applicable", "applicable"), ("satisfied", "not-applicable")):
            with self.subTest(frontend=frontend, asset=asset):
                decisions = {LANGUAGE: "satisfied", FRONTEND: frontend, GO_ASSET: asset}
                decisions_file.write_text(json.dumps(decisions), encoding="utf-8")
                self.assertEqual(SYNC.load_decisions(decisions_file, self.releases), decisions)

    def test_load_decisions_rejects_wrong_types_unknown_keys_and_duplicate_entries(self):
        """拒绝跳过必选规则、混用资产与指令状态，以及存在歧义的输入。"""
        decisions_file = self.project / "decisions.json"
        invalid_decisions = (
            (LANGUAGE, "not-applicable"),
            (FRONTEND, "applicable"),
            (GO_ASSET, "satisfied"),
            (FRONTEND, None),
            ("1.8.0:unknown-rule", "satisfied"),
        )
        for key, decision in invalid_decisions:
            with self.subTest(key=key, decision=decision):
                decisions_file.write_text(json.dumps({key: decision}), encoding="utf-8")
                with self.assertRaises(SYNC.SyncError) as failure:
                    SYNC.load_decisions(decisions_file, self.releases)
                self.assertIn(key, str(failure.exception))

        decisions_file.write_text(
            f'{{"{FRONTEND}": "satisfied", "{FRONTEND}": "not-applicable"}}', encoding="utf-8",
        )
        with self.assertRaisesRegex(SYNC.SyncError, "JSON 字段重复"):
            SYNC.load_decisions(decisions_file, self.releases)

    def test_load_lock_accepts_published_states_and_rejects_downgrade_or_missing_history(self):
        """区分首次同步、已有锁、比模板更新的项目版本和历史清单缺项。"""
        self.assertEqual(SYNC.load_lock(None, self.releases), {"version": None, "applied": [], "assets": {}})
        published = lock_bytes("1.8.0", applied=(LANGUAGE,))
        self.assertEqual(SYNC.load_lock(published, self.releases), json.loads(published))
        major, minor, _patch = SYNC.version_tuple(self.releases.versions[-1])
        with self.assertRaisesRegex(SYNC.SyncError, "不能将项目降级"):
            SYNC.load_lock(lock_bytes(f"{major}.{minor + 1}.0"), self.releases)
        with self.assertRaisesRegex(SYNC.SyncError, "发布历史缺少项目已同步的版本"):
            SYNC.load_lock(lock_bytes("1.0.1"), self.releases)

    def test_load_lock_rejects_future_duplicate_or_asset_entries_in_applied(self):
        """项目锁只允许登记该版本之前实际发布的不同指令。"""
        invalid_locks = (
            ("1.7.0", (LANGUAGE,)),
            ("1.8.0", (LANGUAGE, LANGUAGE)),
            ("1.8.0", (GO_ASSET,)),
            ("1.8.0", ("1.8.0:unknown-rule",)),
        )
        for version, applied in invalid_locks:
            with self.subTest(version=version, applied=applied):
                with self.assertRaisesRegex(SYNC.SyncError, "无效的已应用变更"):
                    SYNC.load_lock(lock_bytes(version, applied), self.releases)

    def test_load_lock_rejects_unknown_or_future_asset_baselines(self):
        """只有到项目锁版本为止已发布且路径与摘要匹配的记录才能认领资产。"""
        asset = self.releases.changes[GO_ASSET]
        identifier = asset.fields["id"]
        baseline = {"path": asset.path, "sha256": asset.fields["sha256"]}
        published = lock_bytes("1.8.0", assets={identifier: baseline})
        self.assertEqual(SYNC.load_lock(published, self.releases)["assets"], {identifier: baseline})

        invalid_baselines = (
            ("1.3.0", baseline),
            ("1.8.0", {**baseline, "path": "agent-harness/scripts/custom-go.py"}),
            ("1.8.0", {**baseline, "sha256": "0" * 64}),
        )
        for version, entry in invalid_baselines:
            with self.subTest(version=version, entry=entry):
                with self.assertRaisesRegex(SYNC.SyncError, "缺少已发布的基线"):
                    SYNC.load_lock(lock_bytes(version, assets={identifier: entry}), self.releases)

    def test_require_ready_distinguishes_apply_and_record(self):
        """登记必须等资产写入完成，两个阶段均拦住冲突与缺少决定的变更。"""
        frontend = self.releases.changes[FRONTEND]
        asset = self.releases.changes[GO_ASSET]
        reviewed = [SYNC.PlannedChange(frontend, "not-applicable"), SYNC.PlannedChange(asset, "satisfied")]
        for recording in (False, True):
            with self.subTest(recording=recording):
                SYNC.require_ready(reviewed, recording=recording)
                blocked = [SYNC.PlannedChange(frontend, "review"), SYNC.PlannedChange(asset, "conflict")]
                with self.assertRaises(SYNC.SyncError) as failure:
                    SYNC.require_ready(blocked, recording=recording)
                self.assertIn(f"{FRONTEND} review", str(failure.exception))
                self.assertIn(f"{GO_ASSET} conflict", str(failure.exception))

        for status in ("add", "update", "remove"):
            with self.subTest(status=status):
                pending = [SYNC.PlannedChange(asset, status)]
                SYNC.require_ready(pending, recording=False)
                with self.assertRaises(SYNC.SyncError) as failure:
                    SYNC.require_ready(pending, recording=True)
                self.assertIn(f"{GO_ASSET} {status}", str(failure.exception))

    def test_record_stops_at_failed_project_check_and_keeps_the_lock(self):
        """同步、入口校验和目录检查中的任一失败都会停止登记。"""
        original = lock_bytes("1.7.0")
        self.lock.write_bytes(original)
        lock = SYNC.load_lock(original, self.releases)
        sync_script = self.project / "agent-harness/scripts/sync-codex.py"
        sync_script.parent.mkdir()
        sync_script.touch()
        commands = [
            [sys.executable, str(sync_script)],
            [sys.executable, str(sync_script), "--check"],
            [sys.executable, str(SCRIPT.with_name("check-layout.py")), str(self.project)],
        ]
        for failed_index, failed in enumerate(commands):
            with self.subTest(command=failed):
                results = [subprocess.CompletedProcess(command, 3 if index == failed_index else 0)
                           for index, command in enumerate(commands[:failed_index + 1])]
                with mock.patch.object(SYNC.subprocess, "run", side_effect=results) as run:
                    with self.assertRaisesRegex(SYNC.SyncError, "项目校验失败（退出码 3）"):
                        SYNC.record(self.project, self.releases, original, lock, {})
                self.assertEqual([call.args[0] for call in run.call_args_list], commands[:failed_index + 1])
                for call in run.call_args_list:
                    self.assertEqual(call.kwargs["cwd"], self.project)
                self.assertEqual(self.lock.read_bytes(), original)

    def test_record_preserves_a_lock_changed_while_checks_run(self):
        """项目锁在验收期间发生变化时，拒绝用旧的预览状态覆盖它。"""
        original = lock_bytes("1.7.0")
        concurrent = lock_bytes("1.7.0", applied=("1.7.0:design-documentation",))
        self.lock.write_bytes(original)
        lock = SYNC.load_lock(original, self.releases)
        pending = [SYNC.PlannedChange(self.releases.changes[LANGUAGE], "satisfied")]

        def verify_and_change_lock(_project):
            """模拟验收期间写入的新项目锁。

            Args:
                _project: 验收函数收到的目标项目目录。
            """
            self.lock.write_bytes(concurrent)

        with mock.patch.object(SYNC, "verify_project", side_effect=verify_and_change_lock):
            with mock.patch.object(SYNC, "plan", return_value=pending):
                with self.assertRaisesRegex(SYNC.SyncError, "同步期间.*发生变化，请重新预览"):
                    SYNC.record(self.project, self.releases, original, lock, {LANGUAGE: "satisfied"})
        self.assertEqual(self.lock.read_bytes(), concurrent)
