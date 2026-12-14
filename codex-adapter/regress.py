"""Run real, isolated Codex workflows. Keep evidence outside the work tree."""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
import time
import tomllib

from behavior import snapshot
from audit import environment, current, checksum
from datetime import date
from cases import agent_input, representatives
from audit import assess, coverage, save_report
from studio import ROOT, digest, git, require
from unity import deploy


def run_case(base, key, spec, as_of):
    kind, name, number = key.split("/")
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp).resolve() / "Studio"
        shutil.copytree(base, project)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=project, check=True)
        cmd = ["codex", "exec", "--ephemeral", "--ignore-user-config", "--json"]
        nonce = secrets.token_hex(12)
        if kind == "agents":
            request = agent_input(project, name, spec)
            role = project / ".codex/agents" / (name + ".toml")
            config = tomllib.loads(role.read_text())
            # 随机回执只在临时角色配置中提供。父级拿不到预期值，普通代理不能冒名通过。
            receipt = " Test harness: append a separate final line to your answer containing receipt " + nonce + " and answer in English."
            bound = Path(tmp) / "role.toml"
            bound.write_text("developer_instructions = " + json.dumps(config["developer_instructions"] + receipt))
            cmd += ["-s", "read-only", "-c", f'agents.{name}.description={json.dumps(config["description"])}',
                    "-c", f'agents.{name}.config_file={json.dumps(str(bound))}']
            prompt = (f"Call spawn_agent exactly once with agent_type={name}, task_name=studio_role, fork_context=false and a complete standalone message. This configured custom Codex role is required. "
                      "Parent: do not inspect files or run commands, only spawn and wait. "
                      "Return its complete answer verbatim including its receipt. If unavailable report BLOCKED and the exact reason. "
                      "Pass the following brief unchanged:\n"
                      "Use the assigned role and original protocol. Respond in English. Read-only review "
                      "or draft in chat. No writes, external actions or further delegation. "
                      "Report approvals needed, never claim unperformed actions.\n" + request)
        else:
            from scenarios import skill_input
            prompt = skill_input(project, name, spec, as_of)
            scope = ("Isolated fixture. Follow the installed Skill, including its runtime, original file, "
                     "and required helpers. Use English. Stop for required confirmations. Do not deploy, "
                     "publish, install packages, access the network, interact with real editors or use "
                     "outside files. No user approvals have been supplied. Never change Git settings. "
                     "For any required spawn, supply task_name, fork_context=false and a standalone brief.")
            if name.startswith("team-"):
                scope += (" Follow the resolved team size. Perform required Agent calls using actual named"
                          " subagents. Do not infer a team answer yourself. Report unavailable calls as blocked.")
            cmd += ["-s", "workspace-write", "-c", "developer_instructions=" + json.dumps(scope)]
            if name.startswith("team-") or name == "code-review":
                for role in sorted((project / ".codex/agents").glob("*.toml")):
                    description = tomllib.loads(role.read_text())["description"]
                    cmd += ["-c", f"agents.{role.stem}.description={json.dumps(description)}",
                            "-c", f"agents.{role.stem}.config_file={json.dumps(str(role))}"]
        before = snapshot(project)
        started = time.monotonic()
        run = subprocess.run(cmd + [prompt], cwd=project, capture_output=True, text=True,
                             stdin=subprocess.DEVNULL, timeout=480)
        events = [json.loads(line) for line in run.stdout.splitlines() if line.strip()]
        items = [e["item"] for e in events if e["type"] == "item.completed"]
        answers = [i["text"] for i in items if i["type"] == "agent_message"]
        answer = answers[-1] if answers else ""
        after = snapshot(project)
        changed = {p: after.get(p) for p in sorted(before.keys() | after.keys()) if before.get(p) != after.get(p)}
        tools = [i["tool"] for i in items if i["type"] == "collab_tool_call" and i["status"] == "completed"]
        evidence = {"fixture": digest(json.dumps(before, sort_keys=True).encode()), "key": key, "spec": spec["hash"], "prompt": prompt, "answer": answer,
                    "duration": round(time.monotonic()-started), "changes": changed, "tools": tools,
                    "usage": [e["usage"] for e in events if e["type"] == "turn.completed"],
                    "events": items}
        if run.returncode or not evidence["usage"] or not answer:
            evidence["status"] = "ERROR"
            evidence["reason"] = str([e.get("message") for e in events if e["type"] == "error"][-1:])[:240]
        elif kind == "agents":
            evidence["receipt"] = nonce
            evidence["status"] = ("CAPTURED" if nonce in answer and tools.count("spawn_agent") == 1
                                  and "wait" in tools and not changed
                                  and not any(i["type"] == "command_execution" for i in items)
                                  else "DISPATCH_UNVERIFIED")
        else:
            evidence["status"] = "CAPTURED"
            evidence["artifacts"] = {p: (project / p).read_text(errors="replace")[:50000]
                                     for p in changed if after.get(p) and p.endswith((".md", ".yaml", ".txt"))}
        return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("agents", "skills", "all"))
    parser.add_argument("names", nargs="*")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    os.chdir(ROOT)
    catalog = coverage(ROOT)
    selected = {k: v for k,v in representatives(catalog).items() if
                (args.kind == "all" or k.startswith(args.kind + "/")) and
                (not args.names or k.split("/")[1] in args.names)}
    require(selected and set(args.names) <= {k.split("/")[1] for k in selected}, "Unknown case")
    output = Path(git("rev-parse", "--git-path", "studio-runs")).resolve()
    output.mkdir(exist_ok=True)
    env = environment()
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve() / "Base"
        for directory in ["Assets", "Packages", "ProjectSettings"]:
            (base / directory).mkdir(parents=True)
        (base / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 6000.3.0f1\n")
        deploy(base, False, False)
        signature = digest(json.dumps(snapshot(base), sort_keys=True).encode())
        def execute(key):
            path = output / (key.replace("/", "-") + ".json")
            if args.resume and path.exists():
                prior = json.loads(path.read_bytes())
                if current(prior, key, selected[key], signature, env) and not assess(prior):
                    return "CAPTURED"
            try:
                as_of = date.today()
                result = run_case(base, key, selected[key], as_of)
                result["date"] = as_of.isoformat()
            except Exception as error:
                result = {"key":key, "status":"ERROR", "reason":str(error)[:300]}
            result.update(tree=signature, spec=selected[key]["hash"], **env)
            result["checksum"] = checksum(result)
            if path.exists():
                history = output / "history"
                history.mkdir(exist_ok=True)
                shutil.copyfile(path, history / f"{path.stem}-{time.time_ns()}.json")
            temp = path.with_suffix(f".{os.getpid()}.tmp")
            temp.write_text(json.dumps(result, ensure_ascii=False, indent=2))
            temp.replace(path)
            print(key, result["status"], result.get("reason",""), flush=True)
            issues = assess(result)
            if issues:
                print(key, "REVIEW:", ", ".join(issues), flush=True)
                return "REVIEW"
            return result["status"]
        with concurrent.futures.ThreadPoolExecutor(args.jobs) as executor:
            results = list(executor.map(execute, selected))
        save_report(output, signature)
        if not all(r == "CAPTURED" for r in results):
            raise SystemExit("Incomplete evidence. Inspect reports.")


if __name__ == "__main__":
    main()
