"""通过临时技能包和目标项目核对模板的发布、升级及失败恢复。"""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HARNESS = ROOT / "agent-harness"
SKILL = ROOT / "templates/skills/project-agent-generator"
TESTER_SOURCE = "agent-harness/agents/tester.md"
TESTER_CONFIG = ".codex/agents/tester.toml"
REQUIREMENTS_README = "docs/requirements/README.md"


class PublishedTemplateTests(unittest.TestCase):
    def test_checked_in_skill_matches_its_release(self):
        result = subprocess.run(
            [sys.executable, str(SKILL / "scripts/sync-template.py"), "check-release"], cwd=ROOT,
            encoding="utf-8", capture_output=True, timeout=15, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        publication = json.loads(result.stdout)
        self.assertEqual(publication["templateId"], "project-agent-generator")
        self.assertRegex(publication["version"], r"^[0-9]+\.[0-9]+\.[0-9]+$")


class TemplateSyncTests(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory(prefix="flow-talk template sync ")
        self.addCleanup(sandbox.cleanup)
        self.folder = Path(sandbox.name)
        self.skill = self.folder / "packaged skill"
        self.project = self.folder / "target project"
        self.lock = self.project / "agent-harness/template-lock.json"
        self.manifest = self.skill / "releases.json"
        self.releases = []

        (self.skill / "scripts").mkdir(parents=True)
        for name in ("sync-template.py", "check-layout.py"):
            shutil.copyfile(SKILL / "scripts" / name, self.skill / "scripts" / name)
        self.write(self.skill / "SKILL.md", "# Project agent generator\n")

        for path in (
            "agent-harness/README.md", "agent-harness/rules/project.md",
            "agent-harness/workflows/development.md", "agent-harness/workflows/logging.md",
            "log/reference/README.md", REQUIREMENTS_README,
        ):
            self.write(self.project / path, "# 项目约定\n")
        self.write(self.project / "AGENTS.md", "# 本地 Agent 规则\n")
        self.write(self.project / "agent-harness/agents/worker.md", "# 工作角色\n\n按工单执行。\n\n保留本地规则。\n")
        self.write(self.project / TESTER_SOURCE, "# 测试角色\n\n独立验证工单。\n\n运行项目验收。\n")
        self.write(self.project / "agent-harness/skills/local/SKILL.md", "# 本地技能\n")
        self.write(self.project / "agent-harness/hooks/codex.json", '{"hooks": {}}\n')
        for name in ("sync-codex.py", "run-log.py"):
            target = self.project / "agent-harness/scripts" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(HARNESS / "scripts" / name, target)

    def write(self, path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def invoke(self, *args, succeeds=True, skill=None):
        script = (skill or self.skill) / "scripts/sync-template.py"
        result = subprocess.run(
            [sys.executable, str(script), *args], cwd=self.folder,
            encoding="utf-8", capture_output=True, timeout=15, check=False,
        )
        self.assertEqual(result.returncode == 0, succeeds, (result.stdout, result.stderr))
        if not succeeds:
            self.assertTrue(result.stderr.strip(), result.stdout)
        return result

    def sync(self, command, decisions=None, succeeds=True, skill=None):
        args = [command, str(self.project)]
        if decisions is not None:
            path = self.write(self.folder / "decisions.json", json.dumps(decisions))
            args.extend(["--decisions", str(path)])
        result = self.invoke(*args, succeeds=succeeds, skill=skill)
        return json.loads(result.stdout) if succeeds else result.stderr

    def publish(self, version, *changes):
        digest = self.invoke("check-release", "--print-digest").stdout.strip()
        self.assertRegex(digest, r"^[a-f0-9]{64}$")
        self.releases.append({"version": version, "contentSha256": digest, "changes": changes})
        self.write(self.manifest, json.dumps({
            "schemaVersion": 1, "templateId": "project-agent-generator", "releases": self.releases,
        }))

    def instruction(self, change_id, operation="add", when=None):
        change = {
            "id": change_id, "kind": "instruction", "operation": operation,
            "path": "AGENTS.md", "instruction": "增量合并项目规则。", "verification": "核对保留原有规则。",
        }
        if when is not None:
            change["when"] = when
        return change

    def asset(self, change_id, content=None, operation="add", when=None):
        change = {
            "id": change_id, "kind": "asset", "operation": operation,
            "path": f"agent-harness/assets/{change_id}.txt",
            "instruction": "同步受管文件。", "verification": "核对实际文件内容。",
        }
        if content is not None:
            source = f"assets/{change_id}.txt"
            self.write(self.skill / source, content)
            change.update(source=source, sha256=hashlib.sha256(content.encode()).hexdigest())
        if when is not None:
            change["when"] = when
        return change

    def states(self, preview):
        return {change["key"]: change["status"] for change in preview["changes"]}

    def read_lock(self):
        return json.loads(self.lock.read_text(encoding="utf-8"))

    def seed_published_lock(self, version):
        releases = json.loads((SKILL / "releases.json").read_text(encoding="utf-8"))["releases"]
        applied = []
        for release in releases:
            applied.extend(f"{release['version']}:{change['id']}" for change in release["changes"]
                           if change["kind"] == "instruction" and "when" not in change)
            if release["version"] == version:
                break
        else:
            self.fail(f"缺少用于测试的模板版本 {version}")
        return self.write(self.lock, json.dumps({
            "schemaVersion": 1, "templateId": "project-agent-generator",
            "version": version, "applied": applied, "assets": {},
        })).read_bytes()

    def decisions_without_optional_features(self, preview):
        return {change["key"]: "not-applicable" if "when" in change else "satisfied"
                for change in preview["changes"] if change["status"] == "review"}

    def test_published_initial_sync_reconsiders_frontend_at_the_same_version(self):
        """首次登记实际发布包后，同版重新核对新增前端项目适用的规则。"""
        chinese_skill_files = {
            "SKILL.md": (
                "---\nname: project-checks\ndescription: 运行项目检查。\n---\n\n"
                "# 项目检查\n\n按[验收步骤](references/checks.md)运行检查。\n"
            ),
            "references/checks.md": "# 验收步骤\n\n运行项目已有的检查命令。\n",
            "agents/openai.yaml": (
                'interface:\n  display_name: "项目检查"\n  short_description: "运行项目已有的检查"\n'
                '  default_prompt: "使用 $project-checks 核对项目检查。"\n'
            ),
        }
        skill_source = self.project / "agent-harness/skills/project-checks"
        published_skill = self.project / ".agents/skills/project-checks"
        for relative, content in chinese_skill_files.items():
            self.write(skill_source / relative, content)
        vendor_text = "---\nname: vendor-check\ndescription: Run vendor checks.\n---\n\n# Vendor checks\n"
        vendor_skill = self.write(self.project / ".agents/skills/vendor-check/SKILL.md", vendor_text)
        custom_hook = {"type": "command", "command": "echo local"}
        custom_hooks = {"hooks": {"Stop": [{"hooks": [custom_hook]}]}}
        hooks = self.write(self.project / ".codex/hooks.json", json.dumps(custom_hooks))

        initial_preview = self.sync("preview", skill=SKILL)
        self.assertIsNone(initial_preview["currentVersion"])
        self.assertFalse(self.lock.exists())
        language_key = "1.8.0:generated-skill-language"
        self.assertEqual(self.states(initial_preview)[language_key], "review")
        frontend_keys = [change["key"] for change in initial_preview["changes"] if change["id"] == "frontend-rules"]
        self.assertIn("1.8.0:frontend-rules", frontend_keys)
        decisions = self.decisions_without_optional_features(initial_preview)
        without_language = decisions.copy()
        del without_language[language_key]
        error = self.sync("record", without_language, succeeds=False, skill=SKILL)
        self.assertIn(f"{language_key} review", error)
        self.assertFalse(self.lock.exists())
        self.assertFalse((self.project / TESTER_CONFIG).exists())
        self.assertFalse(published_skill.exists() or published_skill.is_symlink())

        applied_states = self.states(self.sync("apply", decisions, skill=SKILL))
        self.assertFalse(self.lock.exists())
        for key in frontend_keys:
            self.assertEqual(applied_states[key], "not-applicable", key)

        self.sync("record", decisions, skill=SKILL)
        initial_lock = self.read_lock()
        self.assertEqual(initial_lock["version"], initial_preview["targetVersion"])
        self.assertIn(language_key, initial_lock["applied"])
        self.assertTrue(set(frontend_keys).isdisjoint(initial_lock["applied"]))
        self.assertEqual(initial_lock["assets"], {})
        tester_config = (self.project / TESTER_CONFIG).read_text(encoding="utf-8")
        self.assertIn('name = "tester"', tester_config)
        self.assertIn("运行项目验收。", tester_config)
        self.assertEqual(published_skill.resolve(), skill_source.resolve())
        for relative, content in chinese_skill_files.items():
            with self.subTest(skill_file=relative):
                self.assertEqual((published_skill / relative).read_text(encoding="utf-8"), content)
        self.assertEqual(vendor_skill.read_text(encoding="utf-8"), vendor_text)
        self.assertEqual(json.loads(hooks.read_text(encoding="utf-8")), custom_hooks)

        self.write(self.project / "package.json", '{"name": "frontend-fixture", "private": true}')
        self.write(self.project / "index.html", '<script type="module" src="./src/main.js"></script>\n')
        self.write(self.project / "src/main.js", 'document.title = "项目示例";\n')
        previous_lock = self.lock.read_bytes()
        pending_decisions = {key: status for key, status in decisions.items() if key not in frontend_keys}
        frontend_preview = self.sync("preview", pending_decisions, skill=SKILL)
        self.assertEqual(frontend_preview["currentVersion"], initial_lock["version"])
        self.assertEqual(frontend_preview["targetVersion"], initial_lock["version"])
        pending_states = self.states(frontend_preview)
        for key in frontend_keys:
            self.assertEqual(pending_states[key], "review", key)
        error = self.sync("record", pending_decisions, succeeds=False, skill=SKILL)
        for key in frontend_keys:
            self.assertIn(key, error)
        self.assertEqual(self.lock.read_bytes(), previous_lock)

        # CLI 根据调用方提供的验收决定登记前端规则。
        verified_decisions = {**pending_decisions, **dict.fromkeys(frontend_keys, "satisfied")}
        self.sync("apply", verified_decisions, skill=SKILL)
        self.assertEqual(self.lock.read_bytes(), previous_lock)
        self.sync("record", verified_decisions, skill=SKILL)
        final_lock = self.read_lock()
        self.assertEqual(final_lock["version"], initial_lock["version"])
        self.assertEqual(set(final_lock["applied"]), set(initial_lock["applied"]) | set(frontend_keys))
        self.assertEqual(final_lock["assets"], initial_lock["assets"])
        recorded_bytes = self.lock.read_bytes()
        modified = self.lock.stat().st_mtime_ns
        self.sync("record", verified_decisions, skill=SKILL)
        self.assertEqual(self.lock.read_bytes(), recorded_bytes)
        self.assertEqual(self.lock.stat().st_mtime_ns, modified)

    def test_published_upgrade_requires_tester_and_preserves_project_instructions(self):
        old_lock = self.seed_published_lock("1.0.0")
        source = self.project / TESTER_SOURCE
        config = self.project / TESTER_CONFIG
        source.unlink()

        preview = self.sync("preview", skill=SKILL)
        self.assertEqual(preview["currentVersion"], "1.0.0")
        tester_key = "1.1.0:tester-role"
        self.assertEqual(self.states(preview).get(tester_key), "review")
        tester = next(change for change in preview["changes"] if change["key"] == tester_key)
        self.assertEqual((tester["kind"], tester["path"]), ("instruction", TESTER_SOURCE))
        self.sync("preview", {tester_key: "not-applicable"}, succeeds=False, skill=SKILL)
        decisions = self.decisions_without_optional_features(preview)
        self.sync("apply", decisions, skill=SKILL)
        self.assertIn(TESTER_SOURCE, self.sync("record", decisions, succeeds=False, skill=SKILL))
        self.assertEqual(self.lock.read_bytes(), old_lock)
        self.assertFalse(config.exists())

        local_text = "# 项目专用测试角色\n\n独立验收工单。\n\n执行项目专用回归检查。\n"
        self.write(source, local_text)
        layout = subprocess.run(
            [sys.executable, str(SKILL / "scripts/check-layout.py"), str(self.project)], cwd=self.project,
            encoding="utf-8", capture_output=True, timeout=15, check=False,
        )
        self.assertNotEqual(layout.returncode, 0)
        self.assertIn(TESTER_CONFIG, layout.stderr)

        self.sync("record", decisions, skill=SKILL)
        lock = self.read_lock()
        self.assertEqual(lock["version"], preview["targetVersion"])
        self.assertIn(tester_key, lock["applied"])
        self.assertEqual(source.read_text(encoding="utf-8"), local_text)
        generated_text = config.read_text(encoding="utf-8")
        self.assertIn('name = "tester"', generated_text)
        self.assertIn("执行项目专用回归检查。", generated_text)
        tracked = (self.lock, source, config)
        modified = [path.stat().st_mtime_ns for path in tracked]
        self.sync("record", decisions, skill=SKILL)
        self.assertEqual([path.stat().st_mtime_ns for path in tracked], modified)

    def test_published_upgrade_requires_requirements_readme_and_preserves_project_docs(self):
        old_lock = self.seed_published_lock("1.2.0")
        readme = self.project / REQUIREMENTS_README
        readme.unlink()
        requirement_text = "# 消息撤回\n\n## 验收条件\n\n只有发件人可以撤回本人消息。\n"
        requirement = self.write(readme.with_name("消息撤回.md"), requirement_text)

        preview = self.sync("preview", skill=SKILL)
        self.assertEqual(preview["currentVersion"], "1.2.0")
        key = "1.3.0:requirements-documentation"
        self.assertEqual(self.states(preview).get(key), "review")
        change = next(change for change in preview["changes"] if change["key"] == key)
        self.assertEqual((change["kind"], change["operation"], change["path"]),
                         ("instruction", "add", REQUIREMENTS_README))
        self.sync("preview", {key: "not-applicable"}, succeeds=False, skill=SKILL)
        decisions = self.decisions_without_optional_features(preview)
        self.sync("apply", decisions, skill=SKILL)
        error = self.sync("record", decisions, succeeds=False, skill=SKILL)
        self.assertIn(REQUIREMENTS_README, error)
        self.assertEqual(self.lock.read_bytes(), old_lock)
        self.assertFalse(readme.exists())
        self.assertEqual(requirement.read_text(encoding="utf-8"), requirement_text)

        readme_text = "# 项目需求\n\n- [消息撤回](消息撤回.md)\n"
        self.write(readme, readme_text)
        self.sync("record", decisions, skill=SKILL)
        lock = self.read_lock()
        self.assertEqual(lock["version"], preview["targetVersion"])
        self.assertIn(key, lock["applied"])
        self.assertEqual(readme.read_text(encoding="utf-8"), readme_text)
        self.assertEqual(requirement.read_text(encoding="utf-8"), requirement_text)
        tracked = (self.lock, readme, requirement)
        modified = [path.stat().st_mtime_ns for path in tracked]
        self.sync("record", decisions, skill=SKILL)
        self.assertEqual([path.stat().st_mtime_ns for path in tracked], modified)

    def test_published_upgrade_waits_for_skill_language_and_applicable_frontend_checks(self):
        """核对新版中文规则必选、前端规则按需，并保留原有英文技能。"""
        old_lock = self.seed_published_lock("1.7.0")
        language_key = "1.8.0:generated-skill-language"
        frontend_key = "1.8.0:frontend-rules"
        local_text = "---\nname: local\ndescription: Run local checks.\n---\n\n# Local checks\n"
        local_skill = self.write(self.project / "agent-harness/skills/local/SKILL.md", local_text)

        preview = self.sync("preview", skill=SKILL)
        self.assertEqual(preview["currentVersion"], "1.7.0")
        states = self.states(preview)
        self.assertEqual(states.get(language_key), "review")
        self.assertEqual(states.get(frontend_key), "review")
        self.sync("preview", {language_key: "not-applicable"}, succeeds=False, skill=SKILL)
        without_frontend = self.sync("preview", {frontend_key: "not-applicable"}, skill=SKILL)
        self.assertEqual(self.states(without_frontend)[frontend_key], "not-applicable")

        self.write(self.project / "package.json", '{"name": "frontend-fixture", "private": true}')
        self.write(self.project / "src/main.js", "export const ready = true;\n")
        decisions = self.decisions_without_optional_features(preview)
        for change in preview["changes"]:
            if change["id"] == "frontend-rules":
                decisions[change["key"]] = "satisfied"
        del decisions[language_key]
        del decisions[frontend_key]
        error = self.sync("record", decisions, succeeds=False, skill=SKILL)
        self.assertIn(language_key, error)
        self.assertIn(frontend_key, error)
        self.assertEqual(self.lock.read_bytes(), old_lock)

        decisions[language_key] = "satisfied"
        error = self.sync("record", decisions, succeeds=False, skill=SKILL)
        self.assertIn(frontend_key, error)
        self.assertEqual(self.lock.read_bytes(), old_lock)

        decisions[frontend_key] = "satisfied"
        self.sync("record", decisions, skill=SKILL)
        lock = self.read_lock()
        self.assertEqual(lock["version"], preview["targetVersion"])
        self.assertIn(language_key, lock["applied"])
        self.assertIn(frontend_key, lock["applied"])
        generated_skill = self.project / ".agents/skills/local/SKILL.md"
        self.assertEqual(generated_skill.resolve(), local_skill.resolve())
        self.assertEqual(generated_skill.read_text(encoding="utf-8"), local_text)
        modified = self.lock.stat().st_mtime_ns
        self.sync("record", decisions, skill=SKILL)
        self.assertEqual(self.lock.stat().st_mtime_ns, modified)

    def test_legacy_project_protects_local_conflicts_and_recognizes_historical_asset(self):
        settings = self.asset("settings", "原版模板\n")
        self.publish("1.0.0", settings)
        self.publish("1.1.0", self.asset("settings", "新版模板\n", "update"))
        local = self.write(self.project / settings["path"], "项目自定义\n")

        preview = self.sync("preview")
        self.assertIsNone(preview["currentVersion"])
        self.assertEqual(preview["targetVersion"], "1.1.0")
        self.assertEqual(self.states(preview), {"1.1.0:settings": "conflict"})
        self.sync("apply", succeeds=False)
        self.assertEqual(local.read_text(encoding="utf-8"), "项目自定义\n")
        self.assertFalse(self.lock.exists())

        local.write_text("原版模板\n", encoding="utf-8")
        self.assertEqual(self.states(self.sync("preview")), {"1.1.0:settings": "update"})
        self.sync("apply")
        self.assertEqual(local.read_text(encoding="utf-8"), "新版模板\n")
        self.assertFalse(self.lock.exists())
        custom_hooks = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo local"}]}]}}
        hooks = self.write(self.project / ".codex/hooks.json", json.dumps(custom_hooks))
        self.sync("record")
        self.assertEqual(self.read_lock()["version"], "1.1.0")
        self.assertEqual((self.project / "AGENTS.md").read_text(encoding="utf-8"), "# 本地 Agent 规则\n")
        self.assertEqual(json.loads(hooks.read_text(encoding="utf-8")), custom_hooks)
        log_paths = sorted((self.project / "log/compile").glob("*.jsonl"))
        modes = [json.loads(line)["mode"] for path in log_paths
                 for line in path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(modes, ["sync", "check"])

    def test_skip_releases_and_retry_after_failed_layout_preserving_the_old_lock(self):
        revision = self.asset("revision", "原内容\n")
        obsolete = self.asset("obsolete", "将移除\n")
        self.publish("1.0.0", revision, obsolete, self.instruction("base"))
        self.sync("apply", {"1.0.0:base": "satisfied"})
        self.sync("record", {"1.0.0:base": "satisfied"})
        old_lock = self.lock.read_bytes()
        old_skill = self.folder / "previous template"
        shutil.copytree(self.skill, old_skill)

        intermediate = self.asset("revision", "第二版\n", "update")
        self.publish("1.2.0", intermediate, self.instruction("review"))
        self.sync("apply", {"1.2.0:review": "satisfied"})
        self.assertEqual((self.project / intermediate["path"]).read_text(encoding="utf-8"), "第二版\n")
        self.assertEqual(self.lock.read_bytes(), old_lock)

        revised = self.asset("revision", "第三版\n", "update")
        added = self.asset("extra", "新增\n")
        (self.skill / obsolete["source"]).unlink()
        self.publish("1.10.0", revised, added, self.asset("obsolete", operation="remove"),
                     self.instruction("review", "update"))

        preview = self.sync("preview")
        self.assertEqual(preview["currentVersion"], "1.0.0")
        self.assertEqual(preview["targetVersion"], "1.10.0")
        self.assertEqual([change["key"] for change in preview["changes"] if change["status"] == "review"],
                         ["1.2.0:review", "1.10.0:review"])
        states = self.states(preview)
        states.pop("1.0.0:base", None)
        self.assertEqual(states, {
            "1.2.0:review": "review", "1.10.0:review": "review", "1.10.0:revision": "update",
            "1.10.0:extra": "add", "1.10.0:obsolete": "remove",
        })
        decisions = {"1.2.0:review": "satisfied", "1.10.0:review": "satisfied"}
        self.sync("record", decisions, succeeds=False)
        obsolete_file = self.project / obsolete["path"]
        obsolete_file.write_text("本地定制\n", encoding="utf-8")
        self.assertEqual(self.states(self.sync("preview", decisions))["1.10.0:obsolete"], "conflict")
        self.sync("apply", decisions, succeeds=False)
        self.assertEqual(obsolete_file.read_text(encoding="utf-8"), "本地定制\n")
        self.assertFalse((self.project / added["path"]).exists())
        obsolete_file.write_text("将移除\n", encoding="utf-8")
        self.sync("apply", decisions)
        revision_file = self.project / revised["path"]
        added_file = self.project / added["path"]
        self.assertEqual(revision_file.read_text(encoding="utf-8"), "第三版\n")
        self.assertEqual(added_file.read_text(encoding="utf-8"), "新增\n")
        self.assertFalse(obsolete_file.exists())
        self.assertEqual(self.lock.read_bytes(), old_lock)

        layout_file = self.project / "log/reference/README.md"
        layout_file.unlink()
        self.assertIn("log/reference/README.md", self.sync("record", decisions, succeeds=False))
        self.assertEqual(self.lock.read_bytes(), old_lock)
        self.write(layout_file, "# 历史记录\n")
        self.sync("apply", decisions)
        self.sync("record", decisions)
        lock = self.read_lock()
        self.assertEqual(lock["version"], "1.10.0")
        self.assertCountEqual(lock["applied"], ["1.0.0:base", "1.2.0:review", "1.10.0:review"])
        self.assertEqual(lock["assets"], {
            item["id"]: {"path": item["path"], "sha256": item["sha256"]} for item in (revised, added)
        })
        tracked = (self.lock, revision_file, added_file)
        modified = [path.stat().st_mtime_ns for path in tracked]
        self.sync("apply")
        self.sync("record")
        self.assertEqual([path.stat().st_mtime_ns for path in tracked], modified)
        self.sync("preview", succeeds=False, skill=old_skill)
        self.assertEqual(self.read_lock(), lock)

    def test_conditional_changes_can_apply_later_at_the_same_version(self):
        go_asset = self.asset("go-check", "Go 检查文件\n", when="项目包含 go.mod")
        self.publish("1.0.0", self.instruction("go-rule", when="项目包含 go.mod"), go_asset)
        self.assertEqual(set(self.states(self.sync("preview")).values()), {"review"})
        omitted = {"1.0.0:go-rule": "not-applicable", "1.0.0:go-check": "not-applicable"}
        self.sync("record", omitted)
        self.assertEqual(self.read_lock()["applied"], [])
        self.assertEqual(self.read_lock()["assets"], {})
        self.assertFalse((self.project / go_asset["path"]).exists())

        go_module = self.write(self.project / "go.mod", "module example.test/template\n")
        applicable = {"1.0.0:go-rule": "satisfied", "1.0.0:go-check": "applicable"}
        preview = self.sync("preview", applicable)
        self.assertEqual(preview["currentVersion"], preview["targetVersion"])
        self.assertEqual(self.states(preview), {"1.0.0:go-rule": "satisfied", "1.0.0:go-check": "add"})
        self.sync("apply", applicable)
        self.sync("record", applicable)
        self.assertEqual(self.read_lock()["applied"], ["1.0.0:go-rule"])
        self.assertEqual(self.read_lock()["assets"]["go-check"]["sha256"], go_asset["sha256"])

        go_module.unlink()
        local_script = self.write(self.project / go_asset["path"], "项目自行修改\n")
        skipped_asset = {"1.0.0:go-check": "not-applicable"}
        lock_before = self.lock.read_bytes()
        self.assertEqual(self.states(self.sync("preview", skipped_asset))["1.0.0:go-check"], "not-applicable")
        self.sync("record", skipped_asset)
        self.assertEqual(local_script.read_text(encoding="utf-8"), "项目自行修改\n")
        self.assertEqual(self.lock.read_bytes(), lock_before)

        self.write(go_module, "module example.test/template\n")
        self.assertEqual(self.states(self.sync("preview", applicable))["1.0.0:go-check"], "conflict")
        self.sync("record", applicable, succeeds=False)
        self.assertEqual(self.lock.read_bytes(), lock_before)

    def test_release_checks_reject_undeclared_content_changes(self):
        self.publish("1.0.0", self.instruction("base"))
        json.loads(self.invoke("check-release").stdout)
        self.write(self.skill / "references/new.md", "# 模板新增内容\n")
        self.invoke("check-release", succeeds=False)
        self.sync("preview", succeeds=False)
        self.assertFalse(self.lock.exists())

    def test_cannot_write_assets_through_an_external_project_link(self):
        item = self.asset("new", "新增内容\n")
        self.publish("1.0.0", item)
        outside = self.folder / "outside project"
        outside.mkdir()
        asset_parent = (self.project / item["path"]).parent
        asset_parent.symlink_to(outside, target_is_directory=True)
        self.sync("apply", succeeds=False)
        self.assertEqual(list(outside.iterdir()), [])
        self.assertTrue(asset_parent.is_symlink())
        self.assertFalse(self.lock.exists())
