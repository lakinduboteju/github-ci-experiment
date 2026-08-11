#!/usr/bin/env bash
set -Eeuo pipefail

# Keep this first control-path contract deliberately small. Future AOSP
# baselines and targets should be added deliberately, with matching workflow
# options and tests.
SUPPORTED_ANDROID_VERSION="android-14.0.0_r1"
SUPPORTED_BUILD_TARGET="aosp_cf_x86_64_phone-userdebug"

usage() {
  cat <<'EOF'
Usage: scripts/control-path.sh {validate|run}

Inputs are read from ANDROID_VERSION and ANDROID_TARGET.
EOF
}

validate_inputs() {
  local android_version="${ANDROID_VERSION:-}"
  local build_target="${ANDROID_TARGET:-}"
  local invalid=0

  if [[ "$android_version" != "$SUPPORTED_ANDROID_VERSION" ]]; then
    printf 'Invalid Android version: %s\n' "${android_version:-<missing>}" >&2
    printf 'Supported Android versions: %s\n' "$SUPPORTED_ANDROID_VERSION" >&2
    invalid=1
  fi
  if [[ "$build_target" != "$SUPPORTED_BUILD_TARGET" ]]; then
    printf 'Invalid build target: %s\n' "${build_target:-<missing>}" >&2
    printf 'Supported build targets: %s\n' "$SUPPORTED_BUILD_TARGET" >&2
    invalid=1
  fi

  if (( invalid )); then
    printf 'Choose a supported value and dispatch the workflow again.\n' >&2
    return 2
  fi

  printf 'Input validation: PASS\n'
  printf 'Android version: %s\n' "$android_version"
  printf 'Build target: %s\n' "$build_target"
}

phase() {
  printf '\n== %s ==\n' "$1"
}

print_tool_version() {
  local tool="$1"
  local version
  if ! command -v "$tool" >/dev/null 2>&1; then
    printf '%s: not available\n' "$tool"
    return 0
  fi
  version="$($tool --version 2>&1 | head -n 1 || true)"
  printf '%s: %s\n' "$tool" "${version:-version unavailable}"
}

append_summary() {
  if [[ -z "${GITHUB_STEP_SUMMARY:-}" ]]; then
    return 0
  fi

  cat >> "$GITHUB_STEP_SUMMARY" <<EOF
## Control path success

- Android version: \`$ANDROID_VERSION\`
- Build target: \`$ANDROID_TARGET\`
- Runner: \`${RUNNER_NAME:-local execution}\`
- AOSP synchronization/build: not run (control-path smoke test)
EOF
}

run_control_path() {
  phase "Validate dispatch inputs"
  validate_inputs

  phase "Collect host and tool/version diagnostics"
  printf 'Host: %s\n' "$(uname -srm)"
  printf 'Kernel: %s\n' "$(uname -v)"
  printf 'User: %s (uid=%s)\n' "$(id -un)" "$(id -u)"
  printf 'Working directory: %s\n' "$PWD"
  printf 'Git revision: %s\n' "$(git rev-parse --short HEAD 2>/dev/null || printf 'unknown')"
  printf 'Runner OS/architecture: %s/%s\n' "${RUNNER_OS:-unknown}" "${RUNNER_ARCH:-unknown}"
  printf 'Runner labels: %s\n' "${RUNNER_LABELS:-unknown}"
  printf 'Storage view:\n'
  df -h .
  printf 'Tool versions:\n'
  for tool in bash git curl jq python3 make tar gzip docker; do
    print_tool_version "$tool"
  done

  phase "Verify control-path boundary"
  printf 'Selected Android version: %s\n' "$ANDROID_VERSION"
  printf 'Selected build target: %s\n' "$ANDROID_TARGET"
  printf 'AOSP synchronization and compilation are intentionally deferred to a later issue.\n'
  local missing_mounts=0
  printf 'Approved runner mounts:\n'
  for mount in /workspace/source /workspace/cache /workspace/output /workspace/logs; do
    if [[ -d "$mount" ]]; then
      printf '%s: present\n' "$mount"
    else
      missing_mounts=1
      printf '%s: not present in this execution context\n' "$mount"
    fi
  done
  if [[ "${REQUIRE_RUNNER_MOUNTS:-false}" == "true" && "$missing_mounts" == "1" ]]; then
    printf 'Required runner mounts are missing; refusing to report success.\n' >&2
    return 1
  fi

  phase "Success summary"
  printf 'Control path: PASS\n'
  printf 'GitHub dispatch -> validation -> self-hosted runner -> script -> logs: PASS\n'
  append_summary
}

main() {
  case "${1:-}" in
    validate)
      validate_inputs
      ;;
    run)
      run_control_path
      ;;
    *)
      usage >&2
      return 2
      ;;
  esac
}

main "$@"
