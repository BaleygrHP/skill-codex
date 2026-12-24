# Agent evals

Regression tests for `CLAUDE.md`, skills, agents, and hooks. Start from real, finished tasks; 20 to 50 is a useful set. Add one for each incident that better instructions could have prevented.

Each case is `cases/<name>.json`:

```json
{
  "prompt": "Add input validation to the signup form as described in ...",
  "allowed_tools": ["Read", "Edit", "Bash(npm test)"],
  "check": "npm test",
  "timeout_seconds": 900
}
```

`python .claude/sdlc/sdlc.py eval` runs each prompt in a disposable worktree of `HEAD`, then runs `check` there; exit code 0 passes. The worktree has no installed dependencies, so include setup in `check` if needed. Every run makes paid model calls.
