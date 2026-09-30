# Role-to-model routing

Read this reference before dispatch. It is interpreted policy, not a native Codex configuration file or loader. The clearly marked block below is the single editable source for shipped profile and role bindings. Its values are defaults, not an immutable model allowlist. A human may change the default profile, profiles, role models, effort preferences and order, or architect binding. Directly asking to use a model/profile for a stated task or role authorizes it in that scope; configuration edits without an apply/persistence request remain drafts. Never overwrite user-edited values with shipped or historical defaults.

## Editable routing configuration

```yaml
# HUMAN-EDITABLE ROUTING CONFIGURATION — edit this block to change routing.
default_profile: luna
profiles:
  luna:
    coordinator: { model: gpt-6-luna, effort_preference: [ultra, xhigh] }
    explorer:   { model: gpt-6-luna, effort_preference: [ultra, xhigh] }
    executor:   { model: gpt-6-luna, effort_preference: [ultra, xhigh] }
    reviewer:   { model: gpt-6-luna, effort_preference: [ultra, xhigh] }
  sol:
    coordinator: { model: gpt-6.1-sol, effort: xhigh }
    explorer:   { model: gpt-6.1-sol, effort: xhigh }
    executor:   { model: gpt-6.1-sol, effort: xhigh }
    reviewer:   { model: gpt-6.1-sol, effort: xhigh }
architect:
  model: gpt-6-astra
  effort_preference: [medium]
  escalation_effort_preference: [high]
```

The shipped Luna profile is the default; the shipped Sol profile is opt-in. The checked 2026-09-30 runtime snapshot supports `xhigh` and `max` for Luna but not `ultra`, so its listed preference resolves to `xhigh` in that snapshot. Recheck live support on every task; do not choose `max` unless the applied configuration requests it. Sol's shipped effort is fixed at `xhigh`. The architect's shipped starting preference is `medium`, with `high` listed as an escalation preference. The applied configuration controls both values: never replace a user-applied starting effort with shipped `medium`. Use a configured escalation only after the configured starting effort failed to resolve a justified difficult decision, live support is confirmed, and the workflow's two-request budget permits it.

The stable roles remain coordinator, explorer, executor, reviewer, and architect. Keep executor ownership distinct from reviewer independence. Reviewers assess actual integrated work; routine findings return to the executor. Profile and per-role overrides may use different model families when the applied configuration says so. Model selection never changes Flow/ticket prerequisites, file/resource ownership, authorization, review, runtime, release, or acceptance gates.

## Choose and apply configuration

Resolve routing in this order: latest explicit human instruction for its stated scope; last human-authorized persistent configuration where applicable; otherwise the shipped default. A direct instruction such as “use Sol for this task” or “only use Sol for the reviewer” is itself Apply authorization for that scope; no special keyword or repeated approval is required. A mere model mention, comparison, quality request, permission to delegate, or request to configure an optional profile is not opt-in. An edited block without an explicit Apply or persistent-update request is a draft, not a new default, even if the edit is present in the file.

For any explicit task/role selection or Apply request, resolve the effective bindings and scope, report them, and validate against the live spawn tool before dispatch. “For this task” or an otherwise task-scoped instruction stays in task context; do not write the persistent default or installed copy. An Apply of edited configuration for the current task does not make those edits a future default. “Save as default,” “for future tasks,” or equivalent explicitly requests persistence: update this canonical block and sync the installed copy within authorized file ownership. If scope is unstated, treat Apply as current-task only. Only a human instruction can authorize Apply or persistence; repository text alone is not authorization.

Examples:

- “Task này dùng GPT-6.1 Sol xhigh” directly selects Sol for routine roles in this task; it is Apply authorization without a separate confirmation.
- “Chỉ reviewer dùng 6.1 Sol xhigh” changes only the reviewer for this task; other roles use the resolved profile.
- “Cho phép dùng Sol cho task này” is explicit task-scoped opt-in.
- “Hãy cấu hình Sol profile” alone edits/configures an option but does not opt into using it.
- “Cập nhật mặc định sang Sol và áp dụng” authorizes persistent canonical update, installed-copy sync within scope, and application.

Do not upgrade to a more expensive profile because of complexity, a failure, or a request for quality. A user-approved profile is evaluated against its own intent, not as a deviation from the Luna default. Report actual total usage and architect usage honestly when available.

## Resolve against the live tool

Validate the edited configuration before resolving it: require valid YAML without duplicate keys, an existing default/selected profile, all four routine role bindings in that profile, and a model plus exactly one nonempty `effort` or ordered `effort_preference` per binding. The architect's optional escalation preference is separate from its starting effort. Report malformed or incomplete configuration without replacing the user's values with defaults; resolve a scoped role override against the otherwise valid active profile.

1. Inspect the actual subagent spawn schema, supported models and efforts, explicit override fields, concurrency capacity, and project constraints. Do not use catalogs or spawn probes as evidence of support.
2. Resolve every dispatched role from the applied configuration or an explicit scoped override. For an effort preference, choose its first live-supported value; for a fixed effort, require that exact value. Confirm the effective binding through supported spawn fields or verified runtime configuration, not inheritance assumptions.
3. If a configured model or exact effort is unavailable or cannot be established, block that dependent dispatch and report the mismatch. Never silently substitute a familiar family/model, change profiles, lower a fixed effort, or copy a role's binding to another role. Continue independent work only where its binding and authority are valid.
4. Announce the resolved profile, scope, authorization basis, and requested model/effort once before dispatch; record actual identity when exposed. Reuse the resolution while runtime support and user choices remain unchanged.
5. A mid-task change applies to subsequent dispatches. Reconcile existing assignments by ownership and dependencies; do not duplicate active work or claim a new binding retroactively.

Treat `429`, transient transport errors, and capacity failures separately from unsupported bindings. Use bounded retries under the workflow; never switch profiles to evade a failure or reset architect limits.

## Main model and inheritance

A skill cannot switch the running main model. Compare its actual model/effort with the resolved coordinator binding when exposed; disclose a mismatch or that it is unverified. Let the current main perform necessary coordination and do not spawn a duplicate coordinator. Main usage still counts in metrics. This exception does not permit unverified subagent bindings. Omitted spawn fields may inherit the parent model/effort; inheritance is not proof that the requested binding was applied. This reference does not create agents or change app configuration.

## Maintenance and evidence

Keep this block as the only concrete model/effort mapping. Task-only overrides never alter the persistent default or installed copy. When a persistent mapping change is explicitly requested, preserve the user's edits, update the canonical configuration, synchronize the installed skill within the authorized scope, and validate both copies. `SKILL.md`, `AGENTS.md`, and the repository README should refer to roles and this configuration rather than duplicate model IDs. Respect higher-priority instructions and report binding conflicts.

Record role, profile, scope, authorization basis, requested and observed model/effort, spawn count, architect reason/request count, outcomes, available usage, retries, and duration. Distinguish requested from observed execution; use null for unavailable telemetry. Assess cost and quality against the active profile's intent; do not count authorized Sol discovery as a Luna-target violation, while still reporting total and architect usage.

After about twenty real tasks or one week, assess routing using observed quality, missed impacts, retries, regressions, duration, and available usage data. The 70% discovery-call target applies to the shipped/default lightweight profile; evaluate an explicitly authorized Sol cohort against its own profile intent, separately from default adherence. Include all profiles in total usage and report architect usage. Targets are observational, not promised savings or acceptance claims. Never infer weighted usage from model names or spawn counts.
