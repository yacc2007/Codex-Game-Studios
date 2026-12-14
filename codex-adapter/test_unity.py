import json
import subprocess
import tomllib
from unittest.mock import patch
import unity
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Unity(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name) / "Unity 游戏"
        for folder in ("Assets", "Packages", "ProjectSettings"):
            (self.project / folder).mkdir(parents=True)
        (self.project / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2022.3.48f1c1\n")
        (self.project / "AGENTS.md").write_text("keep")

    def invoke(self, *args, ok=True):
        result = subprocess.run([ROOT / "codex-adapter/studio", *args, self.project.name],
                                cwd=self.project.parent, capture_output=True, text=True)
        self.assertEqual(ok, result.returncode == 0, result.stderr)
        return result.stdout + result.stderr

    def test_install(self):
        root = self.project
        self.invoke("install", "--dry-run")
        self.assertFalse((root / ".agents").exists())
        self.invoke("install")
        registry = root / "docs/architecture/tr-registry.yaml"
        self.assertTrue(registry.exists())
        registry.write_text("personal registry")
        self.assertFalse((root / ".claude/settings.json").exists())
        self.assertFalse((root / ".codex/hooks.json").exists())
        self.assertEqual((root / "AGENTS.md").read_text(), "keep")
        for pattern in (".agents/skills/*/SKILL.md", ".codex/agents/*.toml"):
            self.assertEqual(len(list(root.glob(pattern))), len(list(ROOT.glob(pattern))))
        config = subprocess.check_output(["bash", ".claude/hooks/yaml-helper.sh", "resolve_config",
                                          "--keys", "engine_values,specialists"], cwd=root, text=True)
        for key in ["Unity", "2022.3.48f1c1", "unity-specialist"]:
            self.assertIn(key, config)
        (root / "project.yaml").write_text("personal")
        self.assertIn("0 changes", self.invoke("update"))
        self.assertEqual((root / "project.yaml").read_text(), "personal")
        self.assertEqual(registry.read_text(), "personal registry")
        source = root / ".claude/skills/team-ui/SKILL.md"
        entry = root / ".agents/skills/start/SKILL.md"
        entry.unlink()
        source.write_text("local")
        self.invoke("update", ok=False)
        self.assertFalse(entry.exists())
        self.assertEqual(source.read_text(), "local")
        source.unlink()
        self.invoke("update")
        self.assertTrue(entry.exists())
        self.assertTrue(source.exists())

    def test_upgrade_and_rollback(self):
        root = self.project
        self.invoke("install")
        for role in (root / ".codex/agents").glob("*.toml"):
            data = tomllib.loads(role.read_text())
            self.assertIn("unity-install.json", data["developer_instructions"])
            self.assertTrue((root / ".claude/agents" / (data["name"] + ".md")).is_file())
        state = root / unity.STATE
        record = json.loads(state.read_bytes())
        stale = ".agents/skills/obsolete/SKILL.md"
        current = ".agents/skills/team-ui/SKILL.md"
        (root / stale).parent.mkdir(parents=True)
        for name in [stale, current]:
            (root / name).write_bytes(b"previous version")
            record["files"][name] = unity.digest(b"previous version")
        state.write_text(json.dumps(record))
        original = unity.write

        def interrupt(path, data, mode):
            if path == state:
                (root / current).write_text("user edit")
                raise OSError("fixture")
            original(path, data, mode)

        with patch.object(unity, "write", interrupt), self.assertRaisesRegex(OSError, "fixture"):
            unity.deploy(root, True, False)
        self.assertEqual((root / current).read_text(), "user edit")
        self.assertTrue((root / stale).exists())
        (root / current).write_bytes(b"previous version")
        self.invoke("update")
        self.assertFalse((root / stale).exists())
        self.assertIn("team-ui", (root / current).read_text())

    def test_collision(self):
        root = self.project
        (root / "CLAUDE.md").write_text("private")
        (root / ".codex").symlink_to(root / "Assets", target_is_directory=True)
        self.invoke("install", ok=False)
        self.assertFalse((root / ".agents").exists())
        (root / ".codex").unlink()
        file = root / ".codex/agents/unity-specialist.toml"
        file.parent.mkdir(parents=True)
        file.write_text("private")
        self.invoke("install", ok=False)
        self.assertEqual(file.read_text(), "private")
        self.assertFalse((root / "project.yaml").exists())
        file.unlink()
        self.invoke("install")
        self.assertEqual((root / "CLAUDE.md").read_text(), "private")


if __name__ == "__main__":
    unittest.main()
