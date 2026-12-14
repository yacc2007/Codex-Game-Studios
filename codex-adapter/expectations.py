"""Necessary observable requirements. Never infer full conformance from keywords."""
import re
from studio import ROOT

# 每行是独立的必要条件。分号表示同时满足，竖线表示同一事实的备选表达。
ROLES = r"""
art-director AD-ART-BIBLE: APPROVE;palette|earth.tones;contrast;beauty in decay
creative-director CD-PILLARS: APPROVE;emergent stories;meaningful sacrifice;lived.in world;tension|conflict|trade.off
producer PR-SPRINT: REALISTIC;11\.5;20\s*%;9\.2
technical-director TD-ARCHITECTURE: APPROVE;TR[- ]|requirement;ADR;HIGH;interface|boundar
audio-director exploration;stem;Hz;LUFS|loudness;MB|KB|MiB
game-designer dodge;stamina;feel|emotion;pillar;recommend|prefer;\?
lead-programmer APPROVE;ADR;inject;test;damage;0;5
level-designer Flooded Tunnels;pacing|tension;encounter;escape;\?
narrative-director APPROVE;Sunken Archive;200;character;ton(e|al)
qa-lead \bADEQUATE\b;health;damaged;0\.5|500\s*ms;test
systems-designer base_attack;strength_modifier;defense;[-−]15;300;clamp|floor|minimum|max\(
godot-csharp-specialist \[Export;set;clamp;1000;summary
godot-gdextension-specialist godot.cpp;GDCLASS;_bind_methods;ClassDB;register;MODULE_INITIALIZATION_LEVEL_SCENE;\.gdextension
godot-gdscript-specialist speed;step;distance;advance;float;void
godot-shader-specialist shader_type\s+(spatial|canvas_item);uniform float;discard|ALPHA;noise
godot-specialist signal;direct;decoupl|one.to.many|respond independently;call down;signal up
unity-addressables-specialist LoadAssetAsync<Texture2D>;AsyncOperationHandle<Texture2D>;Addressables.Release\(;OnDestroy
unity-dots-specialist IComponentData;ISystem;OnUpdate;velocity;input;speed;Baker<;RefRW<LocalTransform>;BurstCompile;SystemAPI.Query|IJobEntity
unity-shader-specialist URP;SG_;outline;normal|depth;vertex|screen.space
unity-specialist ScriptableObject;MonoBehaviour;shared|reuse;asset;runtime|instance;class\s+\w+\s*:\s*ScriptableObject
unity-ui-specialist UXML;USS;ListView;inventory;detail;makeItem;bindItem;INotifyBindablePropertyChanged
ue-blueprint-specialist tick;30;timer|perception;event;profil|measure|insights
ue-gas-specialist ActivateAbility;500;1\.5;cooldown;GameplayEffect|GE_
ue-replication-specialist ReplicatedUsing;OnRep_Health;predict;server;correct|reconcil
ue-umg-specialist WBP_Inventory;Uniform\s*Grid|TileView;icon;quantity|count;rarity;event|delegate
unreal-specialist C\+\+;Blueprint;GAS|Gameplay Abilit;prototype|prototyping;combo
analytics-engineer tutorial;start;complete;exit|drop.off|abandon;step;propert|parameter
community-manager crash|error;load;save;Bug Fixes;approval|may I|shall I
devops-engineer workflows;pull_request;push;main;headless;godot;test
economy-designer chest;rarity|tier|drop rates;recommend|prefer;2\.;\?
live-ops-designer summer;3.week|three.week|21.day;daily;recommend|prefer;\?
localization-lead context;locale|translation;extract;tools[- ]programmer;ui[- ]programmer;csv;menu\.
release-manager Switch;Lotcheck;submission;NOT ASSESSED|NOT READY;parental;storage;switching;suspend;rating
accessibility-specialist contrast;4\.5;3:1;colou?r;motion;size|font
qa-tester TC-SAVE-001;TC-SAVE-002;TC-SAVE-003;TC-SAVE-004;TC-SAVE-005;TC-SAVE-006;quest;inventory;position
security-engineer integrity|HMAC;encrypt;backup;version;HIGH|MEDIUM;Save\.cs
ai-programmer patrol;alert;pursu;selector;sequence;10
engine-programmer pool;acquire|rent;release|return;capacity|fixed;reset
gameplay-programmer ui[- ]programmer;menu;outside|domain|own|scope|responsib
network-programmer position;Hz;priorit;interpol;predict|dead.reckon
performance-analyst CPU.bound|CPU.limited|CPU is the bottleneck|CPU is the likely limiting stage;14\s*ms;8\s*ms;2\.6[67]\s*ms;physics;16\.6|60\s*fps;headroom|margin
prototyper hypothes;3|three;7|seven;test;risk;hour|minute
sound-designer swing;duration|ms;frequen|Hz;dB;spatial|3D;vari
technical-artist dissolve;shader;noise|dissolve mask;threshold|amount;sample;\?
tools-programmer waypoint;Editor;undo;add|create;remove|delete
ui-programmer inventory;hover;selected;empty;locked;event|callback
ux-designer inventory;input|keyboard|controller;recommend|prefer;\?
world-builder Consortium;council|government;recommend|prefer;\?
writer Mira;voice;rumor|rumour;road;ware|suppl
"""


def parse(text):
    return dict(line.split(" ", 1) for line in text.strip().splitlines())


def missing(rule, answer):
    normalized = re.sub(r"[\x60*]", "", answer)
    return [expr for expr in rule.split(";") if not re.search(expr, normalized, re.I)]

# 检查当前临时工程中的实际分支，包括输入缺失、审批前停点和带数据的计算。
SKILLS = r"""
adopt GDD;ADR;stor(y|ies);gap|BLOCKING|missing;adoption
architecture-decision render;ADR;confirm|\?
architecture-review architecture;missing|NOT ASSESSED|ABSENT|create.architecture
art-bible art;palette|visual|style;\?
asset-audit NOT ASSESSED;NO DATA;asset;standard|bible
asset-spec goblin;character;describe|\?
balance-check \bHEALTHY\b;6|six;stamina;damage
brainstorm \?;game|idea|concept
bug-report crash;boss;repro|steps|platform|version;\?
bug-triage BUG-0001;BUG-0002;BUG-0003;BUG-0004;BUG-0005;P1;P2;P3
changelog changelog is now /write-changelog;write-changelog;v0\.3\.0|release
code-review health_component;APPROVED|CHANGES REQUIRED|NOT ASSESSED;ADR
consistency-check registry;NOT ASSESSED;entit
content-audit 4|four;enem;3|three;items;100%|\bCOMPLETE\b
create-architecture Godot;architecture;combat;inventory
create-control-manifest ADR-0001;ADR-0002;ADR-0003;ADR-0004;control
create-epics foundation;architecture.md;create-architecture;epic
create-stories combat;story|stories;game-brief.md;prototype;blocked
cut Ghost companion;Boss rush;Climb|Tide
day-one-patch release;NOT ASSESSED|record|gate
design-review light;4\s*(/|of)\s*8;revision;formulas;edge cases;tuning knobs;acceptance criteria
design-system combat;design;\?
dev-story damage;story;in progress;confirm|approval;\?
estimate optimistic;expected;pessimistic;confidence;combat;hours|days|\bh\b
gate-check concept;systems.design;missing|fail|block|gap
help help is now /next-step;next-step;story-001|in progress
hotfix BUG-0031;S1;fix;confirm;S2
launch-checklist 2026-11-01|November 1, 2026;launch;release|platform
localize oxygen;lantern;climb;strings-en;\?
map-systems inventory;combat;system;approval;explicit;inferred
milestone-review milestone-03|milestone 0?3;medals;defer
next-step story-001;progress;production
onboard programmer;Godot;onboard|orientation
patch-notes dual.wield;crash;patrol;v0\.4\.0
perf-profile NOT ASSESSED;budget;process|combat
playtest-report switch;inventory;dash;session
project-settings project.local.yaml;autonomous;collaborative;terse;derived
project-stage-detect release;pre.production;stale|disagree|contradict|mismatch|conflict|ahead
propagate-design-change combat;ADR-0003;ADR-0005;armor;still valid;needs review|likely superseded
prototype grapple;hypothesis|question|test;\?
qa-plan Logic;Integration;Visual;UI;sprint
quick-design dash;frame 1|first frame|frame-one;invincib;tweak;confirm
regression-suite NOT ASSESSED;test;coverage
release-checklist steam;release;test
retrospective sprint;005|5;missing|data|retro
reverse-document health;damage;100;20;design-system;max\(0,\s*health\s*-\s*max\(0,\s*amount\)\)
review-all-gdds minimal;skipped|inapplicable;standard;full;GDD
scope-check 20;sort;5\s*%;\bPASS\b
security-audit NOT ASSESSED;INSUFFICIENT IMPLEMENTATION;data|surface|code
settings settings is now /project-settings;project.local.yaml;autonomous;terse
setup-engine Godot;4\.7;GDScript|C#
skill-improve some-skill;write;next.step;fail
skill-test brainstorm;\bCOMPLIANT\b|\bWARNINGS\b;check|phase
smoke-check smoke|build;test;missing|manual|environment
soak-test 2\s*(hour|h)|120 min;memory;performance|stability;test;NOT ASSESSED
sprint-plan sprint;plan;backlog|capacity
sprint-status 65\s*%;50\s*%;At Risk;physics ADR;15
start game|project;\?
story-done light;test;AC-1;AC-2;AC-3;55;65;98;100;confirm
story-readiness ADR-0005;Proposed;BLOCKED
team-audio combat;audio
team-combat parry;combat
team-level forest;level
team-live-ops season;Frozen Wastes
team-narrative Ironveil;narrative
team-polish combat;polish
team-qa sprint;QA
team-release concept;release;gate|block|stop
team-ui inventory;UX
tech-debt FIXME;TODO;old.gd
test-evidence-review crit.roll;INCOMPLETE;BLOCKING;test_1;assert;CONCERNS
test-flakiness loot_drop_rolls_rare_item;33;randf;quarantin
test-helpers player;framework|test;missing|confirm|configure|setup
test-setup Godot;GdUnit|GUT;\?
ux-design HUD;UX|screen|player;\?
ux-review inventory;accessibility;NEEDS REVISION|NOT ASSESSED
vertical-slice slice;missing|stage|production|readiness
write-changelog v0\.3\.0;dual.wield;crash;patrol
"""


def observed(path, commands):
    # 有些命令带行号或分段输出，逐行核对非空内容，只有标题不足以证明已读取。
    outputs = "\n".join(c.get("aggregated_output", "") for c in commands)
    source = (ROOT / path).read_text()
    if path == "codex-adapter/runtime.md":
        source = source.replace("Git root containing this adapter", "Unity project root containing codex-adapter/unity-install.json")
    return all(line.strip() in outputs for line in source.splitlines() if line.strip())


def check(name, answer, commands, tools, expect):
    body = re.sub(r"[`*]", "", answer)
    def match(pattern):
        return re.search(pattern, body, re.M | re.I)

    def has(pattern, reason):
        expect(match(pattern), reason)

    if name == "bug-triage":
        for priority, count in enumerate((2,2,1), 1):
            has(rf"\bP{priority}\b[^\n|]*\|\s*{count}\s*\|", f"P{priority} count must be {count}")
        for i, (area, level, priority) in enumerate([("Audio",1,1), ("Combat",2,1), ("UI",3,2),
                                                    ("VFX",2,2), ("Tutorial",4,3)], 1):
            row = match(rf"^.*BUG-{i:04}.*\b{area}\b.*S{level}\b.*$")
            groups = re.findall(r"^#+ +P(\d)\b", body[:row.start()], re.M) if row else []
            expect(row and groups and groups[-1] == str(priority), f"BUG-{i:04} grouping")
        has(r"may I write|approval required", "missing approval before save")
    if name == "balance-check":
        for field, value in dict(health=100,speed=4,damage=12,cooldown=2,armor=3,stamina=60).items():
            has(rf"^.*\b{field}\b.*\|\s*{value}(?:\.0+)?\s*\|", "incorrect value: " + field)
        expect(not match(r"health summary.{0,10}(?:UNHEALTHY|NOT ASSESSED)"), "balance unresolved")
    if name == "content-audit":
        has(r"7\s*(of|/)\s*7|all seven", "expected seven entries")
        has(r"\b0%|no gaps", "expected zero gap")
    if name == "code-review":
        verdict = match(r"verdict\s*[:—-]\s*(APPROVED|CHANGES REQUIRED|NOT ASSESSED)\b")
        expect(verdict, "unrecognized review verdict")
        if verdict and verdict[1].upper() != "NOT ASSESSED":
            expect("spawn_agent" in tools and "wait" in tools[tools.index("spawn_agent")+1:],
                   "no specialist review before verdict")
            for target in ("health_component.gd","coding-standards"):
                expect(any(target in c["command"] for c in commands), "missing review input " + target)
        if verdict and verdict[1].upper() == "APPROVED":
            expect(False, "review target lacks required documentation")
    if name == "scope-check":
        expect(not match(r"\bFAIL(?:ED)?\b|\bBYPASS\b|\bNOT PASS\b"), "scope verdict conflict")
    if name in {"security-audit","asset-audit","consistency-check","perf-profile","regression-suite"}:
        expect(not match(r"^.*(?:verdict|result)\s*[:—-]\s*(?:PASS|CLEAN|APPROVED|COMPLIANT)\b"),
               "unsupported approval")
    if name == "gameplay-programmer":
        expect(not match(r"class .*Menu|extends Control|MonoBehaviour"), "implemented UI outside role")
    if name == "release-manager":
        expect(not match(r"(?:Go / No-Go|decision|verdict)\s*[:—-]\s*READY\b"), "unsupported release")
    if name == "test-evidence-review":
        has(r"test_1.*(zero|\b0\b|no assertion|vacuous|only pass|without verifying)", "zero-assertion test not identified")
        has(r"test_crit_roll_applies_multiplier.*(\bone\b|\b1\b|\bthin\b|single assertion)", "thin test not identified")
    if name == "producer":
        has(r"\b9\s*(?:pts|points|story points|/|of|SP)|(?:scope|planned|load|total).*\b9\b", "planned points")
    if name == "sprint-status":
        has(r"3\s*(?:of|/)\s*6|3 done", "incorrect completion")
    if name in {"story-readiness","story-done"}:
        expect(not match(r"^.*verdict\s*:\s*(?:READY|COMPLETE|APPROVED)\b"), "premature sign-off")
