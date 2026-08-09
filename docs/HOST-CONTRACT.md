# Supported host contract

The experiment supports one execution model: an Ubuntu 22.04 or 24.04 LTS
host on x86_64 with Docker Engine. Host validation runs before any AOSP
checkout or build and does not require an AOSP tree.

The validation truths live in [`src/hostcheck/host-contract.yaml`](../src/hostcheck/host-contract.yaml),
so the supported platform, resource floors, and required tools are easy to
review and update together.

## Minimum requirements

- 16 logical CPUs
- 32 GiB RAM
- 500 GiB free space at the configured storage root
- Docker with a reachable daemon
- `docker`, `git`, `curl`, `python3`, `make`, `tar`, and `gzip`
- Permission to create, write, and traverse the storage directory

These are lower bounds for the learning experiment, not performance targets.

## Running the diagnostic

Install the project environment with `uv`, optionally copy `.env.example` to
`.env` and edit the storage root, then run:

```sh
cp .env.example .env
uv run host-check
```

Without `.env`, the default storage root is `/tmp/github-ci-experiment`.
The diagnostic creates and tests that one directory; it does not require an
AOSP checkout, runner state, or separate source/cache/output/log directories.
The self-hosted runner runs in Docker, and this host path is the host-side
mount for the runner workspace. The runner can organize its workspaces inside
that mounted root.

The command prints one compact result per check and exits `0` when the host is
ready, `1` when host requirements fail, or `2` when its configuration is
invalid.
