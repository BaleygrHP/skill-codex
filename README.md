# Codex Skills

Personal skills for Codex.

## Claude Code: AI-Native SDLC

[ai-native-sdlc](skills/ai-native-sdlc/SKILL.md) sets up a repository in one call. It generates `CLAUDE.md`, `REVIEW.md`, document templates, reviewer and verifier agents, a guard hook, CI gates, an eval runner, and a `/sdlc-feature` skill for daily work. It is self-contained and needs Python 3.10+ and Git. Install it for Claude Code, then run `/ai-native-sdlc` inside the target project:

```powershell
New-Item -ItemType Directory -Path "$env:USERPROFILE/.claude/skills" -Force | Out-Null
Copy-Item -Path './skills/ai-native-sdlc' -Destination "$env:USERPROFILE/.claude/skills" -Recurse -Force
```

## Available skills

- [design-taste-frontend](skills/design-taste-frontend/SKILL.md): Anti-slop frontend direction for landing pages, portfolios, and redesigns.
- [dispatching-parallel-agents](skills/dispatching-parallel-agents/SKILL.md): Coordinate tasks, tickets, and Flows with independent scopes, explicit dependencies, and file ownership. The coordinator handles discovery, classification, dispatch, and aggregation; an executor implements and tests. Independent review uses a separate agent under the selected role mapping, following task risk and project requirements. Ordinary findings return to the executor; only difficult decisions or unresolved blockers go to the architect.

  The workflow defaults to Luna and offers an explicit user opt-in profile. Concrete models, efforts, and profile selection live in the user-editable [model-routing.md](skills/dispatching-parallel-agents/references/model-routing.md). Users can request a task/role override, change and apply that configuration, or explicitly save a new default. Apply reloads the requested configuration and validates the actual spawn runtime before subsequent dispatch; it does not switch a running main model. Execution, tests, review, runtime verification, and acceptance remain separate, and the workflow grants no additional commit, publish, deployment, or Flow-closure permission.
- [find-skills](skills/find-skills/SKILL.md): Discover and install skills from the agent skills ecosystem.
- [gpt-taste](skills/gpt-taste/SKILL.md): High-end UX/UI and GSAP motion engineering guidance.
- [huashu-design](skills/huashu-design/SKILL.md): HTML-based high-fidelity prototypes, slides, animations, visualizations, and design reviews.
- [minimalist-ui](skills/minimalist-ui/SKILL.md): Clean editorial-style interface direction with warm monochrome palettes and flat bento grids.
- [pragmatic-testing](skills/pragmatic-testing/SKILL.md): Write meaningful tests with stable assertions, proportionate coverage, and minimal test scaffolding.
- [redesign-existing-projects](skills/redesign-existing-projects/SKILL.md): Audit and upgrade existing websites and apps without breaking functionality.
- [skill-ticket-manage](skills/skill-ticket-manage/SKILL.md): Spec-first ticket, Flow, review, audit, and closeout workflows.

## Install

Copy the desired skill directory into your Codex skills directory (by default, `~/.codex/skills/`). From this repository on Windows PowerShell:

```powershell
$skillsDirectory = Join-Path $env:USERPROFILE '.codex/skills'
New-Item -ItemType Directory -Path $skillsDirectory -Force | Out-Null
Copy-Item -Path './skills/*' -Destination $skillsDirectory -Recurse -Force
```

If you use a custom `CODEX_HOME`, use its `skills` directory instead. Back up any local customization before replacing an existing skill.

## Origin

`dispatching-parallel-agents` identifies itself as a local customization of `obra/superpowers`. Its upstream attribution and local coordination policy are preserved in `SKILL.md`.
