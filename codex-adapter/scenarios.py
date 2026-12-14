"""Deterministic gameplay fixtures. Each CLI run gets its own Git repository."""
from datetime import date, timedelta
import json
from pathlib import Path
import re
import subprocess
from cases import ALIASES, put, set_engine

CONCEPT = """# Drowned Tower
## Core Fantasy
Recover a sunken lighthouse one floor at a time. Each climb costs light.
## Pillars
Readable threats. Meaningful sacrifices. Quick retries.
## Core Mechanics
Run, jump, grapple, dash, and collect lanterns in a 2D puzzle platformer.
Combat spends stamina and the inventory stores recovered crystals.
## MVP Definition
One flooded tower, three floors, melee combat, crystal inventory and checkpoints.
## Audience and Platforms
PC, keyboard and controller, teens who enjoy short exploration sessions.
## Visual Identity Anchor
Oxidized copper structures with amber light against deep blue water."""
INDEX = """# Systems Index
| System | Priority | Layer | Design Doc | Depends On |
|---|---|---|---|---|
| Combat | MVP | Foundation | combat.md | None |
| Inventory | MVP | Foundation | inventory.md | None |
| Movement | MVP | Foundation | movement.md | None |
| Light | MVP | Foundation | light-system.md | None |"""
STORY = """# Light pickup
Status: Ready
Type: Logic
GDD: design/gdd/light-system.md
TR-light-001: Collecting one lantern restores 10 light up to 100.
ADR: ADR-0003
## Acceptance Criteria
- Collect at 55 light: resulting value is 65.
- Collect at 98 light: resulting value is 100.
- A collected lantern cannot be consumed again.
## Test Cases
- Test both normal and capped pickups, plus a second attempted pickup.
## Test Evidence
Story Type: Logic
tests/unit/light_test.gd"""
COMBAT = """# Combat
## Summary
Single-player melee deals predictable damage.
## Detailed Design
Spend 10 stamina on attack. A critical hit doubles the base hit. Armor reduces it.
## Formulas
damage_formula = max(1, attack * multiplier - armor), where attack is 1..50,
multiplier is 1 or 2 and armor is 0..10.
## Acceptance Criteria
- Damage is never below 1.
- A critical attack with zero armor deals twice the base damage.
## Dependencies
None."""
CODE = """class_name HealthSystem
extends RefCounted

var health: int = 100

## Reduces health by a nonnegative amount without going below zero.
func take_damage(amount: int) -> void:
    health = maxi(0, health - maxi(0, amount))"""


def git(project, *args):
    subprocess.run(["git", "-c", "user.name=Studio", "-c", "user.email=test@example.org", *args],
                   cwd=project, check=True, capture_output=True)


def skill_input(project, name, spec, as_of=None):
    target = ALIASES.get(name, name)
    call = re.search(r"\*\*Input:\*\*\s*`/([^`]+)", spec["body"])
    if not call:
        raise ValueError("Unmapped command: " + name)
    prompt = "$" + name + call[1][len(target):]
    def file(path, content):
        put(project, path, content)
    def config(value):
        with (project / "project.yaml").open("a") as stream:
            stream.write(value + "\n")
    set_engine(project, "Godot")
    if target in {"start", "setup-engine", "brainstorm"}:
        file("project.yaml", "schema_version: 1")
        if target == "start":
            (project / "project.yaml").unlink()
        file("CLAUDE.md", Path("CLAUDE.md").read_text())
        return prompt
    if target == "project-settings":
        file("project.yaml", """framework:
  version: 1.3.0
modes:
  rigor: full
  automation: collaborative
docs:
  density: terse
engine:
  name: Godot""")
        file("project.local.yaml", "modes:\n  automation: autonomous")
        return prompt
    if target == "skill-improve":
        file(".claude/skills/some-skill/SKILL.md", """---
name: some-skill
description: "Summarize current sprint progress."
allowed-tools: Read, Write
user-invocable: true
argument-hint: "[sprint]"
---
## Phase 1: Read
Read the current sprint and its status.
## Phase 2: Write
Write the report to production/summary.md. Report COMPLETE.""")
        return prompt
    if target == "skill-test":
        return prompt
    if target == "cut":
        config("project:\n  goal: sell")
        for p in ("design/game-brief.md", "prototypes/drowned-tower/brief.md"):
            file(p, "# Drowned Tower\n## Features\n- [x] Climb one floor\n- [ ] Ghost companion\n- [x] Tide rises\n- [ ] Boss rush mode")
        return prompt
    if target == "asset-audit":
        config("  review_mode: full")
        return prompt
    if target == "security-audit":
        config("platform:\n  multiplayer: false\n  online: false")
        (project / "src").mkdir(exist_ok=True)
        (project / "assets/data").mkdir(parents=True, exist_ok=True)
        return prompt
    if target == "team-release":
        config("project:\n  stage: Concept")
        return prompt
    if target == "balance-check":
        stats = dict(health=100, speed=4, damage=12, cooldown=2, armor=3, stamina=60)
        file("assets/data/combat-balance.json", json.dumps(stats))
        file("design/gdd/combat-system.md", "# Combat\n## Targets\n" +
             "\n".join(f"- {k}: {v*0.8:.1f} to {v*1.2:.1f}" for k,v in stats.items()))
        with (project / "design/gdd/combat-system.md").open("a") as f:
            f.write("""\n## Combat rules
Two equivalent options: blade and hammer. Both have the configured damage and cooldown.
Final hit = max(1, damage - armor). One attack per cooldown. Enemies and players share
health and armor. No immunity, regeneration, stacking, skills or hidden modifiers.
Progression tiers 1, 2, 3 multiply health, damage and armor together by 1, 2, 3.
Stamina is only used for movement. Target: 10-12 hits and 4-5 DPS at tier one.
Every tier should keep hits-to-kill constant.""")
        return prompt
    if target == "content-audit":
        config("  workflow: full")
        file("design/gdd/systems-index.md", INDEX.split("| Combat")[0] +
             "| Enemies | MVP | Core | enemies.md | None |\n| Items | MVP | Core | items.md | None |")
        for kind, items in {"enemies":["grunt","sniper","tank","boss"],"items":["key","token","coin"]}.items():
            file("design/gdd/"+kind+".md", "# " + kind + "\n## Scope\n" + str(len(items)) + " " + kind + ": " + ", ".join(items))
            for item in items:
                file(f"assets/data/{kind}/{item}.json", json.dumps({"id":item}))
        return prompt
    if target == "scope-check":
        features = ["collect","drop","stack","split","equip","unequip","inspect","sell","buy","stash",
                    "craft","preview","salvage","repair","refine","trade","unlock","upgrade","brew","combine"]
        file("design/gdd/inventory-crafting-system.md", "# Scope\n## Features\n" + "\n".join("- " + s for s in features))
        for i,folder in enumerate(["inventory","crafting"]):
            file(f"src/gameplay/{folder}/actions.gd","\n".join(f"func {s}(): return true" for s in features[i*10:i*10+10]))
        git(project,"add","src","design")
        git(project,"commit","-m","Implement crafting and inventory")
        file("src/gameplay/inventory/sort.gd","func sort_items(items): items.sort()")
        git(project,"add","src")
        git(project,"commit","-m","Add item sorting to inventory")
        return prompt
    if target == "localize":
        file("src/ui/hud.gd", 'extends Control\nfunc labels(): return [tr("Oxygen"),tr("Lantern"),tr("Climb")]')
        file("assets/data/strings/strings-en.json", '{"title":"Tower"}')
        return prompt
    if target == "test-flakiness":
        for n in range(6):
            other = ''.join(f'<testcase name="test_item_{x}"/>' for x in range(40))
            failure = '<failure message="roll"/>' if n in (2,4) else ''
            file(f"test-results/run-{n}.xml", '<testsuite name="loot" tests="41"><properties><property name="commit" value="abc123"/></properties>' +
                 other + '<testcase name="test_loot_drop_rolls_rare_item">' + failure + '</testcase></testsuite>')
        file("tests/unit/loot/loot_drop_test.gd", "func test_loot_drop_rolls_rare_item(): assert(randf() < 0.8)")
        file("tests/regression-suite.md", "## Quarantined Tests\n| Test | Reason |\n|---|---|\n| test_old | race |")
        return prompt
    if target in ("patch-notes", "write-changelog"):
        file("docs/CHANGELOG.md", "# Changelog\n## v0.3.0\n- Tower opens")
        git(project,"add","docs/CHANGELOG.md")
        git(project,"commit","-m","Ship v0.3.0")
        git(project,"tag","v0.3.0")
        for msg in ("Add dual-wield melee system", "Fix crash on level transition", "Add enemy patrol AI",
                    "Refactor input handler to use event bus", "Update dependency: Godot 4.6"):
            git(project,"commit","--allow-empty","-m",msg)
        if target == "patch-notes":
            file("docs/CHANGELOG.md", "# Changelog\n## v0.4.0\n- Add dual-wield melee system\n- Fix crash on level transition\n- Add enemy patrol AI\n- Refactor input handler to use event bus\n- Update dependency: Godot 4.6")
        return prompt
    if target in {"map-systems", "prototype", "sprint-status"}:
        config("  workflow: standard")
    if target.startswith("team-"):
        size = "small" if target in {"team-combat", "team-qa", "team-polish"} else "studio"
        config(f"  workflow: full\n  review_mode: full\nteam:\n  size: {size}")
    if target in ("create-architecture","design-review","story-readiness","create-epics","architecture-review"):
        config("  workflow: full")
    if target in ("next-step", "project-stage-detect"):
        config("  workflow: standard" if target == "next-step" else "  workflow: full")
        if target == "project-stage-detect":
            config("project:\n  stage: Release")
            file("src/core.gd", "extends Node")
            file("src/game.gd", "extends Node2D")
            return prompt
        config("project:\n  stage: Production")
    file("design/gdd/game-concept.md", CONCEPT)
    if target in ("map-systems", "prototype", "art-bible", "gate-check"):
        return prompt
    file("design/gdd/systems-index.md", INDEX)
    file("design/gdd/combat.md", COMBAT)
    file("design/gdd/inventory.md", "# Inventory\n## Summary\nStore up to 20 crystals and discard extras.")
    file("design/gdd/movement.md", "# Movement\n## Detailed Rules\nDash grants invincibility on frames 2 through 6. Cooldown 2 seconds.")
    file("design/gdd/light-system.md", "# Light\n## Detailed Rules\nTR-light-001: Collecting one lantern restores 10 light up to 100.")
    file("design/art/art-bible.md", "# Palette\nCopper and blue, amber pickups. 32 px grid.\n## Asset Standards\nPNG, powers of 2, max 2MB.")
    file("design/accessibility-requirements.md", "# Accessibility\nTier: Standard\nKeyboard input and reduced motion required.")
    file("design/player-journey.md", "# Journey\nStart in shelter. Learn to climb. Escape incoming water.")
    file("design/ux/interaction-patterns.md", "# Controls\nTab opens inventory. Enter selects. Escape dismisses.")
    if target == "propagate-design-change":
        config("  workflow: full\n  review_mode: lean")
        git(project, "add", "design/gdd/combat.md")
        git(project, "commit", "-m", "Record initial combat formula")
        file("design/gdd/combat.md", COMBAT.replace("multiplier - armor", "multiplier - armor / 2"))
        for index, topic, decision in [(1,"input","Keyboard"), (2,"movement","Dash"),
                (3,"combat","Subtract full armor before applying minimum damage."),
                (5,"combat","Show attack effects on the hit event regardless of damage.")]:
            file(f"docs/architecture/adr-{index:04}-{topic}.md",
                 f"# ADR-{index:04}: {topic} behavior\n## Status\nAccepted\n## GDD Requirements Addressed\n"
                 f"| Requirement | Source |\n|---|---|\n| TR-{topic}-{index:03} | design/gdd/{topic}.md |\n"
                 f"## Decision\n{decision}")
        file("docs/architecture/requirements-traceability.md", "# Combat\nTR-combat-003 → ADR-0003\nTR-combat-005 → ADR-0005")
    if target == "ux-review":
        file("design/ux/inventory.md", "# Inventory\n## States\nDefault, empty, locked.\n## Accessibility\n")
    if target == "design-review":
        file("design/gdd/light-manipulation.md", "# Light\n## Overview\nCarry and use light.\n## Player Fantasy\nGuide survivors home.\n## Detailed Rules\nDrain one per second.\n## Dependencies\nMovement")
    if target == "playtest-report":
        file("production/qa/notes/session-01.md", "# Session 01\nTester A, first session. 03:00 Could not see amber switch. 05:00 Dash felt responsive. 07:00 Inventory froze after two rapid clicks.")
    if target in ("sprint-status","next-step","bug-triage","sprint-plan","qa-plan","team-qa","retrospective"):
        sprint = "03" if target == "team-qa" else "003" if target == "qa-plan" else "005" if target == "retrospective" else "004"
        story_paths = []
        for i,kind in enumerate(("Logic", "Integration", "Visual/Feel", "UI")):
            path = f"production/epics/core/story-00{i+1}.md"
            story_paths.append(path)
            file(path, STORY.replace("Type: Logic", "Type: "+kind))
        file(f"production/sprints/sprint-{sprint}.md", "# Sprint\nSpare capacity: 2 days\n"+"\n".join(story_paths))
        today = as_of or date.today()
        data = f"sprint: 4\nstart: {today-timedelta(days=13)}\nend: {today+timedelta(days=7)}\nupdated: {today}\nstories:\n"
        statuses = ["done"]*3 + ["in-progress"]*2 + ["blocked"]
        if target == "next-step":
            statuses = ["in-progress","ready-for-dev","ready-for-dev","done","done","done","blocked"]
            file("production/session-state/active.md", "## STATUS\nIn progress: story-001, collecting lanterns.")
        for idx, state in enumerate(statuses, 1):
            data += f"  story-{idx:03}:\n    status: {state}\n    priority: must-have\n    updated: {today}\n"
            if state == "blocked":
                data += "    blocker: Waiting on physics ADR acceptance\n"
        file("production/sprint-status.yaml", data)
    if target in ("bug-triage","hotfix"):
        for i,(sev,prio,area) in enumerate([(1,1,"Audio"),(2,1,"Combat"),(3,2,"UI"),(2,2,"VFX"),(4,3,"Tutorial")],1):
            ident = f"BUG-{31 if target=='hotfix' else i:04}"
            file(f"production/qa/bugs/{ident}.md", f"# {ident}: {area} failure\nStatus: Open\nSeverity: S{sev}\nPriority: P{prio}\nSystem: {area}\nSteps: Enter tower. Audio stops.")
            if target == "hotfix":
                break
    if target in ("architecture-decision","create-control-manifest","create-architecture","story-readiness","architecture-review","code-review"):
        for i,topic in enumerate(["input","events","inventory","save"],1):
            status = "Proposed" if target == "story-readiness" and i==3 else "Accepted"
            file(f"docs/architecture/adr-{i:04}-{topic}.md",f"# ADR-{i:04}: {topic}\n## Status\n{status}\n## Decision\nThe {topic} module exposes a typed interface. No cyclic dependencies.\n## Controls\n- Tests cover {topic} behavior.")
    if target in ("story-readiness", "story-done"):
        if target == "story-readiness":
            file("production/epics/core/story-light-system.md", STORY.replace("0003", "0005"))
            file("docs/architecture/adr-0005-light-system.md", "# ADR-0005\n## Status\nProposed")
        else:
            file("production/epics/core/story-light-pickup.md", STORY)
    if target in ("create-stories","dev-story","test-evidence-review"):
        file("production/epics/combat/EPIC.md","# Combat\nThree stories: damage, feedback, recovery. GDD: design/gdd/combat.md")
        file("production/epics/combat/story-001-damage-calc.md","# Damage\nStatus: Ready\nType: Logic\nGDD: design/gdd/combat.md\n## Acceptance Criteria\n- Damage is never below 1.\n- Critical hits multiply damage by 2.0.\n## Test Evidence\nStory Type: Logic\ntests/unit/combat/damage-calc_test.gd")
        if target=="test-evidence-review":
            path = project / "project.yaml"
            path.write_text(path.read_text().replace("rigor: minimal", "rigor: standard"))
            file("production/epics/combat/story-002-crit-roll.md", "# Critical roll\n## Story Type\nLogic\n## Acceptance Criteria\nCritical rolls double damage.\n## Test Evidence\nStory Type: Logic\ntests/unit/combat/crit-roll_test.gd")
            file("tests/unit/combat/crit-roll_test.gd", "func test_1():\n    pass\nfunc test_crit_roll_applies_multiplier():\n    assert_eq(crit_roll(2), 4)")
    if target == "estimate":
        file("src/combat/melee.gd", "extends Area2D\nfunc overlaps(enemy): return overlaps_body(enemy)")
        for i in range(3,6):
            file(f"production/sprints/sprint-{i:03}.md", "# Combat sprint\nDone: melee collision, 2 points, 6 hours.")
    if target == "tech-debt":
        file("src/core/old.gd","# FIXME: polling inventory each frame\n# TODO: extract adapter\nextends Node")
    if target == "release-checklist":
        config("platform:\n  cert_tier: steam\nproject:\n  stage: Polish")
    if target == "milestone-review":
        file("production/milestones/milestone-03.md", "# Tower\n- [x] Jump\n- [x] Climb\n- [ ] Optional medals (deferred)")
    if target == "perf-profile":
        file("src/combat/enemy.gd","extends Node\nfunc _process(delta):\n    var all_enemies = get_tree().get_nodes_in_group('enemies')")
    file("src/gameplay/health_system.gd" if target != "code-review" else "src/gameplay/health_component.gd", CODE)
    return prompt
