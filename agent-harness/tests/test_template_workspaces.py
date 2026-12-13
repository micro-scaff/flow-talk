"""验证模板升级保留 VS Code 单文件夹和多根工作区的设置。"""

import unittest

import test_template_sync


WORKSPACE_CHANGE = "1.11.0:vscode-test-file-nesting"
BASELINE_VERSION = "1.10.0"


class TemplateWorkspaceTests(unittest.TestCase):
    """使用正式模板包验证兼容两种工作区的登记流程。"""

    def setUp(self):
        """准备已登记旧版模板的隔离项目。"""
        self.fixture = test_template_sync.TemplateSyncTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.original_lock = self.fixture.seed_published_lock(BASELINE_VERSION)

    def record_workspace(self):
        """核对工作区验收决定的门槛，然后登记新版。"""
        skill = test_template_sync.SKILL
        preview = self.fixture.sync("preview", skill=skill)
        self.assertEqual(preview["currentVersion"], BASELINE_VERSION)
        self.assertEqual(self.fixture.states(preview)[WORKSPACE_CHANGE], "review")
        decisions = self.fixture.decisions_without_optional_features(preview)
        del decisions[WORKSPACE_CHANGE]

        blocked = self.fixture.sync("record", decisions, succeeds=False, skill=skill)
        self.assertIn(WORKSPACE_CHANGE, blocked)
        self.assertEqual(self.fixture.lock.read_bytes(), self.original_lock)

        decisions[WORKSPACE_CHANGE] = "satisfied"
        self.fixture.sync("record", decisions, skill=skill)
        lock = self.fixture.read_lock()
        self.assertEqual(lock["version"], preview["targetVersion"])
        self.assertIn(WORKSPACE_CHANGE, lock["applied"])

    def test_single_folder_can_keep_jsonc_settings(self):
        """允许直接打开单个文件夹时采用已有的 JSONC 设置。"""
        contents = (
            "{\n"
            "  // 工作区勾选默认折叠后仍保留编辑习惯\n"
            '  "editor.tabSize": 4,\n'
            '  "explorer.fileNesting.enabled": true,\n'
            '  "explorer.fileNesting.expand": false,\n'
            '  "explorer.fileNesting.patterns": {"*.ts": "${capture}.js, ${capture}.spec.ts"}\n'
            "}\n"
        )
        settings = self.fixture.write(self.fixture.project / ".vscode/settings.json", contents)

        self.record_workspace()

        self.assertEqual(settings.read_text(encoding="utf-8"), contents)

    def test_multi_root_can_keep_workspace_and_folder_settings_separate(self):
        """多根工作区无需项目根设置，各层配置随原有文件保留。"""
        workspace = (
            "{\n"
            '  "folders": [{"path": "client"}, {"path": "service"}],\n'
            "  // 默认折叠作用于整个窗口\n"
            '  "settings": {"explorer.fileNesting.expand": false, "editor.tabSize": 4}\n'
            "}\n"
        )
        client = (
            '{"explorer.fileNesting.enabled": true, '
            '"explorer.fileNesting.patterns": {"*.ts": "${capture}.js, ${capture}.spec.ts"}}\n'
        )
        service = (
            '{"explorer.fileNesting.enabled": true, '
            '"explorer.fileNesting.patterns": {"*.go": "${capture}_test.go"}}\n'
        )
        files = {
            "shared.code-workspace": workspace,
            "client/.vscode/settings.json": client,
            "service/.vscode/settings.json": service,
        }
        for relative, contents in files.items():
            self.fixture.write(self.fixture.project / relative, contents)

        self.record_workspace()

        self.assertFalse((self.fixture.project / ".vscode/settings.json").exists())
        for relative, contents in files.items():
            with self.subTest(path=relative):
                self.assertEqual((self.fixture.project / relative).read_text(encoding="utf-8"), contents)
