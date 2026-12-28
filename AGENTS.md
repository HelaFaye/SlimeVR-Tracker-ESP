# AGENTS.md

These shared rules apply throughout this repository. More-specific nested AGENTS.md files add or specialize rules for their subtree. Follow the repository's CONTRIBUTING, security, build, and test documentation too.

## 1. Understand the actual repository state
- Read this file, README, relevant architecture/design docs, contribution/build/test instructions, and the source involved. Trace call paths, data flow, ownership, and external contracts before editing.
- Inspect active branch, tracking/upstream refs, recent commits, status, staged/unstaged diffs, untracked/generated files, remotes, and submodules. Do not assume the default branch is active.
- Preserve user/other contributors' work. Never reset, clean, force-checkout, force-push, or overwrite changes for convenience. Fetching is not permission to merge or rebase.
- Verify actual source revisions, dependency pins, target architecture, board/device/game revision, and runtime configuration. Treat old notes, names, summaries, and third-party claims as leads, not proof.

## 2. Make small, evidence-led changes
- Prefer the smallest fix for a demonstrated problem. Follow existing architecture, APIs, naming, formatting, resource, timing, and compatibility constraints; avoid speculative abstractions and unrelated cleanup.
- Do not invent measurements, pinouts, register meanings, protocol behavior, supported versions, or performance results. Label facts, measurements, derived values, estimates, hypotheses, and plans distinctly.
- Before changing APIs, wire/file formats, binary layouts, persistent data, or cross-repository contracts, identify consumers and compatibility/migration consequences.
- Add focused regression coverage for confirmed bugs. Keep unrelated refactors separate.

## 3. Plans, progress, and handoffs
- For substantial work, read the existing plan, progress/status log, decisions, and handoff first. Continue the existing record; do not create competing documents.
- Update plans when scope, priority, dependencies, or sequence change. Update progress as evidence arrives. At the end of each work session/turn that advances the project, update the relevant progress and handoff.
- Record date, changes/rationale, exact files/commits, commands and CI run links, observed results, unresolved questions, and what remains unverified.
- A handoff must work without chat history: branch/ref and commit, worktree caveats, authoritative docs, verified facts, failed/blocked checks, artifacts/logs, risks, and ordered next steps.
- Do not create tracking docs for trivial edits. Keep README, roadmap, issues, plan, progress, and handoff status consistent.

## 4. Verify the actual target
- Identify target architecture, OS, toolchain, SDK/framework, board/device revision, runtime, and configuration. Run narrow tests first, then broader affected build/integration checks.
- Inspect output and exit status. Run applicable format, lint, static analysis, sanitizer, unit/integration, packaging, generated-file, and diff/whitespace checks.
- Use the most accurate emulator for the actual target/peripherals; prioritize fidelity over raw speed, then optimize runtime. Prefer running the real target firmware/software image over host-only approximations when supported.
- For ESP32 firmware, use qemu_esp32 for ESP32-S3/C5 checks when its SoC/board/peripheral models cover the path. Preserve chip differences; one variant's model does not prove another.
- For GBA behavior, use mGBA or another validated GBA emulator. For other non-x86 targets, select an emulator that models that actual architecture/peripherals.
- A host build, x86 CI, mock, simulator, emulator, static analysis, or ERC/DRC pass proves only what that method covers. Use physical hardware for electrical, analog, RF, thermal, acoustic, mechanical, sensor, or timing claims not faithfully modeled.
- Report exactly what passed, failed, was skipped, and remains unverified. Compilation alone does not prove runtime, compatibility, safety, or performance.

## 5. Integrate CI into existing workflows
- Before adding a workflow, inspect .github/workflows, triggers, jobs, matrices, permissions, and reusable workflows.
- When an existing workflow has the right trigger and purpose, add the check as a step, job, matrix entry, or reusable-workflow call. Do not duplicate triggers or repeat setup/build/test work in a separate workflow.
- Add a separate workflow only for a genuinely distinct trigger, permission boundary, schedule, runtime/isolation need, or lifecycle that materially benefits from separation; document why.
- Add deterministic regression tests and CI for reproducible defects. Use fixtures/mocks for external services/hardware; routine CI must not depend on live endpoints or destructive device operations.
- For non-x86 targets, use an appropriate emulator, cross-toolchain, container, or correctly configured self-hosted runner. Keep hardware and long performance runs separate from fast regression gates.
- Verify the workflow on the actual PR/branch head and inspect logs/artifacts. A workflow file or queued job is not a passing test.

## 6. Review upstream and dependencies regularly
Applies to forks and to copied/vendored code, submodules, patches, generated code, and material dependencies.
- At least monthly while an integration is active, and before releases/major integration work, check authoritative upstream commits, supported branches, tags/releases, changelogs, compatibility notes, security advisories, and fixes for known local issues.
- When touching an upstream-derived component, check again; compare the exact local pin/vendor/submodule revision with the relevant upstream revision. Verify the real source repository and fork parent.
- Record date, upstream repository and exact refs/versions inspected, relevant changes, and whether adopted/deferred/rejected with reason. Use existing dependency/plan/progress/handoff docs; add a tracker only when useful.
- Do not blindly merge or update to latest. Preserve local adaptations and patch provenance; review diffs and API/ABI changes; adopt focused, reversible updates. Explain intentional pins and unvalidated newer versions.
- After updates, run relevant upstream tests and this repository's integration/regression checks. Recheck licensing, attribution, and security.
- Contribute generally useful fixes to the owning upstream project when appropriate. Record issues/PRs/commits and local backports; avoid unexplained private divergence.

## 7. Provenance, safety, terminal and Git discipline
- Retain provenance for technical claims: source/path/commit, datasheet revision/page, firmware/model hash, tool version, setup, reproducible command, units, and uncertainty.
- Separate raw observations from interpretation. Preserve negative results and contradictions; resolve or label them unresolved.
- Do not commit credentials, private keys, proprietary firmware/BIOS, copyrighted ROMs/assets, private device data, or excluded generated files. Prefer synthetic fixtures and documented local inputs.
- Default physical/destructive operations to read-only/simulation. Require explicit authorization for flashing, writes, calibration, high-current or irreversible actions; record target, operation, safe state, and recovery path.
- Prefer short sequential terminal commands with visible output. Avoid opaque multi-step shell chains; do not use `set -e`, `exec`, or `exit` to conceal/bundle failures. Verify command paths, capitalization, options, branch names, and tool versions. Never force-push shared history.
- Review the final diff, status, generated files, and test results before reporting.

## 8. Keep AGENTS.md current as the project evolves
- Treat this file as a living set of operational instructions, not a one-time policy snapshot. When work reveals a durable project-specific rule, corrected path or command, new build/test entry point, changed dependency/upstream relationship, emulator limitation, hardware constraint, recurring failure, security boundary, or useful workflow preference, assess whether AGENTS.md should be updated.
- Update the narrowest applicable AGENTS.md in the same workstream/session once the change is verified. Put subtree-specific rules in the relevant nested file; put repository-wide rules at the root. Do not duplicate a rule across files when inheritance already covers it.
- Keep instructions evidence-based and actionable. Prefer a concise rule and a pointer to the authoritative design/procedure document over copying large explanations or volatile status into AGENTS.md.
- Remove or revise obsolete, contradicted, overly broad, or disproven instructions when new evidence supersedes them. Check the rest of the file and relevant nested guidance for conflicts before editing.
- Do not add one-off task notes, guesses, personal commentary, or temporary debugging steps. Record transient findings in progress/handoff docs instead.
- Verify referenced files, commands, workflow names, branch names, and dependency versions against the current tree before recording them. At the end of substantial work, include any AGENTS.md maintenance in the diff review and handoff/progress note.

## Project-specific rules

This fork adds ESP32-C5 support and I2SPI remote sensor chaining to SlimeVR tracker firmware. Its protocol and hardware dependencies span `SlimeVR-Tracker-ESP-Hardware` and `SlimeVR-Server`.

- Start with `docs/dev/PLAN.md`, `docs/dev/PROGRESS.md`, `docs/dev/DECISIONS.md`, the I2SPI specification, and root `VERIFY.sh`. These documents are the engineering record; update plan/progress/handoff notes as work lands and at the end of each session.
- Keep board defaults, JSON schema, PlatformIO environments, generated configuration, firmware, ATtiny node firmware, and `sim/` behavior consistent. Add a regression check when a new board, pin, sensor, or configuration form is introduced.
- Use `qemu_esp32` for ESP32-S3/C5 firmware boot, peripheral, and integration checks when the target/peripherals are modeled. Prefer its real-firmware CI path over a host-only approximation for firmware behavior. Use actual boards for sensor accuracy, radio performance, cable integrity, voltage, power, and timing that QEMU does not model.
- Keep I2SPI electrical limits, cable assumptions, bus rates, and sensor throughput traceable to datasheets or measurements. Do not promote estimates or simulation output into hardware facts.
- Coordinate cross-repository protocol or board changes with the paired hardware and server repositories; update all affected specifications and verification matrices in the same workstream.

## Upstream/dependency scope
Verified GitHub fork metadata: parent/source repository is `SlimeVR/SlimeVR-Tracker-ESP`.

This firmware fork shares board/protocol contracts with HelaFaye/SlimeVR-Tracker-ESP-Hardware and HelaFaye/SlimeVR-Server, and depends on ESP-IDF/PlatformIO. Review SlimeVR upstream and SDK/dependency changes separately.


## I2SPI v3 / ATtiny sensor nodes

This repository carries the I2SPI v3 host/node implementation and the ATtiny CS node firmware. The normative contract is `docs/I2SPI.md`; shared constants are in `src/sensorinterface/ATTinyCSProtocol.h`; the node implementation and its tests are under `extras/attiny-cs-node/`.

- Treat I2SPI v3 as a control-plane selector for SPI chip-select or gated I2C SCL, not as a replacement SPI data protocol. Preserve the one-hot armed-channel invariant, address/channel encoding, the three-byte frame and four-byte identity block, state transitions, and multi-chain semantics exactly as specified (the protocol has no CRC or timeouts; do not assume them).
- Before changing node firmware, read the ATtiny node README, PlatformIO configuration, compile-check script/stubs, and relevant sections of the normative spec. Distinguish a host compile check from AVR-target compilation and from an actual node/chain test.
- A simulation pass does not prove electrical timing, pull-up sizing, bus loading, cable integrity, or real multi-node arbitration. Preserve hardware validation gaps explicitly.
- Update the protocol spec, shared constants, host implementation, ATtiny node implementation, and hardware/firmware verification matrix together whenever an on-wire or electrical contract changes. Never silently create a branch-only protocol variant.
- Keep CI checks in the existing workflow; do not create a duplicate I2SPI workflow if the current build/test workflow can be extended.
