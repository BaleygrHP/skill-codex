# Review instructions

## Passes

Tag each finding with its pass.

- **Bugs**: logic errors, broken edge cases, regressions
- **Security**: injection, missing authorization, secrets or personal data in logs
- **Compliance**: the change matches `spec.md` and `plan.md`, every acceptance criterion has evidence, and no test was weakened

## Severity

- **Important**: breaks behavior, leaks data, violates the spec, or leaves a criterion unproven
- **Nit**: everything else; at most five, then a count

Give a concrete input or state that fails. If you cannot, say the finding is unconfirmed.

## Project-specific risks

- TODO(sdlc): areas that need extra care here

## Do not report

- Anything the linter or CI already enforces
- TODO(sdlc): generated or vendored paths
