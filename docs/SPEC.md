# GitHub CI Experiment Specification

## Problem Statement

This personal project needs a practical, observable way to learn how GitHub Actions, Docker-based self-hosted runners, and resource-intensive Android Open Source Project (AOSP) builds work together.

The desired experiment is not merely a successful workflow. It must make the boundaries between GitHub, the runner, host resources, source synchronization, device-target configuration, and compilation understandable and repeatable. It must also fail early and explainably when the host or requested configuration cannot support the work.

## Solution

Build a manually dispatched GitHub Actions workflow that runs on a persistent Docker-hosted self-hosted runner. The workflow accepts a small, validated set of Android version/branch and device-target inputs, then delegates operational work to independently testable repository scripts.

The project will be developed incrementally. It will first prove the GitHub-to-runner-to-script-to-logs control path with a lightweight validation job. It will then add host validation, runner lifecycle support, branch-aware AOSP synchronization, target configuration, and a pinned AOSP `userdebug` build for one supported baseline.

The experiment will use explicit host-mounted storage for runner state, AOSP source, download caches, build output, and logs. It will serialize AOSP builds, preserve useful failure state for explicit retries, and keep large build outputs on the host unless artifact upload is deliberately enabled.

## User Stories

1. As the project owner, I want to understand how a manually dispatched GitHub Actions workflow reaches my self-hosted runner, so that I can reason about the complete CI control path.
2. As the project owner, I want the first workflow to be lightweight and deterministic, so that I can validate the CI foundation without waiting for an AOSP build.
3. As the project owner, I want to start a workflow manually, so that expensive host resources are not consumed by accidental pushes or untrusted pull requests.
4. As the project owner, I want to provide an Android branch or version as an input, so that I can select the source baseline for an experiment.
5. As the project owner, I want to provide a device/build target as an input, so that the workflow expresses the intended AOSP configuration.
6. As the project owner, I want workflow inputs to have safe defaults, so that the known baseline is easy to run.
7. As the project owner, I want unsupported branches and targets rejected before expensive work begins, so that invalid requests do not reach shell commands or consume host resources.
8. As the project owner, I want validation errors to list supported values and corrective actions, so that failures are actionable.
9. As the project owner, I want the workflow to run only on the intended self-hosted runner, so that the experiment uses the configured Docker environment.
10. As the project owner, I want the runner to be persistent, so that AOSP source and download caches can survive between runs.
11. As the project owner, I want runner lifecycle operations to be reproducible, so that I can start, stop, inspect, and recover the runner without undocumented manual steps.
12. As the project owner, I want runner registration credentials kept outside source control, workflow inputs, images, logs, and command arguments, so that repository code cannot expose them.
13. As the project owner, I want the runner container to mount only explicitly approved host directories, so that workflow code has limited access to the host.
14. As the project owner, I want the runner to avoid privileged access unless a specific build requirement proves it necessary, so that the host’s exposure remains limited.
15. As the project owner, I want the supported host environment documented, so that I know which operating system and prerequisites the experiment assumes.
16. As the project owner, I want the host validated before a build, so that disk, memory, CPU, Docker, and required-tool problems are reported before AOSP work starts.
17. As the project owner, I want minimum resource requirements declared, so that the build’s operational expectations are explicit.
18. As the project owner, I want the workflow to fail early when minimum resources are unavailable, so that it does not overload the host predictably.
19. As the project owner, I want source, downloads, output, logs, and runner state stored in intentional locations, so that storage use is understandable and manageable.
20. As the project owner, I want AOSP source state associated with its branch or manifest revision, so that different experiments do not silently contaminate one another.
21. As the project owner, I want the exact AOSP revision recorded for each run, so that successful and failed builds can be reproduced.
22. As the project owner, I want download caches reused between compatible runs, so that repeated experiments do not unnecessarily consume bandwidth and time.
23. As the project owner, I want workspace state validated before reuse, so that cached state does not conceal an invalid or inconsistent checkout.
24. As the project owner, I want a single supported AOSP baseline selected after host validation, so that the first real build has a known feasibility envelope.
25. As the project owner, I want the first baseline to use an officially supported AOSP release and lunch target, so that upstream support and reproducibility are clear.
26. As the project owner, I want the first build to produce a successful `userdebug` output, so that the experiment proves compilation rather than only source synchronization.
27. As the project owner, I want the selected baseline and target documented, so that future target additions are deliberate rather than arbitrary.
28. As the project owner, I want scripts to separate environment validation, source synchronization, target configuration, and building, so that each operational concern can evolve independently.
29. As the project owner, I want the workflow definition to remain small and readable, so that GitHub Actions expresses orchestration rather than embedding complex shell logic.
30. As the project owner, I want scripts to return meaningful exit statuses, so that workflow failures identify the failed operational boundary.
31. As the project owner, I want logs grouped around meaningful phases, so that I can follow a run in the GitHub Actions interface.
32. As the project owner, I want version and resource diagnostics recorded for every run, so that environment-dependent failures can be investigated.
33. As the project owner, I want a failed run to preserve diagnostics and workspace state, so that I can investigate or retry without losing evidence.
34. As the project owner, I want retries to be explicit, so that the system does not hide failures through silent automatic retries.
35. As the project owner, I want concurrent AOSP dispatches prevented, so that shared source, caches, and host resources remain predictable.
36. As the project owner, I want compact summaries and failure diagnostics retained in GitHub, so that the result is visible without copying the entire build environment.
37. As the project owner, I want large build artifacts retained on the host by default, so that repeated runs do not exhaust GitHub artifact storage.
38. As the project owner, I want artifact upload to be an explicit capability, so that storage cost and retention are intentional.
39. As the project owner, I want setup instructions to distinguish repository automation from human-only host and credential steps, so that responsibilities are clear.
40. As the project owner, I want the project vocabulary recorded, so that terms such as runner, workspace, cache, target, baseline, and build output have stable meanings.
41. As the project owner, I want consequential trade-offs recorded as architectural decisions, so that future changes preserve the reasons behind the design.
42. As the project owner, I want dated notes for observations and troubleshooting, so that the learning gained from failures is not lost.
43. As the project owner, I want the work divided into dependency-aware GitHub issues, so that the project can progress in a safe order.
44. As the project owner, I want each issue to have explicit acceptance criteria and validation evidence, so that completion is objective.
45. As the project owner, I want milestone changes implemented in branches and reviewed through pull requests, so that the learning trail remains inspectable.
46. As the project owner, I want commits and pull requests authored as Lakindu Boteju using `lakinduboteju@gmail.com`, so that repository history reflects the project owner consistently.
47. As the project owner, I want the final experiment to be documented as educational rather than production service infrastructure, so that its reliability and security expectations are not misunderstood.

## Implementation Decisions

- The system is an educational experiment, not a production Android build service.
- The supported execution model is one documented Linux host running Docker.
- The first trigger is manual workflow dispatch. Push and pull-request execution on the self-hosted runner are outside the initial trust boundary.
- Workflow inputs represent the AOSP branch/version and device/build target. They are validated against supported values before being used.
- The first implementation uses safe defaults for one known baseline and one known target.
- The AOSP baseline is selected only after host validation and is pinned to an exact manifest or revision for each run.
- The first successful compilation target is an officially supported `userdebug` lunch target compatible with the validated host.
- A persistent Docker container hosts the self-hosted runner. Runner state is replaceable and its lifecycle is explicitly operable.
- The runner uses explicit host mounts, a non-root execution model where practical, limited concurrency, and no privileged access unless a proven build prerequisite requires it.
- Registration and authentication secrets are supplied at setup/runtime and are never committed or exposed through workflow inputs, images, logs, or command arguments.
- Host paths for runner state, AOSP source, downloads, output, and logs are configured explicitly and validated for capacity and permissions.
- AOSP source workspaces are branch/manifest-aware. Download caches may be shared between compatible runs, but workspace reuse is validated before execution.
- Only one AOSP build may run for the repository/runner at a time.
- A failed run preserves diagnostics and workspace state. Recovery is explicit; silent automatic retries and unconditional cleanup are not used.
- The workflow is an orchestration layer. Environment validation, runner support, synchronization, target configuration, building, and diagnostics are separate operational concerns.
- The workflow emits readable phase-oriented logs, resource/tool diagnostics, source revision metadata, and a compact result summary.
- Large build outputs remain on the host by default. GitHub artifact upload is optional and explicit.
- Repository orientation, domain vocabulary, architectural decisions, and dated learning notes are maintained separately according to their purpose.
- Work is delivered through small cohesive commits and milestone pull requests. The commit author is Lakindu Boteju with `lakinduboteju@gmail.com`.

## Testing Decisions

- Tests verify externally observable behavior at the highest practical seam: workflow input validation, dispatch orchestration, script exit behavior, diagnostics, storage/workspace handling, and build-result reporting.
- Tests should not assert incidental shell implementation details when the same behavior can be verified through command outcomes, produced metadata, filesystem effects, or workflow-visible logs.
- Pure validation and path/manifest-selection logic should have fast local tests with valid, invalid, missing, and malicious-looking inputs.
- Runner lifecycle behavior should be tested with a disposable local Docker setup or a controlled integration environment where available.
- Workflow syntax, action configuration, permissions, concurrency behavior, and input contracts should be checked before merging workflow changes.
- Host validation should be tested against representative sufficient and insufficient resource/tool scenarios without requiring a real AOSP build.
- Synchronization and workspace handling should be tested with controlled fixtures or lightweight repository doubles before using the full AOSP source tree.
- The first end-to-end acceptance test is a manually dispatched lightweight workflow on the self-hosted runner that validates inputs, executes repository scripts, emits diagnostics, and succeeds.
- The first AOSP acceptance test uses the selected pinned baseline and target and verifies synchronization, configuration, successful `userdebug` compilation, result metadata, and useful failure diagnostics.
- There is no existing test prior art in the repository; the initial test conventions will be established with the first implementation issues.

## Out of Scope

- Production-grade Android build service guarantees, multi-tenant isolation, or high availability.
- Support for multiple host operating systems in the initial implementation.
- Pull-request or untrusted fork execution on the self-hosted runner.
- Arbitrary user-provided shell commands, paths, branches, lunch targets, or operational configuration.
- Multiple simultaneous AOSP builds on one runner.
- Automatic host provisioning, Docker installation, or fully automated GitHub credential registration.
- A generalized matrix of Android releases and device targets before the first baseline is stable.
- Automatic retries that obscure the original failure.
- Mandatory upload of complete AOSP build artifacts to GitHub.
- Flashing a physical device, emulator deployment, release signing, OTA generation, or publishing a production image.
- Turning the repository into a reusable public CI product.

## Further Notes

- The first implementation issues should proceed in dependency order: host contract and validation, runner lifecycle, minimal dispatch workflow, script boundaries, source synchronization, target configuration, build execution, and observability/recovery improvements.
- Host-dependent facts—available resources, Docker readiness, storage paths, and the compatible AOSP baseline—must be discovered and recorded before the AOSP target is finalized.
- The project should create an ADR only when a decision is difficult to reverse, surprising without context, and the result of a meaningful trade-off.
- The GitHub issue tracker should use milestone-oriented issues with explicit dependencies, acceptance criteria, validation evidence, and the `ready-for-agent` label.
