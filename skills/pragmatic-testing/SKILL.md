---
name: pragmatic-testing
description: Write or improve focused unit and component tests for existing code, bug fixes, and changed behavior without unnecessary mocks, fixtures, abstractions, or dependencies. Use for requests to add tests, cover edge cases, improve meaningful coverage, or simplify brittle tests. Not a standalone end-to-end, load-testing, or test-infrastructure workflow.
---

# Pragmatic Testing

Use the simplest test design that can detect meaningful violations of the required behavior. Coverage is evidence of execution, not proof of correctness. Neither test count nor minimum code size is the objective.

## Establish the contract and scope

- Read applicable repository instructions, the target code, its callers, and nearby tests. Reuse the existing runner, assertions, file layout, fixtures, and test commands where suitable.
- Derive expected behavior from requirements, documented contracts, or independently reasoned examples. Do not treat the implementation as the sole oracle. Surface material ambiguity instead of inventing business rules.
- For a test-only request, keep production behavior unchanged. Report a discovered defect; fix it only when the task authorizes fixes. Do not add dependencies, configuration, or production refactors merely to make a test convenient when existing tools suffice.
- Run a relevant baseline when feasible. Record existing failures separately; if the environment prevents execution, preserve that limitation in the final report.

## Choose tests by failure risk

Make a short case list proportional to the task. For each case, identify the failure it would catch. Prioritize changed business logic, previous defects, boundaries, state transitions, and public contracts.

For a code change, focus on changed behavior and affected contracts; for a request to improve a module's tests, use the requested module scope. Do not expand into unrelated coverage work.

Before adding a case, check whether existing tests already protect it. Add or extend tests only for a meaningful gap or distinct failure mode; no new tests may be needed. Overlap between unit and integration tests is justified when they catch different failures. Resolve uncertainty by examining the contract and risk, not by automatically adding or skipping a test.

Consider ordinary input, empty or single-item input, limits on either side, invalid input, duplicates, ordering, and dependency failure only where they affect this behavior. Do not mechanically generate every category or a Cartesian product of inputs. Note consequential omissions, not every irrelevant case.

Skip tests that merely restate trivial implementation, generated code, or framework internals unless they protect a meaningful application contract. Respect explicit coverage requirements while explaining any remaining limits of that metric.

Test through the smallest stable interface exposing the behavior. Avoid private-function tests or deeply mocked call chains that freeze incidental structure. If a component or integration test is the practical seam, identify it honestly and use the project's existing setup; do not build new infrastructure by default.

## Keep test construction direct

- Name the observable behavior and use one scenario per test, or parameterize a small table of cases with identical setup and assertions. Multiple assertions are appropriate for one coherent outcome.
- Keep arrange, act, and assert easy to distinguish. Follow project formatting; clarity matters more than line count.
- Use independent expected values. Do not compute expected results with the same algorithm or helper being tested. For example, use a hand-checked boundary result rather than calling the production calculator again.
- Start with small local data. Reuse isolated fixtures where helpful. Extract a factory or helper only when real repetition or complex setup justifies it; do not build a generic test-data framework for a few examples.
- Keep mutable state isolated between tests. Restore patched environment, clocks, globals, and other shared state with the runner's cleanup mechanisms, including when assertions fail.
- Control time and randomness when behavior depends on them. Prefer deterministic inputs and existing fake-clock tools over sleeps or retries. Unit tests should not depend on live networks, production credentials, or an external service's availability.
- Prefer real objects when cheap, deterministic, and isolated. Mock at dependency boundaries when needed, not every internal function. Assert outcomes first. Interaction assertions are valid when the interaction is the contract, such as sending exactly one event or never placing an invalid order; incidental call sequences are not.
- Await asynchronous work and assert its actual success or failure. A test must not pass before the operation under test finishes.

Use built-ins and existing helpers when their semantics match the contract. Prefer a clear direct test over a generalized harness. A small helper used once can still be justified by readability or cleanup; repeated use is not a prerequisite for every function extraction.

## Handle bugs and legacy behavior deliberately

For an authorized bug fix, ensure a regression test protects the intended behavior; reuse or extend an existing test when sufficient. When feasible, run it against the unfixed code and confirm failure for the relevant reason, then verify it passes after the fix. Do not claim this evidence unless observed.

For a behavior-preserving refactor, rely on existing tests when sufficient. Moving or splitting code alone does not justify new tests. Add characterization tests when existing protection is insufficient for the refactor's risk. Label questionable behavior as observed rather than approved. Do not turn known defects into permanent requirements. If both structural and behavioral changes are authorized, keep them distinguishable in the change and review evidence.

Do not weaken assertions, silently skip tests, or add reruns to obtain a green suite. Investigate flakiness within scope. Quarantine only under the project's policy or explicit authorization, with a tracked reason and restoration condition.

## Verify and finish

Run the affected tests, then the relevant regression checks required by the change and repository. A request for the full suite requires the full relevant suite; focused tests alone do not satisfy it. Broaden testing for shared-state effects, interface changes, or unresolved failures, not through repeated runs without new evidence.

Stop adding cases once the requested behavior, motivating regression risks, and meaningful affected boundaries are adequately protected. Do not add cases just to increase test count or coverage. This stopping rule does not waive required checks: complete them, or report failures and execution blockers as unresolved rather than claiming verification passed.

Review the final tests:

- Would a plausible behavior defect fail an assertion?
- Would a behavior-preserving refactor leave the tests valid?
- Are setup, mocks, helpers, and dependencies justified by these actual cases?
- Do test isolation and cleanup hold independently of order?

For a simple test, direct inspection and execution may suffice. Use a deliberate mutation or other sensitivity check only when the risk or uncertainty justifies it, in an isolated copy or a safely reversible edit that preserves unrelated work. Do not introduce a mutation-testing framework by default.

Report the behaviors covered, files changed, exact commands run and results, and material omissions or blockers. Distinguish observed passes from unrun checks and pre-existing failures. Do not equate passing unit tests with runtime, integration, or release acceptance.
