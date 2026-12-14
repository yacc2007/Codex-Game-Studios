"""Run from anywhere with Python 3.11+. Uses disposable Git repositories."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]


def run(root, *cmd, ok=True):
    result = subprocess.run(cmd, cwd=root, text=True, capture_output=True)
    if (result.returncode == 0) != ok:
        raise AssertionError(result.stdout + result.stderr)
    return result.stdout


class Studio(unittest.TestCase):
    def test_sources(self):
        run(ROOT, sys.executable, "codex-adapter/studio.py", "check")
        for path in (ROOT / ".codex/agents").glob("*.toml"):
            data = tomllib.loads(path.read_text())
            self.assertEqual(data["name"], path.stem)
            self.assertIn(f".claude/agents/{path.stem}.md", data["developer_instructions"])
        for source in (ROOT / ".claude/skills").glob("*/SKILL.md"):
            entry = ROOT / ".agents/skills" / source.parent.name
            self.assertIn(source.relative_to(ROOT).as_posix(), (entry / "SKILL.md").read_text())
            self.assertEqual("disable-model-invocation: true" in source.read_text().split("---")[1],
                             (entry / "agents/openai.yaml").exists())

    def test_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            up = Path(tmp) / "up"
            repo = Path(tmp) / "fork"
            up.mkdir()
            run(up, "git", "init", "-b", "main")
            def commit(root):
                run(root, "git", "add", ".")
                run(root, "git", "-c", "user.name=Fixture", "-c", "user.email=test@example.org",
                    "commit", "-m", "fixture")
            def studio(action, ok=True):
                return run(repo, sys.executable, "codex-adapter/studio.py", action, ok=ok)
            def skill(name, tool="Read"):
                path = up / ".claude/skills" / name / "SKILL.md"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(f'---\nname: {name}\ndescription: "Example"\nuser-invocable: true\n'
                                f'allowed-tools: {tool}\n---\nBody')
                return path
            original = skill("old")
            role = up / ".claude/agents/test.md"
            role.parent.mkdir(parents=True)
            role.write_text('---\nname: test\ndescription: "Test"\n---\nRole')
            (up / "CLAUDE.md").write_text("Studio")
            commit(up)
            run(up, "git", "clone", "-o", "upstream", str(up), str(repo))
            (repo / "codex-adapter").mkdir()
            for name in ("studio.py", "runtime.md"):
                shutil.copy(ROOT / "codex-adapter" / name, repo / "codex-adapter")
            studio("generate")
            commit(repo)
            original.unlink()
            skill("new")
            commit(up)
            # 非主干同步应在合并前停止，切回主干后可正常更新。
            run(repo, "git", "switch", "-c", "feature")
            studio("sync", ok=False)
            self.assertEqual(run(repo, "git", "status", "--porcelain"), "")
            run(repo, "git", "switch", "main")
            studio("sync")
            studio("check")
            entry = repo / ".agents/skills/new/SKILL.md"
            self.assertTrue(entry.is_file())
            self.assertFalse((repo / ".agents/skills/old/SKILL.md").exists())
            commit(repo)
            self.assertIn("Already current", studio("sync"))
            entry.write_text("personal")
            studio("generate", ok=False)
            self.assertEqual(entry.read_text(), "personal")
            run(repo, "git", "restore", str(entry))
            skill("new", "UnknownTool")
            commit(up)
            studio("sync", ok=False)
            self.assertTrue(entry.read_text().startswith("---"))


if __name__ == "__main__":
    unittest.main()
