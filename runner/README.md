# Persistent Docker runner

This runner is a persistent, single-repository GitHub Actions runner. The
image is based on Ubuntu 24.04 and contains the official x86_64 Actions runner
2.328.0, verified by SHA-256 during the image build. The host contract in
[`docs/HOST-CONTRACT.md`](../docs/HOST-CONTRACT.md) remains the prerequisite.

## Human-only preparation

These steps are intentionally not repository automation. Perform them on the
approved host and keep the registration credential outside the checkout.

1. Install Docker Engine and run `uv run host-check` from the checkout.
2. In the repository's GitHub settings, create a temporary self-hosted runner
   registration token. Tokens expire; do not paste one into a shell command,
   workflow input, issue, log, or committed file.
3. Copy the example credential file to `runner/.env`, set mode `600`, and fill
   it with a newly issued token:

   ```sh
   install -m 600 runner/.env.example runner/.env
   ```

   Set `RUNNER_URL=https://github.com/OWNER/REPOSITORY` and
   `RUNNER_TOKEN=...` in that file. Optional `RUNNER_NAME` and `RUNNER_LABELS`
   values may be added. `runner/.env` is ignored by Git; `runnerctl` checks
   only its mode and existence, while the container validates the required
   names without printing their contents. Use
   `--env-file` or `RUNNER_ENV_FILE` only when intentionally storing the file
   elsewhere.

4. After `setup` creates the approved directories, grant the image's
   non-root UID access to them. This is the only host-side ownership change:

   ```sh
   sudo chown -R 1001:1001 /tmp/github-ci-experiment/runner
   ```

   Use the same explicit path passed with `--root` if a different approved
   storage root is selected. Do not grant the runner ownership of a broader
   home directory or the Docker socket.

## Build and lifecycle

Run these commands from the repository checkout. `runnerctl` can be invoked as
`uv run runnerctl` after the package entry point is installed, or directly as
`PYTHONPATH=. python3 runner/runnerctl.py` in a checkout-only environment.

```sh
docker build --tag github-ci-experiment/runner:2.328.0 runner
PYTHONPATH=. python3 runner/runnerctl.py setup
PYTHONPATH=. python3 runner/runnerctl.py start
PYTHONPATH=. python3 runner/runnerctl.py status
PYTHONPATH=. python3 runner/runnerctl.py diagnose
PYTHONPATH=. python3 runner/runnerctl.py stop
```

After the container reports `running`, manually dispatch **Runner smoke test**
from the repository's Actions tab. It targets the default
`self-hosted,linux,x64,docker` labels, checks that the job is non-root, and
verifies the five approved mount destinations. This is the controlled proof
that GitHub can enqueue and execute a repository workflow job on this runner.

On the first `start`, the credential file is mounted read-only at
`/run/secrets/runner.env`; its contents are not put in Docker environment
metadata or the host command's argument list. The container performs
one-time registration into the persistent `state` directory, clears the
registration variables, and starts the runner. On later starts, the state
directory is detected as already registered and no credential file is mounted
or required. If the state directory is deliberately removed, a newly issued
token is required for the next first start.

The default root is `/tmp/github-ci-experiment/runner`; set `RUNNER_ROOT` or
pass `--root` to choose an explicitly approved host directory. Only these five
directories are mounted:

| Host directory | Container path | Purpose |
| --- | --- | --- |
| `state` | `/runner-state` | runner registration and work directory |
| `source` | `/workspace/source` | checked-out source |
| `cache` | `/workspace/cache` | reusable downloads/caches |
| `output` | `/workspace/output` | build output |
| `logs` | `/workspace/logs` | retained diagnostics |

The container runs as UID 1001 (`runner`), has no privileged mode, drops all
Linux capabilities, enables `no-new-privileges`, and has an automatic restart
policy. The runner does not mount the Docker socket.

## Diagnostics and recovery

`status` reports Docker's state for the named container. `diagnose` prints the
container identity/status and the last 100 container log lines; it does not
print the credential file or inspect environment variables. Registration
failures are therefore investigated with `docker logs
github-ci-experiment-runner` and corrected by the human operator. Stop is
explicit; there is no automatic cleanup of state, source, caches, output, or
logs.

After a registration token expires before first start, replace only the
credential file and run `start` again. To intentionally register a new GitHub
runner, stop the container, remove the approved `state` directory, and repeat
setup with a newly issued token. Do not remove unrelated host directories.
