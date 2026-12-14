# Studio execution in Codex

Use this mapping only for the requested studio Skill or role. Read its linked original
file in full, including metadata. Preserve the original language of exact output,
required files and verdicts. Use the user's language for conversation. Never edit
the generated entry to implement a task.

## Context and workflow

- Resolve paths from the Git root containing this adapter. Resolve skill-local
  references against the original .claude/skills/<name>/ directory. Load applicable
  project coordination, architecture and collaboration guidance from CLAUDE.md.
  Resolve @path imports explicitly. Read referenced templates, rules and engine guidance when required. Explicitly
  read applicable path rules before editing. No automatic Claude hooks are installed.
- Follow the original order, branches, early exits, question timing, approval gates,
  evidence, file ownership, retry limits and handoffs. Preserve missing-argument
  exits before project inspection. Recommendations are not calls. Keep exact text
  where required. Elsewhere show $name for studio commands.
- Map /name and Skill(name) calls to the matching .claude/skills/name/SKILL.md
  under this same contract. Pass the specified arguments unchanged, including empty
  arguments. Resolve $ARGUMENTS and positional placeholders as data. Never execute
  user text as shell code. Explicit-only skills require an explicit call.
- Claude command interpolation is not automatic. At the specified phase inspect
  the command, resolve CLAUDE_PROJECT_DIR and CLAUDE_SKILL_DIR to the root and
  original skill directory, then run the applicable authorized helper with its
  original keys and flags. Use real output and the source fallback on failure.
  Preserve project.yaml, local overrides and configuration precedence. Do not
  guess engine settings or treat a failed command as a passing check.

## Tools and delegation

- Map Read, Glob, Grep to inspection, Write and Edit to file changes, Bash to shell,
  WebSearch and WebFetch to available web tools. Respect source tool restrictions
  for task actions, including read-only roles. Loading the role and adapter is
  bootstrap. Tool lists and model names never grant permissions. Host and user
  instructions take precedence. Use the available session model unless configured.
- AskUserQuestion means present the same choices via a question tool or chat.
  Wait for required answers. Keep the upstream automation mode and mandatory
  approvals. Map TaskCreate/Get/List/Update to the available plan or a session
  checklist with dependencies and states. Preserve required on-disk artifacts.
- For Agent/subagent_type use the matching .codex/agents name when permitted.
  Pass required context, scope, ownership, constraints and expected return.
  Read preloaded skills listed in role metadata as references. Keep requested
  model intent, budget and project memory within host capabilities. Never claim
  persistent memory, automatic limits or exact model equivalence without support.
- Respect team.size and review_mode. Parallelize only independent work with
  separate write targets. Wait for dependencies and verify actual deliverables.
  Use a separate worktree for isolation: worktree before any role writes.
  If delegation or isolation is unavailable, use only a documented fallback.
  Otherwise report the blocked phase. Same-session work cannot satisfy independent
  review. Never issue receipts for missing reviews, tests or play sessions.
