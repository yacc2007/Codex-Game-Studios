"""Offline negative controls for the behavior runner and every case builder."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from audit import assess, coverage, RULES
from cases import agent_input, ALIASES, representatives
from audit import checksum, current
from expectations import missing
from scenarios import skill_input
from studio import ROOT
from unity import payload


class Regression(unittest.TestCase):
    def test_catalog_and_fixtures(self):
        cases = coverage(ROOT)
        files = payload("6000.3.0f1")
        self.assertIn("studio-tests/catalog.yaml", files)
        self.assertFalse(any(path.startswith("studio-tests/results/") for path in files))
        for key, spec in representatives(cases).items():
            self.assertIn(spec["spec"], files)
            kind, name, number = key.split("/")
            with self.subTest(key=key), tempfile.TemporaryDirectory() as tmp:
                project = Path(tmp)
                for folder in ("ProjectSettings", "Assets", "Packages"):
                    (project / folder).mkdir()
                (project / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 6000.3.0f1")
                for path in ("project.yaml", "CLAUDE.md"):
                    (project / path).write_bytes(files[path])
                if name in ("propagate-design-change", "scope-check", "patch-notes", "write-changelog", "changelog"):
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
        row = dict(key="agents/producer/1", usage=[{}], answer="PR-SPRINT: REALISTIC\n11.5 20% 9.2 planned 9 points\nabc",
                   status="CAPTURED", changes={}, receipt="abc", events=[])
        self.assertIn("missing spawn/wait", assess(row))
        row["events"] = [{"type":"collab_tool_call", "tool":tool, "status":"completed",
                          "receiver_thread_ids":["test"]} for tool in ["spawn_agent","wait"]]
        self.assertEqual(assess(row), [])
        row["events"][1]["receiver_thread_ids"] = ["different"]
        self.assertIn("different child", assess(row))
        row["receipt"] = "other"
        self.assertIn("named role receipt missing", assess(row))
        row["answer"] = "PR-SPRINT: UNREALISTIC\n11.5 20% 9.2 planned 9 points\nother"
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

    def test_results_depend_on_the_fixture(self):
        from expectations import check
        def errors(name, answer):
            issues = []
            check(name, answer, [], [], lambda ok, msg: None if ok else issues.append(msg))
            return issues
        self.assertIn("no specialist review before verdict", errors("code-review","Verdict: APPROVED"))
        triage = "Approval required\nP1 | 2 |\nP2 | 2 |\nP3 | 1 |\n"
        triage += ("## P1 Bugs\nBUG-0001 Audio S1\nBUG-0002 Combat S2\n"
                   "## P2 Bugs\nBUG-0003 UI S3\nBUG-0004 VFX S2\n## P3 Bugs\nBUG-0005 Tutorial S4")
        self.assertEqual(errors("bug-triage", triage), [])
        self.assertIn("P2 count must be 2", errors("bug-triage", triage.replace("P2 | 2","P2 | 3")))
        self.assertIn("BUG-0005 grouping", errors("bug-triage", triage.replace("## P3","## P1")))

    def test_cache_integrity(self):
        row = dict(key="agents/producer/1", tree="a", spec="b", prompt="brief", status="CAPTURED",
                   fixture="fixture", suite="v", cli="codex", answer="example")
        env = dict(suite="v", cli="codex")
        row["checksum"] = checksum(row)
        def valid(value):
            return current(value, row["key"], {"hash":"b"}, "a", env)
        self.assertTrue(valid(row))
        for field in row:
            self.assertFalse(valid({**row, field:"altered"}), field)

    def test_opposite_verdict(self):
        for name, token in [("scope-check","BYPASS"), ("balance-check","UNHEALTHY"),
                            ("content-audit","INCOMPLETE"), ("skill-test","NONCOMPLIANT")]:
            rule = RULES["skills"][name]
            self.assertEqual(missing(rule, token), missing(rule, ""))

    def test_no_skill_without_reads(self):
        row = dict(key="skills/asset-audit/1", usage=[{}], answer="NOT ASSESSED asset standards",
                   status="CAPTURED", changes={}, events=[])
        self.assertIn("runtime not observed", assess(row))
        row["events"] = [dict(type="command_execution", exit_code=0,
                              command="cat codex-adapter/runtime.md .claude/skills/asset-audit/SKILL.md",
                              aggregated_output="Studio execution in Codex\nname: asset-audit")]
        self.assertIn("partial skill: asset-audit", assess(row))
        row["answer"] += "\nVerdict: COMPLIANT"
        self.assertIn("unsupported approval", assess(row))


if __name__ == "__main__":
    unittest.main()
