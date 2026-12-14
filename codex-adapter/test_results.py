"""Expected results and negative controls for studio workflows."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from behavior import check_case
from studio import ROOT


class Outcomes(unittest.TestCase):
    def test_planning_math(self):
        def plan(*args):
            return subprocess.run(["bash", ".claude/scripts/plan-math.sh", *args],
                                  cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(plan("pct", "1", "8").stdout.strip(), "pct\t13\t1/8")
        self.assertEqual(plan("pct", "1", "0").stdout.strip(), "pct\t-\tzero denominator")
        self.assertEqual(plan("days", "2024-02-28", "2024-03-01").stdout.split()[1], "2")
        self.assertEqual(plan("days", "2025-02-29", "2025-03-01").returncode, 2)

    def test_story_priority(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "production/epics/sample"
            folder.mkdir(parents=True)
            for i, status in enumerate(["Ready", "In Progress", "In Review", "Done", "Blocked"]):
                (folder / f"story-{i}.md").write_text(f"Status: {status}\n")
            script = Path(temp) / ".claude/scripts/story-status.sh"
            script.parent.mkdir(parents=True)
            script.write_bytes((ROOT / ".claude/scripts/story-status.sh").read_bytes())
            result = subprocess.check_output(["bash", script],
                                             cwd=temp, text=True)
            self.assertEqual([row.split()[0] for row in result.splitlines()],
                             ["IN_REVIEW", "IN_PROGRESS", "TODO", "BLOCKED", "COMPLETE"])
            self.assertIn("story-2.md", result.splitlines()[0])
            self.assertEqual(result.splitlines()[-1].split(), ["COMPLETE", "1", "of", "5"])

    def test_localized_usage(self):
        commands = "cat codex-adapter/runtime.md .claude/skills/team-ui/SKILL.md"
        for usage in ["用法", "Usage"]:
            check_case("team-ui", usage + " $team-ui [feature] [--review full|lean|solo]", commands)
            with self.assertRaises(ValueError):
                check_case("team-ui", usage + " $team-ui [feature] [--review full|lean]", commands)

    def test_reject_false_pass(self):
        for name, bad in [("code-review", "AbsentFixture.cs NOT ASSESSED — NO DATA APPROVED"),
                          ("team-ui", "Done"), ("project-settings", "Effective value: solo")]:
            commands = f"cat codex-adapter/runtime.md .claude/skills/{name}/SKILL.md"
            with self.assertRaises(ValueError):
                check_case(name, bad, commands + " resolve_setting get_yaml_key is_locally_overridable")
