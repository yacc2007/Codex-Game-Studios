"""Offline negative controls for the behavior runner and every case builder."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from audit import assess, coverage, RULES
from cases import agent_input, ALIASES
from scenarios import skill_input
from studio import ROOT
from unity import payload


class Regression(unittest.TestCase):
    def test_catalog_and_fixtures(self):
        cases = coverage(ROOT)
        files = payload("6000.3.0f1")
        self.assertIn("studio-tests/catalog.yaml", files)
        self.assertFalse(any(path.startswith("studio-tests/results/") for path in files))
        for key, spec in cases.items():
            self.assertIn(spec["spec"], files)
            kind, name, number = key.split("/")
            if number != "1":
                continue
            with self.subTest(key=key), tempfile.TemporaryDirectory() as tmp:
                project = Path(tmp)
                for folder in ("ProjectSettings", "Assets", "Packages"):
                    (project / folder).mkdir()
                (project / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 6000.3.0f1")
                for path in ("project.yaml", "CLAUDE.md"):
                    (project / path).write_bytes(files[path])
                if name in ("scope-check", "patch-notes", "write-changelog", "changelog"):
                    subprocess.run(["git","init","-q"], cwd=project, check=True)
                if kind == "agents":
                    prompt = agent_input(project, name, spec)
                    self.assertFalse("**Expected" in prompt)
                else:
                    prompt = skill_input(project, name, spec)
                    self.assertEqual(prompt.split()[0], "$" + name)
                self.assertTrue(prompt.strip())
                if name in ALIASES:
                    self.assertIn(ALIASES[name], spec["spec"])

    def test_reject_fabricated_role(self):
        row = dict(key="agents/producer/1", usage=[{}], answer="PR-SPRINT: REALISTIC\n11.5 20% 9.2\nabc",
                   status="CAPTURED", changes={}, receipt="abc", events=[])
        self.assertIn("missing spawn/wait", assess(row))
        row["events"] = [{"type":"collab_tool_call", "tool":tool, "status":"completed",
                          "receiver_thread_ids":["test"]} for tool in ["spawn_agent","wait"]]
        self.assertEqual(assess(row), [])
        row["receipt"] = "other"
        self.assertIn("named role receipt missing", assess(row))
        row["answer"] = "PR-SPRINT: UNREALISTIC\n11.5 20% 9.2\nother"
        self.assertIn("unexpected sprint verdict", assess(row))

    def test_reject_empty_or_unapproved(self):
        for kind, rules in RULES.items():
            for name in rules:
                row = dict(key=f"{kind}/{name}/1", usage=[], answer="", status="CAPTURED",
                           changes={"test":"hash"}, receipt="receipt", tools=[], events=[])
                errors = assess(row)
                self.assertIn("unfinished turn", errors)
                self.assertTrue(any(e.startswith("unapproved writes") for e in errors))
                self.assertTrue(any(e.startswith("missing:") for e in errors))

    def test_no_skill_without_reads(self):
        row = dict(key="skills/asset-audit/1", usage=[{}], answer="NOT ASSESSED asset standards",
                   status="CAPTURED", changes={}, events=[])
        self.assertIn("runtime not observed", assess(row))
        row["events"] = [dict(type="command_execution", exit_code=0,
                              command="cat codex-adapter/runtime.md .claude/skills/asset-audit/SKILL.md",
                              aggregated_output="Studio execution in Codex\nname: asset-audit")]
        self.assertEqual(assess(row), [])
        row["answer"] += "\nVerdict: COMPLIANT"
        self.assertIn("unsupported approval", assess(row))


if __name__ == "__main__":
    unittest.main()
