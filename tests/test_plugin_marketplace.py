import json
import os
import re
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLUGINS_DIR = ROOT / "plugins"
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert match, f"{path} sin frontmatter"
    fields = {}
    for line in match.group(1).splitlines():
        if line and not line.startswith(" ") and ":" in line:
            key, _, value = line.partition(":")
            fields[key.strip()] = value.strip()
    return fields


def is_link(path: Path) -> bool:
    # Path.is_junction requiere Python 3.12; el CI tambien usa 3.11.
    if path.is_symlink():
        return True
    tag = getattr(os.lstat(path), "st_reparse_tag", None)
    return tag is not None and tag == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", None)


def is_cache_residue(directory: Path) -> bool:
    # Solo bytecode en __pycache__. Vacios, enlaces o cualquier otro archivo siguen visibles.
    # Los enlaces y junctions se descartan antes de enumerar: no se recorren sus destinos.
    if is_link(directory):
        return False
    entries = list(directory.iterdir())
    if not entries or any(is_link(e) for e in entries):
        return False
    if directory.name == "__pycache__":
        return all(e.is_file() and e.suffix in {".pyc", ".pyo"} for e in entries)
    return all(e.is_dir() and is_cache_residue(e) for e in entries)


def plugin_dirs(root: Path = PLUGINS_DIR) -> list[Path]:
    return sorted(p for p in root.iterdir() if p.is_dir() and not is_cache_residue(p))


def skill_dirs(plugin: Path) -> list[Path]:
    skills = (plugin / "skills").iterdir()
    return sorted(p for p in skills if p.is_dir() and not is_cache_residue(p))


class DiscoveryTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def make(self, *files: str, dirs: tuple[str, ...] = ()) -> None:
        for name in files:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"")
        for name in dirs:
            (self.root / name).mkdir(parents=True, exist_ok=True)

    def names(self, paths: list[Path]) -> list[str]:
        return [p.name for p in paths]

    def test_ignores_directories_left_only_with_python_caches(self) -> None:
        self.make(
            "old/scripts/__pycache__/core.cpython-310.pyc",
            "old/tests/__pycache__/test_core.cpython-314.pyc",
            "plugin/skills/removed/scripts/__pycache__/run.cpython-310.pyo",
            "plugin/skills/kept/SKILL.md",
        )
        self.assertEqual(["plugin"], self.names(plugin_dirs(self.root)))
        self.assertEqual(["kept"], self.names(skill_dirs(self.root / "plugin")))

    def test_keeps_incomplete_plugins_and_real_content_visible(self) -> None:
        cache = "__pycache__/core.cpython-310.pyc"
        self.make(f"notes/{cache}", "notes/README.md")
        self.make("source/scripts/core.py", f"source/scripts/{cache}")
        self.make("sourceless/scripts/core.pyc")
        self.make("foreign/scripts/__pycache__/data.json")
        self.make(f"scaffold/scripts/{cache}", dirs=("scaffold/skills",))
        self.make(dirs=("empty", "emptycache/__pycache__"))
        self.assertEqual(
            ["empty", "emptycache", "foreign", "notes", "scaffold", "source", "sourceless"],
            self.names(plugin_dirs(self.root)),
        )

    def link(self, kind: str, link: str, target: str) -> Path:
        path = self.root / link
        path.parent.mkdir(parents=True, exist_ok=True)
        if kind == "junction":
            if os.name != "nt":
                self.skipTest("las junctions solo existen en Windows")
            command = ["cmd", "/c", "mklink", "/J", str(path), str(self.root / target)]
            subprocess.run(command, check=True, capture_output=True)
            self.addCleanup(os.rmdir, path)
        else:
            try:
                path.symlink_to(self.root / target, target_is_directory=True)
            except OSError as error:
                self.skipTest(f"sin permiso para crear enlaces simbolicos: {error}")
        return path

    def test_links_are_never_residue_nor_traversed(self) -> None:
        # El destino solo tiene caches: seguir el enlace lo ocultaria.
        self.make("target/scripts/__pycache__/core.cpython-310.pyc")
        for kind in ("symlink", "junction"):
            with self.subTest(kind=kind):
                root_link = self.link(kind, f"{kind}/root/linked", "target")
                self.link(kind, f"{kind}/nested/plugin/scripts/linked", "target")
                self.link(kind, f"{kind}/cycle/plugin/scripts/loop", f"{kind}/cycle/plugin")
                self.assertFalse(is_cache_residue(root_link))
                for case, expected in (("root", "linked"), ("nested", "plugin"), ("cycle", "plugin")):
                    found = plugin_dirs(self.root / kind / case)
                    self.assertEqual([expected], self.names(found), case)


class MarketplaceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.claude = load_json(ROOT / ".claude-plugin" / "marketplace.json")
        self.codex = load_json(ROOT / ".agents" / "plugins" / "marketplace.json")

    def test_claude_marketplace_lists_every_plugin_with_relative_source(self) -> None:
        self.assertEqual("ai-skills", self.claude["name"])
        self.assertTrue(self.claude["owner"]["name"])
        entries = {e["name"]: e for e in self.claude["plugins"]}
        self.assertEqual({p.name for p in plugin_dirs()}, set(entries))
        for name, entry in entries.items():
            self.assertEqual(f"./plugins/{name}", entry["source"])

    def test_codex_marketplace_mirrors_claude_marketplace(self) -> None:
        self.assertEqual(self.claude["name"], self.codex["name"])
        codex_entries = {e["name"]: e["source"] for e in self.codex["plugins"]}
        self.assertEqual({e["name"] for e in self.claude["plugins"]}, set(codex_entries))
        for name, source in codex_entries.items():
            self.assertEqual({"source": "local", "path": f"./plugins/{name}"}, source)

    def test_marketplace_versions_match_plugin_manifests(self) -> None:
        for entry in self.claude["plugins"]:
            manifest = load_json(PLUGINS_DIR / entry["name"] / ".claude-plugin" / "plugin.json")
            self.assertEqual(manifest["version"], entry["version"], entry["name"])


class PluginManifestTests(unittest.TestCase):
    def test_each_plugin_has_claude_and_portable_manifests_in_sync(self) -> None:
        for plugin in plugin_dirs():
            with self.subTest(plugin=plugin.name):
                claude = load_json(plugin / ".claude-plugin" / "plugin.json")
                portable = load_json(plugin / "plugin.json")
                self.assertEqual(plugin.name, claude["name"])
                self.assertRegex(claude["name"], KEBAB)
                for key in ("name", "version", "description"):
                    self.assertEqual(claude[key], portable[key], key)
                self.assertIn("agent-plugins.org", portable["$schema"])

    def test_component_directories_live_at_plugin_root(self) -> None:
        for plugin in plugin_dirs():
            with self.subTest(plugin=plugin.name):
                manifest_dir_entries = [p.name for p in (plugin / ".claude-plugin").iterdir()]
                self.assertEqual(["plugin.json"], manifest_dir_entries)
                self.assertTrue(skill_dirs(plugin))

    def test_agents_directory_contains_only_agent_definitions(self) -> None:
        # Claude Code carga todo .md bajo agents/ como agente: los anexos van a references/.
        for plugin in plugin_dirs():
            agents = plugin / "agents"
            if not agents.is_dir():
                continue
            with self.subTest(plugin=plugin.name):
                for entry in agents.iterdir():
                    self.assertTrue(entry.is_file() and entry.suffix == ".md", entry)
                    self.assertTrue(frontmatter(entry).get("name"), entry)

    def test_plugin_hooks_reference_scripts_through_plugin_root(self) -> None:
        for plugin in plugin_dirs():
            hooks_file = plugin / "hooks" / "hooks.json"
            if not hooks_file.is_file():
                continue
            with self.subTest(plugin=plugin.name):
                hooks = load_json(hooks_file)["hooks"]
                handlers = [h for groups in hooks.values() for g in groups for h in g["hooks"]]
                self.assertTrue(handlers)
                for handler in handlers:
                    command = handler["command"]
                    script = re.search(r'\$\{CLAUDE_PLUGIN_ROOT\}"?/([^\s"]+)', command)
                    self.assertIsNotNone(script, command)
                    self.assertTrue((plugin / script.group(1)).is_file(), script.group(1))


class SkillLayoutTests(unittest.TestCase):
    def setUp(self) -> None:
        self.skills = [s for p in plugin_dirs() for s in skill_dirs(p)]
        self.assertGreaterEqual(len(self.skills), 21)

    def test_skill_names_are_unique_and_match_directory(self) -> None:
        names = [frontmatter(s / "SKILL.md")["name"] for s in self.skills]
        self.assertEqual(len(names), len(set(names)))
        for skill, name in zip(self.skills, names):
            self.assertEqual(skill.name, name)

    def test_each_skill_declares_codex_invocation_policy(self) -> None:
        for skill in self.skills:
            with self.subTest(skill=skill.name):
                policy = (skill / "agents" / "openai.yaml").read_text(encoding="utf-8")
                self.assertIn("allow_implicit_invocation:", policy)
                explicit_only = "disable-model-invocation: true" in (skill / "SKILL.md").read_text(
                    encoding="utf-8"
                )
                self.assertEqual(explicit_only, "allow_implicit_invocation: false" in policy)

    def test_skill_files_stay_under_500_lines_and_avoid_layer_paths(self) -> None:
        for skill in self.skills:
            with self.subTest(skill=skill.name):
                text = (skill / "SKILL.md").read_text(encoding="utf-8")
                self.assertLess(len(text.splitlines()), 500)
                self.assertNotIn(".claude/skills/", text)
                self.assertNotIn(".agents/skills/", text)


class CoreAgentParityTests(unittest.TestCase):
    CORE_AGENTS = PLUGINS_DIR / "core" / "agents"
    CODEX_AGENTS = ROOT / ".codex" / "agents"

    def test_codex_review_and_security_agents_exist_for_claude_code(self) -> None:
        # Paridad: los agentes de Codex que respaldan /review y /secure tienen
        # equivalente en el plugin core (mismo nombre, con guion en vez de _).
        for toml_name in ("reviewer", "security-auditor"):
            with self.subTest(agent=toml_name):
                self.assertTrue((self.CODEX_AGENTS / f"{toml_name}.toml").is_file())
                fm = frontmatter(self.CORE_AGENTS / f"{toml_name}.md")
                self.assertEqual(toml_name, fm["name"])
                self.assertTrue(fm.get("model"))
                self.assertNotIn("Write", fm["tools"])
                self.assertNotIn("Edit", fm["tools"])

    def test_agent_references_use_plugin_root(self) -> None:
        for agent in self.CORE_AGENTS.glob("*.md"):
            with self.subTest(agent=agent.name):
                text = agent.read_text(encoding="utf-8")
                self.assertNotIn(".claude/", text)
                self.assertNotIn(".agents/", text)
                for ref in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^`\s\"]+)", text):
                    self.assertTrue((PLUGINS_DIR / "core" / ref).exists(), ref)

    def test_review_and_secure_skills_do_not_require_plugin_agents(self) -> None:
        review = (PLUGINS_DIR / "core" / "skills" / "review" / "SKILL.md").read_text(encoding="utf-8")
        secure = (PLUGINS_DIR / "core" / "skills" / "secure" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Fallback sin subagente", review)
        self.assertIn("Fallback sin subagente", secure)
        self.assertNotIn("subagent_type", review + secure)


class EvalSuiteTests(unittest.TestCase):
    GRADER_TYPES = {"regex", "tool_used", "tool_order", "file_exists", "llm", "baseline"}

    def cases(self) -> list[Path]:
        evals = PLUGINS_DIR / "core" / "evals"
        return sorted(p for p in evals.iterdir() if p.is_dir() and p.name != "results")

    def test_every_case_has_prompt_and_at_least_one_grader(self) -> None:
        cases = self.cases()
        self.assertGreaterEqual(len(cases), 8)
        for case in cases:
            with self.subTest(case=case.name):
                prompt = frontmatter(case / "prompt.md")
                self.assertTrue(prompt.get("description"))
                graders = sorted((case / "graders").glob("*.md"))
                self.assertTrue(graders)
                for grader in graders:
                    self.assertIn(frontmatter(grader)["type"], self.GRADER_TYPES, grader)

    def test_contextual_skills_have_a_firing_case_and_a_negative_case(self) -> None:
        fired = set()
        negative = False
        for case in self.cases():
            for grader in (case / "graders").glob("*.md"):
                fm = frontmatter(grader)
                if fm["type"] != "tool_used" or fm.get("tool") != "Skill":
                    continue
                if fm.get("max") == "0":
                    negative = True
                match = re.search(r"\)\?([\w-]+)\"", fm.get("input_match", ""))
                if match:
                    fired.add(match.group(1))
        self.assertTrue(
            {"tdd", "debug", "verify", "codegraph", "execute", "orchestrate"} <= fired,
            fired,
        )
        self.assertTrue(negative)

    def test_eval_results_are_ignored_by_git(self) -> None:
        self.assertIn("plugins/*/evals/results/", (ROOT / ".gitignore").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
