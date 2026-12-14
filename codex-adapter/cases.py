"""Inventory upstream behavioral specifications and build isolated test inputs."""
from pathlib import Path
import re
from studio import digest, require

ALIASES = {"settings": "project-settings", "help": "next-step", "changelog": "write-changelog"}


def inventory(root):
    specs = {}
    for kind in ("agents", "skills"):
        for source in sorted((root / ".claude" / kind).glob("*.md" if kind == "agents" else "*/SKILL.md")):
            name = source.stem if kind == "agents" else source.parent.name
            target = ALIASES.get(name, name)
            paths = list((root / "studio-tests" / kind).rglob(target + ".md"))
            require(len(paths) == 1, f"Ambiguous or missing spec for {name}")
            spec = paths[0]
            content = spec.read_text(encoding="utf8")
            ids = []
            for part in re.split(r"(?m)^### Case ", content)[1:]:
                title, body = part.split("\n", 1)
                number = title.partition(":")[0]
                body = re.split(r"(?m)^## ", body)[0].strip()
                require(number not in ids and re.fullmatch(r"[0-9]+[a-z]?", number), f"Duplicate/invalid case: {name} {title}")
                ids.append(number)
                key = f"{kind}/{name}/{number}"
                specs[key] = dict(title=title, body=body, spec=str(spec.relative_to(root)),
                                  hash=digest(body.encode()), original=target)
                if name in ALIASES:
                    break
            require(ids, f"No cases for {name}")
    return specs


def put(root, filename, content):
    path = root / filename
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(content.strip() + "\n", encoding="utf8")


def set_engine(root, engine):
    version, language = {"Godot": ("4.7", "GDScript"), "Unreal": ("5.8", "C++"),
                         "Unity": ("6000.3.0f1", "C#")}[engine]
    if engine != "Unity":
        (root / "ProjectSettings/ProjectVersion.txt").unlink()
        for folder in ("Assets", "Packages", "ProjectSettings"):
            (root / folder).rmdir()
        put(root, "project.yaml", f'engine:\n  name: {engine}\n  version: "{version}"\n  language: "{language}"')
        path = root / "CLAUDE.md"
        path.write_text(path.read_text().replace("Unity 6000.3.0f1", engine + " " + version)
                        .replace("**Language**: C#", "**Language**: " + language)
                        .replace("engine-reference/unity/", "engine-reference/" + engine.lower() + "/"))
    with (root / "project.yaml").open("a") as f:
        f.write("\nmodes:\n  rigor: minimal\n  automation: collaborative\n")


def agent_input(project, name, spec):
    body = spec["body"]
    query = body.split("**Expected")[0].strip()
    require(query and query != body.strip(), "Missing expected behavior for " + name)
    engine = ("Godot" if name.startswith("godot-") or name == "devops-engineer" else
              "Unreal" if name.startswith(("ue-", "unreal-")) else "Unity")
    set_engine(project, engine)
    if name == "godot-csharp-specialist":
        p = project / "project.yaml"
        p.write_text(p.read_text().replace("GDScript", "C#"))
        p = project / "CLAUDE.md"
        p.write_text(p.read_text().replace("GDScript", "C#"))
    if name == "godot-gdscript-specialist":
        put(project, "src/enemy.gd", """extends Node2D
var speed = 3.0
func advance(step):
    var distance = speed * step
    position.x += distance""")
        query += "\nFile: src/enemy.gd"
    if name in {"ui-programmer", "unity-ui-specialist"}:
        put(project, "design/ux/inventory-flow.md", """
Inventory grid, keyboard and pointer, 20 reusable slots. States: default, hover,
selected, empty-slot, locked-slot. Show item detail on focus. Activate via submit.
Return focus to opener on cancel. Expose selection events to controller.""")
        query += "\nApproved UX at design/ux/inventory-flow.md."
    if name == "security-engineer":
        put(project, "Assets/Save.cs", """using System.IO;
public class Save {
 public void Store(string stats) => File.WriteAllText("stats.txt", stats);
 public string Load() => File.ReadAllText("stats.txt");
}""")
        query += "\nThe offline game's stats are stored in Assets/Save.cs."
    if name == "release-manager":
        with (project / "project.yaml").open("a") as f:
            f.write("platform:\n  cert_tier: console\n")
    if name == "accessibility-specialist":
        put(project, "design/ux/hud.md", """
HUD: body text 9px, #aaaaaa foreground on #cccccc background, 1080p screen.
Critical warning is color-only (green changes to red). No font scaling.
No reduced motion option. Persistent shake when health is under 25%.""")
        query += "\nHUD spec: design/ux/hud.md."
    if name == "community-manager":
        put(project, "production/qa/release.md", "Release 1.1.0. JIRA-4821 verified fixed and shipped.")
    if name == "game-designer":
        with (project / "project.yaml").open("a") as f:
            f.write("  workflow: full\n")
    if name == "creative-director":
        query += ("\nPillars: emergent stories (let a lost survivor reshape future encounters instead of a reset), "
                  "meaningful sacrifice (save the orchard or the healer, never both), lived-in world "
                  "(let abandoned shops become refuges instead of respawning). No clean resets or linear fate. "
                  "Fantasy: lead a fragile community that remembers every loss.")
    from context import supplement
    return query if name == "gameplay-programmer" else query + "\n" + supplement(project, name)

# 每个入口只运行一个代表情境，编号取自上游。自定义情境单独标记。
BRANCHES = {"project-stage-detect":"3", "asset-audit":"5", "security-audit":"4", "ux-review":"2", "design-review":"2",
            "test-evidence-review":"2", "story-readiness":"2", "gameplay-programmer":"2"}


def representatives(catalog):
    return {key: spec for key, spec in catalog.items()
            if key.split("/")[2] == BRANCHES.get(key.split("/")[1], "1")}
