import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from test_link_user_skills import ROOT, SCRIPT, load_linker


JUNCTION = ["--junction"] if os.name == "nt" else []
WRAPPER = ROOT / "scripts" / "sync-skills.ps1"
POWERSHELL = shutil.which("pwsh") or shutil.which("powershell")


def snapshot(base: Path) -> dict:
    """Arbol completo sin seguir enlaces."""
    result = {}
    pending = [base]
    linker = load_linker()
    while pending:
        for path in pending.pop().iterdir():
            key = path.relative_to(base).as_posix()
            if linker.is_link_like(path):
                result[key] = os.readlink(path)
            elif path.is_dir():
                result[key] = "dir"
                pending.append(path)
            else:
                result[key] = path.read_bytes()
    return result


class SyncSkillsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.linker = load_linker()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        (self.home / ".claude").mkdir()
        (self.home / ".codex").mkdir()
        self.addCleanup(self.drop_links)

    def drop_links(self) -> None:
        # Quita los enlaces antes del borrado recursivo para no tocar el repo.
        for directory in self.home.glob("**/skills"):
            for path in directory.iterdir():
                if self.linker.is_link_like(path):
                    path.unlink() if path.is_symlink() else os.rmdir(path)

    def run_tool(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            code = self.linker.main(["--home", str(self.home), *args])
        return code, out.getvalue()

    def install(self, provider: str, *args: str) -> tuple[int, str]:
        return self.run_tool("--provider", provider, "--plugin", "core", *JUNCTION, *args)

    def link(self, destination: Path, source: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        item = self.linker.LinkItem(destination.name, source, destination)
        self.linker.create_link(item, junction=os.name == "nt")

    def test_audit_and_dry_run_do_not_write(self) -> None:
        before = snapshot(self.home)
        code, out = self.run_tool("--audit")
        self.assertEqual(0, code, out)
        self.assertIn("== claude", out)
        self.assertIn("== codex", out)
        self.assertIn("falta", out)
        code, out = self.install("all", "--dry-run")
        self.assertEqual(0, code, out)
        self.assertIn("PLAN-", out)
        self.assertEqual(before, snapshot(self.home))
        self.assertNotIn(str(self.home), out)
        self.assertNotIn(str(ROOT), out)

    def test_install_is_idempotent_and_removable(self) -> None:
        code, out = self.install("all")
        self.assertEqual(0, code, out)
        source = ROOT / "plugins" / "core" / "skills" / "debug"
        claude = self.home / ".claude" / "skills" / "debug"
        codex = self.home / ".agents" / "skills" / "debug"
        self.assertTrue(self.linker.same_link(claude, source))
        self.assertTrue(self.linker.same_link(codex, source))
        first = snapshot(self.home)
        code, out = self.install("all")
        self.assertEqual(0, code, out)
        self.assertNotIn("LINK ", out)
        self.assertNotIn("JUNCTION ", out)
        self.assertEqual(first, snapshot(self.home))
        code, out = self.install("all", "--remove")
        self.assertEqual(0, code, out)
        self.assertFalse(os.path.lexists(claude))
        self.assertTrue((source / "SKILL.md").is_file())

    def test_copies_and_foreign_entries_are_preserved(self) -> None:
        skills = self.home / ".claude" / "skills"
        shutil.copytree(ROOT / "plugins" / "core" / "skills" / "debug", skills / "debug")
        (skills / "plan").mkdir()
        (skills / "plan" / "SKILL.md").write_text("propio", encoding="utf-8")
        code, out = self.install("claude")
        self.assertEqual(1, code, out)
        self.assertRegex(out, r"copia +debug")
        self.assertRegex(out, r"ajeno +plan")
        self.assertFalse(self.linker.is_link_like(skills / "debug"))
        self.assertEqual("propio", (skills / "plan" / "SKILL.md").read_text(encoding="utf-8"))
        code, _ = self.install("claude", "--remove")
        self.assertEqual(1, code)
        self.assertTrue((skills / "debug" / "SKILL.md").is_file())

    def test_legacy_codex_link_is_not_duplicated(self) -> None:
        source = ROOT / "plugins" / "core" / "skills" / "debug"
        self.link(self.home / ".codex" / "skills" / "debug", source)
        code, out = self.install("codex")
        self.assertEqual(0, code, out)
        self.assertRegex(out, r"heredado +debug")
        self.assertFalse(os.path.lexists(self.home / ".agents" / "skills" / "debug"))
        self.link(self.home / ".agents" / "skills" / "debug", source)
        code, out = self.run_tool("--audit", "--provider", "codex")
        self.assertEqual(1, code)
        self.assertRegex(out, r"duplicado +debug")

    def test_broken_links_are_reported_and_kept(self) -> None:
        gone = self.home / "gone"
        gone.mkdir()
        skills = self.home / ".claude" / "skills"
        self.link(skills / "debug", gone)
        self.link(skills / "otra", gone)
        gone.rmdir()
        code, out = self.install("claude")
        self.assertEqual(1, code, out)
        self.assertRegex(out, r"roto +debug")
        self.assertRegex(out, r"roto +otra")
        self.assertTrue(os.path.lexists(skills / "debug"))
        self.assertTrue(os.path.lexists(skills / "otra"))

    def test_enabled_claude_plugin_prevents_duplicate_links(self) -> None:
        plugins = self.home / ".claude" / "plugins"
        plugins.mkdir()
        state = {"version": 2, "plugins": {"core@ai-skills": [{"scope": "user"}]}}
        (plugins / "installed_plugins.json").write_text(json.dumps(state), encoding="utf-8")
        code, out = self.install("claude")
        self.assertEqual(0, code, out)
        self.assertIn("INSTALADO core@ai-skills", out)
        self.assertFalse((self.home / ".claude" / "skills").exists())
        settings = self.home / ".claude" / "settings.json"
        settings.write_text('{"enabledPlugins": {"core@ai-skills": false}}', encoding="utf-8")
        code, out = self.install("claude")
        self.assertEqual(0, code, out)
        self.assertTrue(os.path.lexists(self.home / ".claude" / "skills" / "debug"))

    @unittest.skipIf(sys.version_info < (3, 11), "tomllib")
    def test_codex_plugin_state_and_unreadable_config(self) -> None:
        config = self.home / ".codex" / "config.toml"
        config.write_text('[plugins."core@ai-skills-local"]\nenabled = true\n', encoding="utf-8")
        code, out = self.install("codex")
        self.assertEqual(0, code, out)
        self.assertRegex(out, r"plugin +debug")
        self.assertFalse((self.home / ".agents").exists())
        config.write_text("[roto", encoding="utf-8")
        code, out = self.install("codex")
        self.assertEqual(1, code)
        self.assertFalse((self.home / ".agents").exists())

    def test_extra_profiles_are_audited_but_not_written(self) -> None:
        extra = self.home / ".claude-trabajo"
        (extra / "skills").mkdir(parents=True)
        _, out = self.run_tool("--audit", "--provider", "claude")
        self.assertIn("perfil=~/.claude-trabajo", out)
        self.install("claude")
        self.assertEqual([], list((extra / "skills").iterdir()))
        code, out = self.install("claude", "--profile", str(extra))
        self.assertEqual(0, code, out)
        self.assertTrue(os.path.lexists(extra / "skills" / "debug"))

    def test_policy_mismatch_is_detected(self) -> None:
        skill = self.home / "demo"
        (skill / "agents").mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: demo\ndescription: x\ndisable-model-invocation: true\n---\n",
            encoding="utf-8",
        )
        yaml = skill / "agents" / "openai.yaml"
        yaml.write_text("policy:\n  allow_implicit_invocation: true\n", encoding="utf-8")
        self.assertTrue(self.linker.policy_errors(skill))
        yaml.write_text("policy:\n  allow_implicit_invocation: false\n", encoding="utf-8")
        self.assertEqual([], self.linker.policy_errors(skill))

    def test_invalid_combinations_exit_with_usage_error(self) -> None:
        for args in (
            ["--audit", "--remove"],
            ["--provider", "all", "--profile", "x"],
            ["--provider", "all", "--target", "x"],
        ):
            with self.subTest(args=args):
                result = subprocess.run(
                    [sys.executable, "-B", str(SCRIPT), *args],
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(2, result.returncode)

    @unittest.skipUnless(os.name == "nt" and POWERSHELL, "Wrapper de Windows PowerShell")
    def test_powershell_wrapper_audit_and_whatif_do_not_write(self) -> None:
        before = snapshot(self.home)
        base = [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(WRAPPER)]
        for args, expected in (
            (["-Audit", "-All"], "falta"),
            (["-All", "-Provider", "Claude", "-WhatIf"], "PLAN-"),
            (["-Provider", "Codex", "-Plugin", "core", "-WhatIf"], "PLAN-"),
        ):
            with self.subTest(args=args):
                result = subprocess.run(
                    [*base, *args, "-HomePath", str(self.home)],
                    capture_output=True,
                    text=True,
                    errors="replace",
                    check=False,
                )
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                self.assertIn(expected, result.stdout)
        self.assertEqual(before, snapshot(self.home))


if __name__ == "__main__":
    unittest.main()
