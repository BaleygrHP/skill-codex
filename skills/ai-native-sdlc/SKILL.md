---
name: ai-native-sdlc
description: Set up the AI-Native SDLC in a repository - generates CLAUDE.md, REVIEW.md, intent/spec/plan templates, reviewer and verifier agents, guard hooks, permissions, CI gates, evals, and a per-feature workflow skill.
argument-hint: "[project path, default: current repository]"
disable-model-invocation: true
---

# AI-Native SDLC setup

Create every file a repository needs to run `intent -> spec -> plan -> code -> review -> PR`, then fill them with facts from this repository. Target: `$ARGUMENTS`, or the current repository when empty.

Run this once per repository. Features are then built with the generated `/sdlc-feature` skill, which is committed with the project so the whole team has it.

## 1. Inspect

Before writing anything, read the README, manifests, existing CI, `CLAUDE.md`, `.claude/`, and the main source and test folders. Establish:

- the real build, test, and lint commands
- the default branch and where the remote is hosted
- how production is deployed, if it is
- conventions visible in the code, and generated or frozen paths

Run the build, test, and lint commands to confirm them. If a command does not exist, use `none`; do not invent one. If the folder is not a Git repository, ask before running `git init`. If the project has no code yet, ask for the intended stack.

Ask the user only what the repository cannot answer. If the worktree has uncommitted changes, leave them alone and mention them.

## 2. Generate

Preview, then run without `--dry-run`:

```
python "${CLAUDE_SKILL_DIR}/scripts/scaffold.py" --project "<path>" --build "<cmd>" --test "<cmd>" --lint "<cmd>" --dry-run
```

Use `python3` where `python` is unavailable. Add `--default-branch <name>` if detection is wrong. The script never overwrites a file; it lists existing ones as `KEEP`.

For each `KEEP`, compare the project's file with the template path shown and merge in only what is missing:

- `CLAUDE.md`: keep the project's text; add the workflow and verification sections.
- `.claude/settings.json`: append to the existing `permissions` and `hooks` arrays; never drop an entry.
- CI: if the project already runs its tests, keep only the `gate` job from the template.

## 3. Fill in

Replace every `TODO(sdlc)` in `CLAUDE.md`, `REVIEW.md`, and `.github/workflows/sdlc.yml` with facts found in step 1. Delete a line that does not apply. Keep `CLAUDE.md` under a page.

- Leave `TODO(sdlc)` in `docs/templates/`; each feature fills its own copy.
- Set `production_patterns` in `.claude/sdlc/config.json` to match the project's real deploy commands.
- `docs/SDLC.md` is in Vietnamese. Translate it if the user works in another language.
- If the remote is not GitHub, replace `.github/` with the equivalent for that host, running the same `check` and `verify` commands.

## 4. Prove it works

```
python .claude/sdlc/sdlc.py doctor
python .claude/sdlc/sdlc.py verify
```

Fix what `doctor` reports. If `verify` fails because the project was already broken, report that rather than hiding it.

## 5. Hand over

Do not commit, push, or change remote settings unless asked. Tell the user:

- files created, files merged, and the results of `doctor` and `verify`
- to restart the session if `/sdlc-feature` or the hooks are not active yet
- what only they can do: protect the default branch and require the `gate` and `verify` checks. Without this, the local hooks are guard rails, not enforcement
- that GitHub does not let authors approve their own PRs, so a solo developer should require checks but zero approvals; their merge is the approval
- that evals start empty and Maintain needs a running service with metrics; neither is active yet
- the next step: `/sdlc-feature "<a small first feature>"`
