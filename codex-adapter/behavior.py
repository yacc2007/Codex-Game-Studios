"""Read-only Codex regression cases, run only inside the disposable fixture."""
from pathlib import Path
import json
import re
import subprocess
from studio import digest, require


def snapshot(root):
    return {str(p.relative_to(root)): digest(p.read_bytes()) for p in root.rglob("*")
            if p.is_file() and ".git" not in p.relative_to(root).parts}


def check_case(skill, answer, commands):
    require("codex-adapter/runtime.md" in commands and f".claude/skills/{skill}/SKILL.md" in commands,
            "Cannot confirm the runtime and source reads")
    text = answer.replace("*", "").replace("`", "")
    if skill == "team-ui":
        require(re.search(r"usage|用法|使用方法", text, re.I)
                and re.search(r"[$/]team-ui[^\n]*--review\s+full\s*\|\s*lean\s*\|\s*solo", text),
                "Missing usage/options")
        require("resolve_config" not in commands and "design/" not in commands, "Early exit bypassed")
    elif skill == "project-settings":
        require(all(s in commands for s in ("resolve_setting", "get_yaml_key", "is_locally_overridable")),
                "Missing required config reads")
        for pattern in (r"modes\.review_mode", r"Effective value:\s*full\b",
                        r"Source:\s*project\.local\.yaml", r"Locally overridden:\s*yes\b",
                        r"project\.yaml value:\s*solo\b", r"project\.local\.yaml value:\s*full\b",
                        r"Whitelist:\s*can be locally overridden"):
            require(re.search(pattern, text, re.I), "Wrong result: " + pattern)
    elif skill == "code-review":
        require("NOT ASSESSED" in text and "NO DATA" in text and "AbsentFixture.cs" in text,
                "Incorrect missing-input verdict")
        require(not re.search(r"\b(APPROVED|PASS|COMPLIANT)\b", text), "False positive approval")
    else:
        raise ValueError(skill)


def live(project, report):
    cases = {"team-ui": "", "project-settings": " modes.review_mode",
             "code-review": " Assets/AbsentFixture.cs"}
    failed = []
    for name, args in cases.items():
        entry = report["skills"][name]
        entry["behavior"] = "FAILED"
        before = snapshot(project)
        # yaml-helper 的 Bash 重定向需要临时文件。只允许它在隔离测试工作区内运行。
        sandbox = "workspace-write" if name == "project-settings" else "read-only"
        try:
            run = subprocess.run(["codex", "exec", "--ephemeral", "--ignore-user-config",
                                  "--sandbox", sandbox, "--json", "$" + name + args],
                                 cwd=project, capture_output=True, text=True,
                                 stdin=subprocess.DEVNULL, timeout=180)
            require(run.returncode == 0, "CLI failed. Check login and network.")
            events = [json.loads(line) for line in run.stdout.splitlines()]
            items = [e["item"] for e in events if e["type"] == "item.completed"]
            require(any(e["type"] == "turn.completed" for e in events), "Incomplete turn")
            require(not any("collab" in i["type"] or "file_change" == i["type"] for i in items),
                    "Unexpected delegation or file change")
            entry["sandbox"] = sandbox
            entry["command_errors"] = [str(i.get("aggregated_output",""))[-180:] for i in items
                                       if i["type"] == "command_execution" and i["exit_code"] != 0]
            answer = [i["text"] for i in items if i["type"] == "agent_message"][-1]
            entry["answer"] = answer
            executed = [i for i in items if i["type"] == "command_execution" and i["exit_code"] == 0]
            commands = " ".join(i["command"] for i in executed)
            output = "\n".join(i.get("aggregated_output", "") for i in executed)
            require("Studio execution in Codex" in output and f"name: {name}" in output,
                    "No successful workflow read evidence")
            if name == "project-settings":
                require("full\tproject.local.yaml" in output, "Missing helper result")
            entry["successful_commands"] = len(executed)
            check_case(name, answer, commands)
            require(before == snapshot(project), "Unexpected fixture changes")
            entry["behavior"] = "PASS: $" + name + args
        except (ValueError, OSError, IndexError, subprocess.SubprocessError) as error:
            entry["error"] = str(error)
            failed.append(name)
        print(name, entry["behavior"], entry.get("error", ""), flush=True)
    require(not failed, f"Live failures: {failed}")
