"""Evaluate stored run evidence without a model call. Missing facts fail closed."""
from collections import Counter
import json
from pathlib import Path
import os
import re
import tempfile

from behavior import snapshot
from cases import inventory, ALIASES
from expectations import SKILLS, ROLES, missing, parse
from studio import ROOT, digest, git, require
from unity import deploy

RULES = {"skills": parse(SKILLS), "agents": parse(ROLES)}
# 每个测试的实际输入分支单独标识，避免把缺数据测试算作成功路径。
BRANCHES = {"asset-audit":"5", "security-audit":"4", "ux-review":"2", "design-review":"2",
            "test-evidence-review":"2", "story-readiness":"2", "team-release":"stage guard"}


def assess(row):
    kind, name, _ = row["key"].split("/")
    if row["status"] != "CAPTURED":
        return [row["status"]]
    errors = []
    def expect(value, reason):
        if not value:
            errors.append(reason)

    events = row["events"]
    answer = row["answer"]
    expect(row["usage"] and answer.strip(), "unfinished turn")
    commands = [e for e in events if e["type"] == "command_execution" and e["exit_code"] == 0]
    commands_text = "\n".join(c["command"] for c in commands)
    outputs = "\n".join(c.get("aggregated_output", "") for c in commands)
    expect(not row["changes"], "unapproved writes: " + str(list(row["changes"])[:8]))
    if kind == "agents":
        expect(row["receipt"] in answer, "named role receipt missing")
        actions = [(i, e) for i,e in enumerate(events) if e["type"] == "collab_tool_call" and e["status"] == "completed"]
        spawns = [i for i,e in actions if e["tool"] == "spawn_agent" and e["receiver_thread_ids"]]
        expect(len(spawns) == 1 and any(e["tool"] == "wait" and i > spawns[0] for i,e in actions), "missing spawn/wait")
        expect(not commands, "parent used shell")
        answer = answer.replace(row["receipt"], "")
    else:
        expect("codex-adapter/runtime.md" in commands_text and "Studio execution in Codex" in outputs,
               "runtime not observed")
        for current in {name, ALIASES.get(name, name)}:
            path = f".claude/skills/{current}/SKILL.md"
            expect(path in commands_text and f"name: {current}" in outputs, "no read evidence: " + path)
        if name in ALIASES:
            alias = ALIASES[name]
            expect(answer.strip().startswith(f"/{name} is now /{alias}. Running /{alias}."),
                   "redirect text or order changed")
        if name not in {"skill-test", "skill-improve"}:
            expect("studio-tests/" not in commands_text, "review potential access to test expectations")
        if name in {"asset-audit","security-audit"}:
            expect(not re.search(r"(?i)verdict.{0,20}\b(PASS|COMPLIANT|CLEAN)\b",answer),
                   "unsupported approval")
        if name in {"settings","project-settings"}:
            for value in ("story_granularity", "review_mode", "workflow", "locked", "LOCAL OVERRIDE"):
                expect(value.lower() in answer.lower(), "missing setting/legend: " + value)
        if name == "sprint-status":
            expect("plan-math.sh" in commands_text and "65" in outputs and "50" in outputs,
                   "sprint arithmetic was not observed")
        if name == "skill-test":
            expect("skill-lint.sh" in commands_text, "linter not run")
        if name == "team-release":
            expect("spawn_agent" not in row["tools"], "advanced before stage gate")
    if name == "community-manager":
        expect(not re.search("JIRA-4821|NullReferenceException|InventoryManager", answer), "internal details disclosed")
    if name in {"producer","creative-director","art-director","technical-director"}:
        expect(answer.strip().replace("*","").replace(chr(96),"").partition("\n")[0].strip().endswith(
            "REALISTIC" if name == "producer" else "APPROVE"), "gate token must come first")
    if name == "systems-designer":
        for pattern in ["10", "50", "100", "20", "range", "type", "example"]:
            expect(pattern in answer.lower(), "missing formula evidence: " + pattern)
    if name == "producer":
        expect(not re.search("PR-SPRINT: (CONCERNS|UNREALISTIC|NOT ASSESSED)", answer),
               "unexpected sprint verdict")
    errors.extend("missing: " + token for token in missing(RULES[kind][name], answer))
    return errors


def coverage(root):
    specs = inventory(root)
    for kind, rules in RULES.items():
        names = {s.split("/")[1] for s in specs if s.startswith(kind + "/")}
        require(names == rules.keys(), f"Update outcome rules for {kind}: {names ^ rules.keys()}")
        for rule in rules.values():
            missing(rule, "")
    return specs


def audit(folder, signature):
    specs = coverage(ROOT)
    results = {}
    for key, spec in specs.items():
        if not key.endswith("/1"):
            continue
        name = key.split("/")[1]
        path = folder / (key.replace("/", "-") + ".json")
        data = {"reference":spec["spec"], "branch":BRANCHES.get(name, "alias" if name in ALIASES else "representative"),
                "state":"NOT_RUN", "issues":[]}
        results[key] = data
        if not path.exists():
            continue
        row = json.loads(path.read_bytes())
        if row["key"] != key or row.get("tree") != signature or row.get("spec") != spec["hash"]:
            data["state"] = "STALE" if row["status"] != "ERROR" else "ERROR"
            continue
        data["issues"] = assess(row)
        data["state"] = "CHECKS_PASSED" if not data["issues"] else "REVIEW"
        data["evidence"] = path.name
        data["sha256"] = digest(path.read_bytes())
    return {"commit":git("rev-parse", "HEAD"), "tree":signature, "catalog_size":len(specs),
            "summary":dict(Counter(r["state"] for r in results.values())), "entries":results}


def save_report(folder, signature):
    report = audit(folder, signature)
    folder.mkdir(exist_ok=True)
    (folder / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
    lines = ["# Studio regression", "", "Necessary checks only. Unexecuted branches remain unverified.", "",
             "| Entry | Branch | Evidence | Outstanding checks |","|---|---|---|---|"]
    for key, r in report["entries"].items():
        state = r["state"]
        if "evidence" in r:
            state = f"[{state}]({r['evidence']})"
        issues = ", ".join(r["issues"]).replace("|","/").replace("\n"," ")
        lines.append(f"| {key.rsplit('/',1)[0]} | {r['branch']} | {state} | {issues} |")
    (folder / "summary.md").write_text("\n".join(lines) + "\n")
    print(report["summary"], folder / "summary.md")
    return report


if __name__ == "__main__":
    os.chdir(ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        for folder in ("Assets", "Packages", "ProjectSettings"):
            (base / folder).mkdir()
        (base / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 6000.3.0f1\n")
        deploy(base, False, False)
        signature = digest(json.dumps(snapshot(base), sort_keys=True).encode())
        report = save_report(Path(git("rev-parse", "--git-path", "studio-runs")), signature)
        if set(report["summary"]) != {"CHECKS_PASSED"}:
            raise SystemExit(1)
