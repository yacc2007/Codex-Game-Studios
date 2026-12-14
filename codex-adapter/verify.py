"""Reproducible adapter checks in a disposable Unity project."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tomllib

from studio import ROOT, generate, git, metadata, require
from unity import deploy
from behavior import live
from audit import coverage


def discover(project, home):
    home.mkdir()
    # 独立 CODEX_HOME 只用于本地发现，不读取用户级 Skill 列表。
    requests = [
        {"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "studio-check", "version": "1"}}},
        {"method": "initialized", "params": {}},
        {"id": 2, "method": "skills/list", "params": {"cwds": [str(project)], "forceReload": True}},
    ]
    with subprocess.Popen(["codex", "app-server"], cwd=project,
                          env={**os.environ, "CODEX_HOME": str(home)},
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True) as proc:
        import threading
        timeout = threading.Timer(45, proc.kill)
        timeout.start()
        try:
            for request in requests:
                proc.stdin.write(json.dumps(request) + "\n")
                proc.stdin.flush()
                if "id" not in request:
                    continue
                for line in proc.stdout:
                    result = json.loads(line)
                    if result.get("id") == request["id"]:
                        require("result" in result, f"Codex discovery error: {result.get('error')}")
                        break
                else:
                    raise ValueError("Codex app-server stopped or timed out")
            listing = result["result"]["data"][0]
            require(not listing["errors"], str(listing["errors"]))
            return {s["name"]: Path(s["path"]).resolve() for s in listing["skills"]
                    if s.get("enabled", True) and Path(s["path"]).resolve().is_relative_to(project)}
        finally:
            proc.terminate()
            timeout.cancel()


def verify(report, run_live):
    generate(check=True)
    cases = coverage(ROOT)
    report["spec_inventory"] = {key: {"reference": v["spec"], "title": v["title"], "digest":v["hash"]}
                                for key,v in cases.items()}
    subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "codex-adapter"],
                   check=True, timeout=180)
    report["regression"] = "PASS"
    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder).resolve()
        project = base / "Test Unity"
        for name in ["Assets", "Packages", "ProjectSettings"]:
            (project / name).mkdir(parents=True)
        (project / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2022.3.48f1c1\n")
        subprocess.run(["git", "init", "-q"], check=True, cwd=project)
        deploy(project, False, False)
        found = discover(project, base / "home")
        for spec in {v["spec"] for v in cases.values()} | {"studio-tests/catalog.yaml", "studio-tests/quality-rubric.md"}:
            require((project / spec).read_bytes() == Path(spec).read_bytes(), f"Missing deployed test data: {spec}")
        print(f"PASS inventory: {len(cases)} references including alias entries (not executed)")
        for kind, pattern in [("skills", "*/SKILL.md"), ("agents", "*.md")]:
            results = report[kind] = {}
            for source in sorted(Path(".claude", kind).glob(pattern)):
                fields = metadata(source)
                name = fields["name"]
                installed = project / source
                require(installed.read_bytes() == source.read_bytes(), str(source))
                specs = list(Path("studio-tests", kind).rglob(name + ".md"))
                if kind == "skills":
                    entry = project / ".agents/skills" / name / "SKILL.md"
                    require(found.get(name) == entry, f"Skill not discovered: {name}")
                    require(source.as_posix() in entry.read_text(), f"Invalid link: {name}")
                    if not specs:
                        alias = re.fullmatch(r"Skill\(([a-z0-9-]+)\)", fields.get("allowed-tools", ""))
                        require(alias and alias[1] in found and alias[1] != name,
                                f"Missing upstream spec, review new skill: {name}")
                        specs = list(Path("studio-tests/skills").rglob(alias[1] + ".md"))
                else:
                    agent = tomllib.loads((project / ".codex/agents" / (name + ".toml")).read_text())
                    require(agent["name"] == name and source.as_posix() in agent["developer_instructions"],
                            f"Invalid role: {name}")
                require(len(specs) == 1, f"Review test spec mapping: {name}")
                results[name] = {"entry": "PASS", "spec": str(specs[0]), "behavior": "NOT_RUN"}
            print(f"PASS {kind}: {len(results)} entries and canonical files")
        require(set(found) == set(report["skills"]), "Unexpected skills")
        def helper(script, *args):
            return subprocess.check_output(["bash", ".claude/" + script, *args], text=True,
                                           cwd=project, timeout=60)
        lint = helper("scripts/skill-lint.sh", "all")
        checked = re.findall(r"^check1\t([^\t]+)\tfrontmatter=ok\tmissing=-\tname=match$", lint, re.M)
        require(set(checked) == set(report["skills"]), f"Skill headers: {set(report['skills']) ^ set(checked)}")
        for index in range(1,8):
            names = re.findall(rf"^check{index}\t([^\t]+)\t", lint, re.M)
            require(sorted(names) == sorted(report["skills"]), f"Missing skill-lint rows for check {index}")
        report["lint_observations"] = lint.splitlines()
        agent_data = helper("scripts/agent-check.sh")
        require(set(re.findall(r"^AGENT: (\S+) frontmatter=ok", agent_data, re.M)) == set(report["agents"]),
                "Agent inventory mismatch")
        observations = report["observations"] = {}
        observations["agents"] = agent_data.splitlines()[1]
        observations["workflow"] = helper("scripts/artifact-check.sh").splitlines()[2:5]
        require(any(x.startswith("PHASES: ") for x in observations["workflow"]), "Missing phases")
        observations["stories"] = helper("scripts/story-status.sh").strip()
        require("none" in observations["stories"], "Expected empty story list")
        engine = helper("hooks/yaml-helper.sh", "resolve_config", "--keys", "engine_values,specialists")
        require(all(s in engine for s in ("2022.3.48f1c1", "Unity", "C#", "unity-specialist",
                "unity-addressables-specialist", "unity-dots-specialist", "unity-ui-specialist",
                "unity-shader-specialist")), "Unity routing mismatch")
        observations["engine"] = engine.strip()
        print("PASS Unity routing, agent inventory, phase and story helpers")
        # 通过不同输入验证业务结果，不能只检查进程退出码。
        with (project / "project.yaml").open("a") as f:
            f.write("\nmodes:\n  review_mode: solo\n")
        (project / "project.local.yaml").write_text("modes:\n  review_mode: full\n")
        require(helper("hooks/yaml-helper.sh", "resolve_setting", "modes.review_mode").strip()
                == "full\tproject.local.yaml", "Local override failed")
        keys = set()
        for name, row in report["skills"].items():
            source = (project / ".claude/skills" / name / "SKILL.md").read_text()
            requested = re.findall(r"^!`bash .*?resolve_config --keys ([a-z_.,]+)`", source, re.M)
            row["config_keys"] = sorted({key for group in requested for key in group.split(",")})
            keys.update(row["config_keys"])
        config = helper("hooks/yaml-helper.sh", "resolve_config", "--keys", ",".join(sorted(keys)))
        for key in keys:
            label = "platform.cert_tier" if key == "cert_tier" else key
            require(re.search("^" + re.escape(label) + ": ", config, re.M), "Missing config: " + key)
        require("review_mode: full (project.local.yaml)" in config and "skill-gates=run" in config
                and "phase-gates=run" in config and "code_root=Assets" in config,
                "Full review gates or Unity source path incorrect")
        observations["config_keys"] = sorted(keys)
        print(f"PASS {len(keys)} config keys and review gates")
        if run_live:
            live(project, report)
        report["status"] = "PASS"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Run three Codex queries using account quota")
    args = parser.parse_args()
    os.chdir(ROOT)
    output = Path(git("rev-parse", "--git-path", "studio-live.json" if args.live else "studio-verification.json"))
    report = {"status": "FAILED", "commit": git("rev-parse", "HEAD"),
              "entry_manifest": git("hash-object", "codex-adapter/generated.json"),
              "dirty": bool(git("status", "--porcelain")), "live_requested": args.live}
    try:
        verify(report, args.live)
    except Exception as error:
        report["error"] = str(error)
        raise
    finally:
        output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        print("Report:", output.resolve())
