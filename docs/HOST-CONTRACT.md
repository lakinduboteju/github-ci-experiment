# Supported host contract

The experiment supports one execution model: an Ubuntu 22.04 or 24.04 LTS
host on x86_64 with Docker Engine. Host validation runs before any AOSP
checkout or build and does not require an AOSP tree.

## Minimum requirements

- 16 logical CPUs
- 32 GiB RAM
- 500 GiB free space at every configured storage location
- Docker with a reachable daemon
- `docker`, `git`, `curl`, `python3`, `make`, `tar`, and `gzip`
- Permission to create, write, and traverse the configured directories

These are lower bounds for the learning experiment, not performance targets.

## Running the diagnostic

Install the project environment with `uv`, then run:

```sh
uv run host-check
```

The command prints one compact result per check and exits `0` when the host is
ready, `1` when host requirements fail, or `2` when its configuration is
invalid.

Storage defaults to `~/.github-ci-experiment/{runner-state,aosp-source,downloads,output,logs}`.
Override the root or individual locations with these variables:

```sh
HOSTCHECK_DATA_DIR=/srv/aosp-ci uv run host-check
HOSTCHECK_AOSP_SOURCE=/mnt/aosp/source uv run host-check
```

Thresholds can be raised explicitly for a future baseline; they cannot be lowered below the supported minimum:

```sh
HOSTCHECK_MIN_CPUS=24 \
HOSTCHECK_MIN_MEMORY_GIB=64 \
HOSTCHECK_MIN_DISK_GIB=750 \
uv run host-check
```

The validator reports all failing categories together and includes a corrective
action for missing tools, Docker access, insufficient resources, and storage
permission/capacity failures.
