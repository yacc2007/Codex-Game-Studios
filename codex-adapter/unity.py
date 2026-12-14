"""Copy studio files into an existing Unity project, preserving user edits."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from studio import ROOT, RUNTIME, INDEX, digest, generate, git, require

STATE = "codex-adapter/unity-install.json"
# 项目设置只在首次创建时提供，后续由项目维护。
SEEDS = {"project.yaml", "CLAUDE.md", "design/registry/entities.yaml",
         "docs/registry/architecture.yaml", "docs/architecture/tr-registry.yaml"}
PREFIXES = tuple(".claude/" + part + "/" for part in
                 ("agents", "skills", "docs", "engines", "genres", "scripts", "hooks", "rules"))
PREFIXES += ("studio-tests/", "docs/engine-reference/", ".agents/skills/", ".codex/agents/")


def safe(root, name):
    path = Path(name)
    require(path.as_posix() == name and not path.is_absolute() and
            ".." not in path.parts and "\\" not in name and ".git" not in path.parts,
            f"Unsafe path: {name}")
    target = root / path
    for entry in (target, *target.parents):
        if entry == root:
            break
        require(not entry.is_symlink(), f"Symlink: {entry}")
        if entry != target:
            require(not entry.exists() or entry.is_dir(), f"Invalid directory: {entry}")
    require(not target.exists() or target.is_file(), f"Invalid file: {target}")
    return target


def payload(version):
    generate(check=True)
    names = set(json.loads(Path(INDEX).read_bytes())) | SEEDS | {RUNTIME}
    for path in git("ls-files", "-z", "--", ".claude", "docs/engine-reference", "studio-tests").split("\0"):
        if path.startswith(PREFIXES) and not path.startswith("studio-tests/results/"):
            names.add(path)
    files = {name: safe(ROOT, name).read_bytes() for name in sorted(names)}
    files["codex-adapter/LICENSE"] = Path("LICENSE").read_bytes()
    # 嵌套 Unity 工程的根目录可能与父级 Git 仓库不同。
    for name in json.loads(Path(INDEX).read_bytes()):
        files[name] = files[name].replace(b"from the repository root before acting",
            b"from the Unity folder containing codex-adapter/unity-install.json before acting")
    files[RUNTIME] = files[RUNTIME].replace(b"Git root containing this adapter",
        b"Unity project root containing codex-adapter/unity-install.json")
    files["project.yaml"] += f"""
engine:
  name: Unity
  version: "{version}"
  language: "C#"
specialists:
  code: unity-specialist
  shader: unity-shader-specialist
  ui: unity-ui-specialist
  additional: [unity-addressables-specialist, unity-dots-specialist]
""".encode()
    files["CLAUDE.md"] = (files["CLAUDE.md"].decode()
        .replace("[CHOOSE: Web / Godot 4 / Unity / Unreal Engine 5]", "Unity " + version)
        .replace("[CHOOSE: TypeScript / GDScript / C# / C++ / Blueprint]", "C#")
        .replace("## Engine Version Reference\n", "## Engine Version Reference\n\n@docs/engine-reference/unity/VERSION.md\n")
        .encode())
    return files


def write(path, data, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        tmp = Path(temp.name)
        try:
            temp.write(data)
            temp.close()
            tmp.chmod(mode)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def deploy(root, update, preview):
    require(root != ROOT and all((root / d).is_dir() for d in ("Assets", "Packages", "ProjectSettings")),
            "Select the Unity root containing Assets, Packages and ProjectSettings")
    version_file = root / "ProjectSettings/ProjectVersion.txt"
    match = re.search(r"^m_EditorVersion:\s*([\w.-]+)$", version_file.read_text(), re.M)
    require(match, "Missing Unity version")
    manifest = safe(root, STATE)
    require(manifest.exists() == update, "Already installed. Use update." if not update else "Use install first.")
    initial = manifest.read_bytes() if update else None
    state = json.loads(initial) if update else {"schema": 1, "files": {}}
    require(state["schema"] == 1 and isinstance(state["files"], dict), "Invalid install record")
    old = state["files"]
    files = payload(match[1])
    managed = {}
    changes = []
    conflicts = []
    observed = {}
    # 在写入前检查整个批次。已有的同名用户文件即使内容相同也不接管。
    for name in sorted(files.keys() | old.keys()):
        require(name in files or name.startswith(PREFIXES), f"Unexpected manifest entry: {name}")
        path = safe(root, name)
        actual = digest(path.read_bytes()) if path.exists() else None
        observed[name] = actual
        if name in SEEDS:
            if not update and actual is None:
                changes.append(name)
            elif not update:
                print("Keep existing:", name)
            continue
        wanted = digest(files[name]) if name in files else None
        if name not in old and actual is not None:
            conflicts.append(name)
            continue
        if actual != wanted and actual is not None and actual != old.get(name):
            conflicts.append(name)
            continue
        if actual != wanted:
            changes.append(name)
        if wanted:
            managed[name] = wanted
    require(not conflicts, "Conflicts, no changes written:\n" + "\n".join(conflicts))
    print(f"{root} | Unity {match[1]} | {len(changes)} changes | {len(managed)} managed files")
    if preview:
        for name in changes:
            print("write" if name in files else "remove", name)
        return
    record = json.dumps(dict(schema=1, files=managed), indent=2, sort_keys=True).encode() + b"\n"
    if not changes and manifest.exists() and manifest.read_bytes() == record:
        return
    # 单文件原子替换，普通写入失败时恢复本轮已改文件。
    undo = []
    try:
        for name in changes + [STATE]:
            path = safe(root, name)
            before = (path.read_bytes(), path.stat().st_mode & 0o777) if path.exists() else None
            if name == STATE:
                require((before[0] if before else None) == initial, "Concurrent manifest change")
            else:
                require((digest(before[0]) if before else None) == observed[name],
                        f"Concurrent change: {name}")
            if name == STATE:
                write(path, record, 0o644)
            elif name in files:
                executable = (ROOT / name).stat().st_mode & 0o111 if name != "codex-adapter/LICENSE" else 0
                write(path, files[name], 0o755 if executable else 0o644)
            else:
                path.unlink()
            undo.append((name, before))
    except BaseException:
        for name, before in reversed(undo):
            path = safe(root, name)
            written = record if name == STATE else files.get(name)
            if (path.read_bytes() if path.exists() else None) != written:
                print("Kept concurrent edit:", path, file=sys.stderr)
                continue
            if before:
                write(path, *before)
            else:
                path.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["install", "update"])
    parser.add_argument("project", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = args.project.expanduser().resolve(strict=True)
    os.chdir(ROOT)
    try:
        deploy(root, args.action == "update", args.dry_run)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Stopped: {error}")
