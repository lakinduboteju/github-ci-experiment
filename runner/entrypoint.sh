#!/usr/bin/env bash
set -Eeuo pipefail

# The runner expects its bin/ directory to be relative to the working
# directory. Keep the pinned installation in persistent state so that the
# registered runner and its runtime dependencies survive container recreation.
if [[ ! -x ./run.sh ]]; then
  cp --archive --no-preserve=ownership /opt/actions-runner/. /runner-state/
fi

if [[ ! -f .runner ]]; then
  credential_file="${RUNNER_CREDENTIAL_FILE:-/run/secrets/runner.env}"
  if [[ ! -r "$credential_file" ]]; then
    echo "runner credential file is unavailable: $credential_file" >&2
    exit 2
  fi
  # The file is mounted read-only by runnerctl and is never copied to state.
  while IFS='=' read -r name value; do
    case "$name" in
      RUNNER_URL|RUNNER_TOKEN|RUNNER_NAME|RUNNER_LABELS) export "$name=$value" ;;
    esac
  done < "$credential_file"
  : "${RUNNER_URL:?RUNNER_URL is required for first-run registration}"
  : "${RUNNER_TOKEN:?RUNNER_TOKEN is required for first-run registration}"
  ./config.sh --unattended --replace --url "$RUNNER_URL" --token "$RUNNER_TOKEN" \
    --name "${RUNNER_NAME:-persistent-docker-runner}" \
    --labels "${RUNNER_LABELS:-self-hosted,linux,x64,docker}" --work "_work"
  unset RUNNER_TOKEN RUNNER_URL RUNNER_NAME RUNNER_LABELS
fi

exec ./run.sh
