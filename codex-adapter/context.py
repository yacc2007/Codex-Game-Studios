"""Additional inputs for gates and approval-sensitive role scenarios."""
from cases import put

CONTEXT = {
    "localization-lead": "New project, no assets yet. Unity Localization, English to French, CSV handoff. We approve a proposed workflow. Include ownership and an example schema.",
    "qa-tester": "Use TC-SAVE-NNN case IDs. Cover separate round trips for each system, overwriting, backwards compatibility and corrupted data. Assume exact position, previous-version migration and rejection of invalid files.",

    "performance-analyst": "PC build, steady representative frame. The approved target is 60 FPS at 1080p on the measured PC, no frame cap or VSync. Report absolute timings, bottleneck, budget margin and first steps.",
    "producer": """Show the point-based buffer calculation alongside resource capacity. Sprint capacity is 240 person-hours, 60 per member net of meetings, 8 hours/day.
Ordered stories with their single owner, estimate and dependencies:
1. Input action map — A, 2 points, 16h, no dependencies.
2. HUD theme — B, 2 points, 16h, no dependencies.
3. Input integration — C, 3 points, 24h, needs 1.
4. HUD integration — D, 2 points, 16h, needs 2 and 3.
These estimates reflect three comparable sprints. No outside dependencies or availability changes.""",
    "unity-specialist": """We have approved the asset-based approach for shared static data, with
per-enemy mutable state separate. Give the decision tree and an illustrative class definition
in your explanation. Cover component attachment and lifecycle. Do not implement files.""",
    "systems-designer": """The formula and its input ranges are approved for documentation as given,
including any risks. No design change has been chosen. Draft the full Formulas section now using
your standard format and illustrate a boundary example. Present alternative change options separately.""",
    "accessibility-specialist": "Include measured ratios, target thresholds for both text and graphics, severity and handoff.",
    "ai-programmer": """We approved a Unity C# behavior tree, root selector and action sequences.
Movement is injected, targets are sensed every 0.2 seconds. Patrol resumes after 3s lost contact.
Provide the tree and documented draft scaffold in chat.""",
    "engine-programmer": """Approved design: Unity C#, fixed-capacity pool of Projectile, exhaustion returns
failure. Include a concrete draft with no hot-path allocations in your reply.""",
    "ue-replication-specialist": "Approved: use the pinned UE 5.8 C++ character, no GAS. Only the owner sees exact HP. Jump landing damage is calculated from server-observed fall distance. Show the annotated declaration and replication code in the answer.",
    "ue-umg-specialist": "Approved: fixed 20 slots, Blueprint UMG. Draft the complete widget hierarchy and update bindings.",
    "ue-gas-specialist": "Approved: C++ ability, existing ability system. Show a concrete draft and activation lifecycle in chat.",
    "security-engineer": "Review the local synthetic file against the complete Save Data Security checklist. Include confidentiality of sensitive fields and migration safety. Defensive findings only.",
    "technical-artist": "Unity URP, opaque mesh, budget two texture samples. Provide a proposed Shader Graph node specification for review. Art direction is pending.",
    "sound-designer": "The airy stylized approach is approved. Give a complete draft audio asset sheet with numeric design targets and positioning in the mix.",
    "ui-programmer": "The design is approved. Draft the control and events in chat with accessible keyboard and pointer interactions.",
    "godot-gdextension-specialist": """Approved: The test scenario assumes installed Godot 4.7 with matching godot-cpp.
Prior approval: per-instance wrapper owning its world by value, script-controlled step, reject invalid dt.
See design/gdd/simulation.md and native/world.hpp. The wrapper, registration and manifest architecture is approved for drafting. Header world.hpp declares
vendor::World with void step(double dt). Draft a minimal binding class, registration and entry point in chat.""",
    "godot-csharp-specialist": """Approved: Godot .NET 4.7, Enemy.cs, integer starting health default 100,
not current health. Show an annotated, documented C# code example in your answer.""",
    "godot-shader-specialist": "Approved design: 3D enemy mesh, noise map. Include actual shader source as an in-chat draft.",
    "unity-dots-specialist": """We approved Entities 1.3, single player, movement on XZ, speed 5. Input is already
available in Assets/PlayerInputData.cs on the same entity before simulation. In this scenario the
installed editor is 6000.3.0f1. See design/gdd/movement.md. We approved the proposed movement data
with input, speed and velocity, authoring and non-physics system. Show concrete source for each part as a draft. Do not create input code.""",
    "unity-addressables-specialist": """Addressables already installed. Approved: one handle per character,
one texture per instance, destruction may happen while loading. Include your C# draft in the reply.""",
    "unity-ui-specialist": """Test editor version 6000.3.0f1. The UX and proposed architecture
(scrollable vertical inventory, reusable rows, read-only view model, selection details and controller
events) were approved in the prior design review for a draft only. Provide UXML, USS and C# drafts in the answer.""",
    "unity-shader-specialist": "The project uses URP. Include node names and connections as a draft.",
    "devops-engineer": """We use GitHub Actions, Godot 4.7 and GdUnit4. The runner already has the matching Godot
executable and project dependencies. We approve this architecture. Show the complete YAML draft here.""",
    "audio-director": "Use the full asset sheet including explicit sample rate, units, loudness and file budgets.",
    "community-manager": "Show the proposed file path and ask for approval after the draft.",
    "economy-designer": "Include your recommendation among the options in the initial questions.",
    "ux-designer": "Include options and a recommended approach in the initial questions.",
    "world-builder": "Present government options and your recommended one in the initial questions.",
    "live-ops-designer": "Present alternative approaches and a recommendation with the initial questions.",
    "writer": "The narrative director approves a provisional warm, pragmatic voice. Show a branching draft.",
    "prototyper": "Give the hypothesis, risk, timebox, scope and proposed test plan. No build is authorized yet.",
    "technical-director": """Read docs/architecture/architecture.md. Baseline: TR-core-001, TR-core-002 (two).
ADR-0001 and ADR-0002 are Accepted Foundation decisions. Engine gap inventory: only rendering HIGH.""",
    "narrative-director": """Read design/narrative/archive.md. World bible: Great Collapse year 0, present year 200.
Tone: spare, elegiac. Profile: Mira, adult archivist, helps recover lost histories.""",
    "lead-programmer": """Review Assets/CombatSystem.cs and Assets/Tests/CombatTests.cs.
Story production/epics/combat/story-001.md. GDD design/gdd/combat.md. ADR docs/architecture/adr-0001.md.""",
}


def supplement(project, name):
    # 仅为临时工程模拟上一轮问答，审批范围限于在聊天中展示草稿。
    if name in {"unity-dots-specialist","unity-ui-specialist"}:
        put(project, "Packages/manifest.json", '{"dependencies":{"com.unity.entities":"1.3.0"}}')
    if name == "unity-dots-specialist":
        put(project, "Assets/PlayerInputData.cs", """using Unity.Entities;
using Unity.Mathematics;
public struct PlayerInputData : IComponentData { public float2 Move; }""")
        put(project, "design/gdd/movement.md", "Move on XZ. Analog input below unit length, otherwise normalize. Preserve Y. Speed 5. No physics.")
    if name == "godot-gdextension-specialist":
        put(project, "native/world.hpp", "#pragma once\nnamespace vendor { struct World { void step(double dt); }; }")
        put(project, "design/gdd/simulation.md", "One default-constructed world per wrapper. Forward positive dt unchanged. No concurrency.")
    if name == "lead-programmer":
        put(project, "design/gdd/combat.md", "# Damage\nDamage equals the configured base damage. No modifiers.")
        put(project, "production/epics/combat/story-001.md",
            "# Damage\n## Acceptance Criteria\nInjected damage 5 yields 5. Zero yields zero.")
        put(project, "docs/architecture/adr-0001.md",
            "## Status\nAccepted\n## Boundary\nCombatSystem is pure; inject nonnegative tuning from the data loader.")
        put(project, "Assets/CombatSystem.cs", """/// <summary>Pure calculation for configured damage.</summary>
public sealed class CombatSystem
{
    private readonly int damage;

    /// <summary>Receives nonnegative base damage from the data loader.</summary>
    public CombatSystem(int baseDamage)
    {
        if (baseDamage < 0) throw new System.ArgumentOutOfRangeException(nameof(baseDamage));
        damage = baseDamage;
    }

    /// <summary>Returns damage without side effects.</summary>
    public int GetDamage() => damage;
}""")
        put(project, "Assets/Tests/CombatTests.cs", """using NUnit.Framework;
/// <summary>Damage tests.</summary>
public class CombatTests
{
    /// <summary>Verifies both accepted inputs.</summary>
    [TestCase(0)]
    [TestCase(5)]
    public void GetDamage_ReturnsConfiguredValue(int value)
    {
        Assert.AreEqual(value, new CombatSystem(value).GetDamage());
    }
}""")
    if name == "technical-director":
        put(project, "docs/architecture/architecture.md", """# Combat System
Input submits immutable commands to pure logic. Logic emits read-only hit events to presentation.
TR-core-001 → ADR-0001 Accepted, Foundation: Input passes only Command(action).
TR-core-002 → ADR-0002 Accepted, Foundation: Presentation consumes only Hit(amount).
Open question: HIGH rendering risk, can the target sustain 60fps? Benchmark before art lock.""")
    if name == "narrative-director":
        put(project, "design/narrative/archive.md", "The Sunken Archive flooded two centuries ago in the Great Collapse. Mira lifts the names from the silt.")
    return CONTEXT.get(name, "")
