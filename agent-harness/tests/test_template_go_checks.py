"""用隔离 Go 模块验证模板的测试、静态检查与指定文件检查。"""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


CHECKER = (
    Path(__file__).resolve().parents[2]
    / "templates/skills/project-agent-generator/assets/check-go.py"
)


@unittest.skipUnless(shutil.which("go") and shutil.which("gofmt"), "需要可用的 Go 工具链")
class TemplateGoCheckTests(unittest.TestCase):
    """验证 Go 检查入口的执行结果和文件边界。"""

    @classmethod
    def setUpClass(cls):
        """准备隔离的 Go 编译缓存和离线工具环境。"""
        cache = tempfile.TemporaryDirectory(prefix="template-go-cache-")
        cls.addClassCleanup(cache.cleanup)
        cls.environment = {
            **os.environ,
            "GO111MODULE": "on",
            "GOCACHE": cache.name,
            "GOENV": "off",
            "GOFLAGS": "",
            "GOPROXY": "off",
            "GOSUMDB": "off",
            "GOTOOLCHAIN": "local",
            "GOWORK": "off",
        }
        cls.environment.pop("GOOS", None)
        cls.environment.pop("GOARCH", None)

    def setUp(self):
        """为每个用例准备独立的无依赖模块。"""
        module = tempfile.TemporaryDirectory(prefix="template-go-module-")
        self.addCleanup(module.cleanup)
        self.module = Path(module.name)
        self.write("go.mod", "module example.test/fixture\n")

    def write(self, relative, content):
        """在临时模块内写入一个测试文件。

        @param relative 文件相对于模块根的路径。
        @param content 要写入的文本。
        @returns 写入的绝对路径。
        """
        path = self.module / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def check(self, *arguments, flags="", succeeds=True):
        """运行实际 Go 检查入口并验证退出状态。

        @param arguments 检查脚本的命令行参数。
        @param flags 目标模块使用的 Go 命令行标志。
        @param succeeds 预期检查全部通过时为 True。
        @returns 捕获了输出的进程结果。
        """
        result = subprocess.run(
            [sys.executable, "-B", str(CHECKER), *arguments],
            cwd=self.module,
            env={**self.environment, "GOFLAGS": flags},
            encoding="utf-8",
            capture_output=True,
            timeout=90,
        )
        self.assertEqual(result.returncode == 0, succeeds, (result.stdout, result.stderr))
        return result

    def test_go_test_requires_a_passed_leaf(self):
        """区分顶层用例、子用例、父级汇总、筛选无匹配和真实失败。"""
        self.write("fixture_test.go", """package fixture
import "testing"
func TestDirect(t *testing.T) {}
func TestSkipped(t *testing.T) { t.Skip("skip") }
func TestFailed(t *testing.T) { t.Error("real failure") }
func TestParent(t *testing.T) {
    t.Run("skip/child", func(t *testing.T) { t.Skip("skip") })
    t.Run("actual", func(t *testing.T) {})
}
""")
        for selection, succeeds in (
            ("^TestDirect$", True),
            ("^TestParent$/^actual$", True),
            ("^TestParent$/^skip$", False),
            ("^TestParent$/^missing$", False),
            ("^TestSkipped$", False),
        ):
            with self.subTest(selection=selection):
                result = self.check("--check", "test", flags=f"-run={selection}", succeeds=succeeds)
                if not succeeds:
                    self.assertIn("没有执行通过的测试用例", result.stderr)
        failed = self.check("--check", "test", flags="-run=^TestDirect$|^TestFailed$", succeeds=False)
        self.assertIn("real failure", failed.stdout)

    def test_no_match_warning_stays_with_its_package(self):
        """一个包筛选无匹配时保留其他包中真实通过的用例。"""
        self.write("parents/group_test.go", """package parents
import "testing"
func TestGroup(t *testing.T) { t.Run("child", func(t *testing.T) {}) }
""")
        self.write("passing/direct_test.go", """package passing
import "testing"
func TestDirect(t *testing.T) {}
""")
        result = self.check("--check", "test", flags="-run=^TestGroup$/^missing$|^TestDirect$ -cpu=1,2")
        self.assertIn("no tests to run", result.stdout)
        self.assertIn("--- PASS: TestDirect", result.stdout)

    def test_go_test_and_vet_follow_mirror_build_constraints(self):
        """检查标签关闭和开启的镜像包，并保留活跃包的实际编译错误。"""
        self.write("fixture_test.go", """package fixture
import "testing"
func TestBase(t *testing.T) {}
""")
        tagged = "__test__/integration/tagged_test.go"
        content = """//go:build integration

package integration
import "testing"
func TestTagged(t *testing.T) {}
"""
        self.write(tagged, content)
        default = self.check("--check", "test", "--check", "vet")
        self.assertNotIn("TestTagged", default.stdout)
        enabled = self.check("--check", "test", "--check", "vet", flags="-tags=integration")
        self.assertIn("--- PASS: TestTagged", enabled.stdout)

        self.write(tagged, content + "var _ = missingSymbol\n")
        self.check("--check", "test", "--check", "vet")
        for check in ("test", "vet"):
            with self.subTest(check=check):
                bad = self.check("--check", check, flags="-tags=integration", succeeds=False)
                self.assertIn("undefined: missingSymbol", bad.stdout + bad.stderr)

    def test_go_mirror_keeps_real_load_errors(self):
        """活跃镜像包的加载错误不能当作标签排除。"""
        self.write("fixture_test.go", "package fixture\nimport \"testing\"\nfunc TestBase(t *testing.T) {}\n")
        self.write("__test__/broken/broken_test.go", "package\n")
        for check in ("test", "vet"):
            with self.subTest(check=check):
                bad = self.check("--check", check, succeeds=False)
                self.assertIn("broken_test.go", bad.stdout + bad.stderr)

    def test_go_file_note_handles_spdx_and_license_blocks(self):
        """接受混合或分块的用途说明，拒绝只有许可证的文件。"""
        for name, header, valid in (
            ("mixed", "/**\n * SPDX-License-Identifier: MIT\n * 处理消息。\n */\n", True),
            ("split", "// SPDX-License-Identifier: MIT\n\n/**\n * 处理消息。\n */\n", True),
            ("spdx", "/**\n * SPDX-License-Identifier: MIT\n */\n", False),
            ("license", "/**\n * Permission is hereby granted, free of charge, to any person obtaining a copy\n"
             " * of this software and associated documentation files.\n */\n", False),
        ):
            with self.subTest(name=name):
                path = f"{name}.go"
                self.write(path, header + "\npackage fixture\n")
                result = self.check("--check", "comments", "--file", path, succeeds=valid)
                if not valid:
                    self.assertIn("缺少文件头注释", result.stderr)

    def test_file_scope_handles_explicit_and_default_sources(self):
        """显式启用文件范围后，检查所选文件及默认扫描不包含的路径。"""
        valid = "/**\n * 处理消息。\n */\n\npackage fixture\n"
        self.write("current.go", valid)
        self.write("testdata/sample.go", valid)
        self.write("history.go", "package fixture\nfunc Old( ){ }\n")
        scoped = self.check(
            "--check", "format", "--check", "comments", "--file", "./current.go",
            "--file", "testdata/sample.go", "--file", "current.go",
        )
        self.assertNotIn("history.go", scoped.stdout + scoped.stderr)
        default = self.check("--check", "format", "--check", "comments", succeeds=False)
        self.assertIn("history.go", default.stdout + default.stderr)

        self.write("testdata/sample.go", "package fixture\nfunc Sample( ){ }\n")
        invalid = self.check("--check", "format", "--check", "comments", "--file", "testdata/sample.go", succeeds=False)
        self.assertIn("testdata/sample.go", invalid.stdout)
        self.assertIn("testdata/sample.go", invalid.stderr)

    def test_file_scope_rejects_invalid_boundaries(self):
        """校验相对路径、普通文件、单模块和嵌套模块边界。"""
        path = self.write("current.go", "package fixture\n")
        self.write("notes.txt", "notes\n")
        self.write("nested/go.mod", "module example.test/nested\n")
        self.write("nested/other.go", "package nested\n")
        (self.module / "alias.go").symlink_to(path)
        for value in (str(path), "../current.go", "missing.go", "notes.txt", "alias.go", "nested/other.go"):
            with self.subTest(value=value):
                result = self.check("--check", "format", "--file", value, succeeds=False)
                self.assertIn("--file", result.stderr)
        result = self.check("--check", "format", "--module", ".", "--module", "nested",
                            "--file", "current.go", succeeds=False)
        self.assertIn("只支持一个 Go 模块", result.stderr)

    def test_file_scope_does_not_limit_go_test(self):
        """指定文件时，模块业务测试仍验证整个实际测试范围。"""
        self.write("current.go", "package fixture\n")
        self.write("fixture_test.go", "package fixture\nimport \"testing\"\n"
                   "func TestOutsideScope(t *testing.T) { t.Error(\"module failure\") }\n")
        result = self.check("--check", "format", "--file", "current.go", "--check", "test", succeeds=False)
        self.assertIn("module failure", result.stdout)
