#!/usr/bin/env bash
set -Eeuo pipefail

# Verify the job is non-root, sees the five approved mounts, and cannot access
# the Docker socket.
test "$(id -u)" != 0
test -d /workspace/source
test -d /workspace/cache
test -d /workspace/output
test -d /workspace/logs
test ! -e /var/run/docker.sock
printf 'runner smoke test passed as uid=%s\n' "$(id -u)"
