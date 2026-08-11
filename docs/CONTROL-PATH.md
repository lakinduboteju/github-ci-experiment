# Manual control path

The **AOSP control path** workflow is the first lightweight proof that a
manual GitHub dispatch reaches the persistent Docker runner and executes
repository-owned operational logic. It deliberately does not synchronize or
build AOSP.

Dispatch it from the repository's Actions tab. The workflow accepts two
inputs, each with one supported value for now:

| Input | Default | Purpose |
| --- | --- | --- |
| `android_version` | `android-14.0.0_r1` | Android branch or release tag contract |
| `build_target` | `aosp_cf_x86_64_phone-userdebug` | Device/build target contract |

The input choices are declared in the workflow and checked again by
`scripts/control-path.sh`. The validation job runs on GitHub-hosted
infrastructure, so an unsupported value fails with the supported values and a
retry instruction before GitHub schedules work on the self-hosted runner.

The self-hosted job uses the labels `self-hosted`, `linux`, `x64`, and `docker`.
It checks out the repository and invokes the script boundary, which emits
phase-oriented logs, host/tool/version diagnostics, mount visibility, and a
success summary. The workflow uses one concurrency group with cancellation
disabled, so a second dispatch waits instead of running concurrently on the
shared runner.

This workflow is manual-dispatch only. It has no push or pull-request trigger,
and it grants only read access to repository contents.
