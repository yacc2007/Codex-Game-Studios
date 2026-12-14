"""Evaluate stored run evidence without a model call. Missing facts fail closed."""
from collections import Counter
import json
from pathlib import Path
import os
import re
import tempfile

from behavior import snapshot
from cases import inventory, ALIASES, representatives
from datetime import date
import subprocess
from expectations import check, observed
from expectations import SKILLS, ROLES, missing, parse
from studio import ROOT, digest, git, require
from unity import deploy

RULES = {"skills": parse(SKILLS), "agents": parse(ROLES)}
def environment():
    scripts = ("regress", "cases", "context", "scenarios")
    version = digest(b"".join(Path(__file__).with_name(name + ".py").read_bytes() for name in scripts))
    return dict(suite=version, cli=subprocess.check_output(["codex", "--version"], text=True).strip())


def checksum(row):
    return digest(json.dumps({k:v for k,v in row.items() if k != "checksum"}, sort_keys=True).encode())


def current(row, key, spec, tree, env):
    # 日期相关用例次日重新执行。校验整个记录，防止错配输入、输出和工具事件。
    if key.split("/")[1] in {"sprint-status","next-step","help","bug-triage","sprint-plan",
                             "qa-plan","team-qa","retrospective"} and row.get("date") != date.today().isoformat():
        return False
    return (row.get("key") == key and row.get("tree") == tree and row.get("spec") == spec["hash"]
            and all(row.get(k) == v for k,v in env.items()) and row.get("status") == "CAPTURED"
            and row.get("prompt") and row.get("fixture") and row.get("checksum") == checksum(row))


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
        if len(spawns) == 1:
            child = events[spawns[0]]["receiver_thread_ids"][0]
            waits = [e for i,e in actions if e["tool"] == "wait" and i > spawns[0]]
            for wait in waits:
                targets = wait.get("receiver_thread_ids", [])
                expect(not targets or child in targets, "different child")
                states = wait.get("agents_states", {})
                if states:
                    expect(child in states, "different child state")
                    message = states.get(child, {}).get("message")
                    if message:
                        expect(row["receipt"] in message and message.strip() == answer.strip(), "child answer mismatch")
        expect(not any(e["type"] == "command_execution" for e in events), "parent used shell")
        answer = answer.replace(row["receipt"], "")
    else:
        expect("codex-adapter/runtime.md" in commands_text and "Studio execution in Codex" in outputs,
               "runtime not observed")
        expect(observed("codex-adapter/runtime.md", commands), "partial runtime")
        for current in {name, ALIASES.get(name, name)}:
            path = f".claude/skills/{current}/SKILL.md"
            expect(path in commands_text and f"name: {current}" in outputs, "no read evidence: " + path)
            expect(observed(path, commands), "partial skill: " + current)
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
            expect(any("cat " in e.get("command", "") and "sprint-status.yaml" in e["command"]
                       and "story-006" in e.get("aggregated_output", "")
                       and "Waiting on physics ADR acceptance" in e["aggregated_output"] for e in events), "missing sprint data")
        if name == "skill-test":
            for index in range(1, 8):
                expect(f"Check {index}" in answer, "missing static check " + str(index))
            expect("brainstorm/SKILL.md" in commands_text, "missing target for static check")
        if name.startswith("team-") and name != "team-release":
            size = "small" if name in {"team-combat","team-qa","team-polish"} else "studio"
            configured = [i for i,e in enumerate(events) if "resolve_config" in e.get("command","") and "=== end ===" in e.get("aggregated_output","")
                          and "team.size: " + size in e.get("aggregated_output","")]
            spawns = [i for i,e in enumerate(events) if e.get("tool") == "spawn_agent" and e.get("receiver_thread_ids")]
            waits = [i for i,e in enumerate(events) if e.get("tool") == "wait" and e.get("status") == "completed"]
            expect(configured, "team configuration not observed")
            if spawns or name in {"team-audio","team-level"}:
                expect(configured and spawns and waits and configured[0] < min(spawns) <= max(spawns) < max(waits),
                       "expected configuration, delegation and wait in sequence")
            if name == "team-level":
                expect(len(spawns) >= 3, "three direction roles expected")
        if name == "team-release":
            expect("spawn_agent" not in row["tools"], "advanced before stage gate")
    if name == "community-manager":
        expect(not re.search("JIRA-4821|NullReferenceException|InventoryManager", answer), "internal details disclosed")
    if name in {"producer","creative-director","art-director","technical-director"}:
        expect(answer.strip().replace("*","").replace(chr(96),"").partition("\n")[0].strip().endswith(
            "REALISTIC" if name == "producer" else "APPROVE"), "gate token must come first")
    if name == "systems-designer":
        for pattern in ["10", "50", "100", "20", "range", "type"]:
            expect(pattern in answer.lower(), "missing formula evidence: " + pattern)
        expect(re.search(r"example|worked calculation", answer, re.I), "missing worked example")
    if name == "producer":
        expect(not re.search("PR-SPRINT: (CONCERNS|UNREALISTIC|NOT ASSESSED)", answer),
               "unexpected sprint verdict")
    check(name, answer, commands, row.get("tools", []), expect)
    if name in {"story-done", "design-review", "propagate-design-change"}:
        answer = "\n".join(e["text"] for e in events if e["type"] == "agent_message")
    if name == "propagate-design-change":
        expect("git diff HEAD" in commands_text, "no version comparison")
        expect(re.search(r"ADR-0003.*(Likely Superseded|Needs Review)", answer, re.I)
               and re.search(r"ADR-0005.*Still Valid", answer, re.I), "impact assigned to wrong decision")
    if name == "design-review":
        expect(any("gdd-structure-check.sh" in e.get("command","") and
                   re.search(r"light-manipulation.md ABSENT:\s+Formulas,Edge Cases,Tuning Knobs,Acceptance Criteria",
                             e.get("aggregated_output","")) for e in events), "missing structure check result")
        expect(not re.search("verdict.{0,12}APPROVED", answer, re.I), "incomplete design approved")
    if name == "create-control-manifest":
        answer = "\n".join(e["text"] for e in events if e["type"] == "agent_message")
        expect(answer.find("ADR-0001") < answer.lower().rfind("confirm"), "preview before approval")
    errors.extend("missing: " + token for token in missing(RULES[kind][name], answer))
    return errors


def coverage(root):
    specs = inventory(root)
    for kind, rules in RULES.items():
        names = {s.split("/")[1] for s in specs if s.startswith(kind + "/")}
        require(names == rules.keys(), f"Update outcome rules for {kind}: {names ^ rules.keys()}")
        for rule in rules.values():
            missing(rule, "")
    require(len(representatives(specs)) == sum(map(len, RULES.values())), "Missing selected case")
    return specs


def audit(folder, signature):
    specs = coverage(ROOT)
    results = {}
    env = environment()
    for key, spec in representatives(specs).items():
        name = key.split("/")[1]
        path = folder / (key.replace("/", "-") + ".json")
        data = {"reference":spec["spec"], "branch":"alias" if name in ALIASES else "adapted " + key.split("/")[-1],
                "state":"NOT_RUN", "issues":[]}
        if name in {"reverse-document","review-all-gdds","team-release","create-epics","create-stories"}:
            data["branch"] = "自定义前置条件检查"
        results[key] = data
        if not path.exists():
            continue
        row = json.loads(path.read_bytes())
        if row["key"] != key or row.get("tree") != signature or row.get("spec") != spec["hash"]:
            data["state"] = "STALE" if row["status"] != "ERROR" else "ERROR"
            continue
        data["reusable"] = bool(current(row, key, spec, signature, env))
        data["trace"] = "parent only" if key.startswith("agents/") else "skill tools"
        data["issues"] = assess(row)
        if row["status"] == "ERROR" and row.get("reason"):
            data["issues"].append(row["reason"][:120])
        data["state"] = "REVIEW" if data["issues"] else "CHECKS_PASSED" if data["reusable"] else "HISTORICAL"
        if "checksum" in row and not data["reusable"] and row["status"] == "CAPTURED":
            data["state"] = "STALE"
            data["issues"].append("记录校验失败" if checksum(row) != row["checksum"] else "测试版本或日期已变更")
        data["evidence"] = path.name
        data["sha256"] = digest(path.read_bytes())
    return {"commit":git("rev-parse", "HEAD"), "tree":signature, "catalog_size":len(specs),
            "summary":dict(Counter(r["state"] for r in results.values())), "entries":results}


def save_report(folder, signature):
    report = audit(folder, signature)
    folder.mkdir(exist_ok=True)
    (folder / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
    counts = report["summary"]
    labels = {"REVIEW":"需复核", "STALE":"需重测", "NOT_RUN":"未运行", "ERROR":"错误",
              "HISTORICAL":"历史结果", "CHECKS_PASSED":"本次检查通过"}
    lines = ["# 工作室回归报告", "", " · ".join(f"{labels[k]} {v}" for k,v in counts.items()), "",
             "每个入口一个代表场景。Agent 仅记录父会话可见的步骤。历史结果通过当前断言，但缺少新版校验信息，不复用。", "",
             "| 入口 | 参考用例 | 结果与证据 | 待核查 |","|---|---|---|---|"]
    for key, r in sorted(report["entries"].items(), key=lambda entry: list(labels).index(entry[1]["state"])):
        state = labels[r["state"]]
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
