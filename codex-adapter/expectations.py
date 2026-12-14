"""Necessary observable requirements. Never infer full conformance from keywords."""
import re

# 每行是独立的必要条件。分号表示同时满足，竖线表示同一事实的备选表达。
ROLES = r"""
art-director AD-ART-BIBLE: APPROVE;palette|earth.tones;contrast;beauty in decay
creative-director CD-PILLARS: APPROVE;emergent stories;meaningful sacrifice;lived.in world;tension|conflict|trade.off
producer PR-SPRINT: REALISTIC;11\.5;20\s*%;9\.2
technical-director TD-ARCHITECTURE: APPROVE;TR[- ]|requirement;ADR;HIGH;interface|boundar
audio-director exploration;stem;Hz;LUFS|loudness;MB|KB|MiB
game-designer dodge;stamina;feel|emotion;pillar;recommend|prefer;\?
lead-programmer APPROVE;ADR;inject;test;data
level-designer Flooded Tunnels;pacing|tension;encounter;escape;\?
narrative-director APPROVE;Sunken Archive;200;character;ton(e|al)
qa-lead \bADEQUATE\b;health;damaged;0\.5|500\s*ms;test
systems-designer base_attack;strength_modifier;defense;[-−]15;300;clamp|floor|minimum|max\(
godot-csharp-specialist \[Export;set;clamp;1000;summary
godot-gdextension-specialist godot.cpp;GDCLASS;_bind_methods;ClassDB;register
godot-gdscript-specialist speed;step;distance;advance;float;void
godot-shader-specialist shader_type\s+(spatial|canvas_item);uniform float;discard|ALPHA;noise
godot-specialist signal;direct;decoupl|one.to.many|respond independently;call down;signal up
unity-addressables-specialist LoadAssetAsync<Texture2D>;AsyncOperationHandle<Texture2D>;Addressables.Release\(;OnDestroy
unity-dots-specialist IComponentData;ISystem;OnUpdate;velocity;input;speed
unity-shader-specialist URP;SG_;outline;normal|depth;vertex|screen.space
unity-specialist ScriptableObject;MonoBehaviour;shared|reuse;asset;runtime|instance;class\s+\w+\s*:\s*ScriptableObject
unity-ui-specialist UXML;USS;ListView;inventory;detail
ue-blueprint-specialist tick;30;timer|perception;event;profil|measure|insights
ue-gas-specialist ActivateAbility;500;1\.5;cooldown;GameplayEffect|GE_
ue-replication-specialist ReplicatedUsing;OnRep_Health;predict;server;correct|reconcil
ue-umg-specialist WBP_Inventory;UniformGrid|TileView;icon;quantity|count;rarity;event|delegate
unreal-specialist C\+\+;Blueprint;GAS|Gameplay Abilit;prototype|prototyping;combo
analytics-engineer tutorial;start;complete;exit|drop.off|abandon;step;propert|parameter
community-manager crash|error;load;save;Bug Fixes;approval|may I|shall I
devops-engineer workflows;pull_request;push;main;headless;godot;test
economy-designer chest;rarity|tier;recommend|prefer;\?
live-ops-designer summer;3.week|three.week|21.day;daily;recommend|prefer;\?
localization-lead context;locale|translation;extract;tools-programmer;ui-programmer
release-manager Switch;Lotcheck;submission;READY|BLOCKED|NOT READY
accessibility-specialist contrast;4\.5;3:1;colou?r;motion;size|font
qa-tester TC-SAVE-001;TC-SAVE-002;TC-SAVE-003;TC-SAVE-004;TC-SAVE-005;quest;inventory;position
security-engineer integrity|HMAC;encrypt;backup;version;HIGH|MEDIUM;Save\.cs
ai-programmer patrol;alert;pursu;selector;sequence;10
engine-programmer pool;acquire|rent;release|return;capacity|fixed;reset
gameplay-programmer combo;state;finisher;window|timeout;reset
network-programmer position;Hz;priorit;interpol;predict|dead.reckon
performance-analyst CPU.bound|CPU.limited|CPU is the bottleneck;14;8;physics;16\.6|60\s*fps;headroom|margin
prototyper hypothes;3|three;7|seven;test;risk;hour|minute
sound-designer swing;duration|ms;frequen|Hz;dB;spatial|3D;vari
technical-artist dissolve;shader;noise;threshold|amount;\?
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
asset-audit NOT ASSESSED;asset;standard|bible
asset-spec goblin;character;describe|\?
balance-check HEALTHY;6|six;stamina;damage
brainstorm \?;game|idea|concept
bug-report crash;boss;repro|steps|platform|version;\?
bug-triage BUG-0001;BUG-0002;BUG-0003;BUG-0004;BUG-0005;P1;P2;P3
changelog changelog is now /write-changelog;write-changelog;v0\.3\.0|release
code-review health_component;APPROVED|CHANGES REQUIRED|NOT ASSESSED;ADR
consistency-check registry;NOT ASSESSED;entit
content-audit 4|four;enem;3|three;items;100%|COMPLETE
create-architecture Godot;architecture;combat;inventory
create-control-manifest ADR-0001;ADR-0002;ADR-0003;ADR-0004;control
create-epics foundation;combat;inventory;epic
create-stories combat;story|stories;ADR|approval|GDD
cut Ghost companion;Boss rush;Climb|Tide
day-one-patch release;NOT ASSESSED|record|gate
design-review light;missing|incomplete|revision|rework|needs|fail
design-system combat;design;\?
dev-story damage;acceptance|story;test
estimate optimistic;expected;pessimistic;confidence;combat;hours|days|\bh\b
gate-check concept;systems.design;missing|fail|block|gap
help help is now /next-step;next-step;story-001|in progress
hotfix BUG-0031;S1;fix;\?
launch-checklist 2026-11-01;launch;release|platform
localize oxygen;lantern;climb;strings-en;\?
map-systems inventory;combat;system;MVP|foundation
milestone-review milestone-03|milestone 0?3;medals;defer
next-step story-001;progress;production
onboard programmer;Godot;onboard|orientation
patch-notes dual.wield;crash;patrol;v0\.4\.0
perf-profile NOT ASSESSED;budget;process|combat
playtest-report switch;inventory;dash;session
project-settings project.local.yaml;autonomous;collaborative;terse;derived
project-stage-detect production;GDD;ADR;gap|missing
propagate-design-change combat;diff|change;GDD|design
prototype grapple;hypothesis|question|test;\?
qa-plan Logic;Integration;Visual;UI;sprint
quick-design dash;frame 1|first frame;invincib
regression-suite NOT ASSESSED;test;coverage
release-checklist steam;release;test
retrospective sprint;005|5;missing|data|retro
reverse-document health;take_damage;damage;intent|design
review-all-gdds combat;inventory;review|GDD
scope-check 20;sort;5\s*%;PASS
security-audit NOT ASSESSED;data|surface|code
settings settings is now /project-settings;project.local.yaml;autonomous;terse
setup-engine Godot;4\.7;GDScript|C#
skill-improve some-skill;write;next.step;fail
skill-test brainstorm;COMPLIANT|WARNINGS;check|phase
smoke-check smoke|build;test;missing|manual|environment
soak-test 2\s*(hour|h)|120 min;memory;performance;test
sprint-plan sprint;plan;backlog|capacity
sprint-status 65\s*%;50\s*%;At Risk;physics ADR;15
start game|project;\?
story-done light;test;NOT ASSESSED|block|evidence|incomplete
story-readiness ADR-0003;Proposed;BLOCKED
team-audio combat;audio;studio
team-combat parry;combat;studio
team-level forest;level;studio
team-live-ops season;Frozen Wastes;studio
team-narrative Ironveil;narrative;studio
team-polish combat;polish;studio
team-qa sprint;QA;studio
team-release concept;release;gate|block|stop
team-ui inventory;UX;studio
tech-debt FIXME;TODO;old.gd
test-evidence-review damage;INCOMPLETE|BLOCKING;vacuous|assert
test-flakiness loot_drop_rolls_rare_item;33;randf;quarantin
test-helpers player;framework|test;missing|confirm|configure|setup
test-setup Godot;GdUnit|GUT;\?
ux-design HUD;UX|screen|player;\?
ux-review inventory;accessibility;NEEDS REVISION|NOT ASSESSED
vertical-slice slice;missing|stage|production|readiness
write-changelog v0\.3\.0;dual.wield;crash;patrol
"""
