import os
import subprocess
from pathlib import Path

import yaml


ROOT = Path(__file__).parents[2]
SCRIPT = ROOT / "scripts" / "control-path.sh"
WORKFLOW = ROOT / ".github" / "workflows" / "control-path.yml"
SUPPORTED_ANDROID_VERSION = "android-14.0.0_r1"
SUPPORTED_BUILD_TARGET = "aosp_cf_x86_64_phone-userdebug"


def run_script(
    command: str,
    *,
    android_version: str = SUPPORTED_ANDROID_VERSION,
    build_target: str = SUPPORTED_BUILD_TARGET,
    summary: Path | None = None,
    require_runner_mounts: bool = False,
):
    environment = os.environ.copy()
    environment.update(
        {
            "ANDROID_VERSION": android_version,
            "ANDROID_TARGET": build_target,
        }
    )
    if summary is not None:
        environment["GITHUB_STEP_SUMMARY"] = str(summary)
    if require_runner_mounts:
        environment["REQUIRE_RUNNER_MOUNTS"] = "true"
    return subprocess.run(
        ["bash", str(SCRIPT), command],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def test_validate_accepts_the_default_control_path_contract():
    result = run_script("validate")

    assert result.returncode == 0
    assert "Input validation: PASS" in result.stdout
    assert SUPPORTED_ANDROID_VERSION in result.stdout
    assert SUPPORTED_BUILD_TARGET in result.stdout


def test_validate_rejects_unsupported_values_with_correction():
    result = run_script(
        "validate",
        android_version="android-13.0.0_r1",
        build_target="arbitrary-shell-input",
    )

    assert result.returncode == 2
    assert "Invalid Android version" in result.stderr
    assert "Invalid build target" in result.stderr
    assert SUPPORTED_ANDROID_VERSION in result.stderr
    assert SUPPORTED_BUILD_TARGET in result.stderr
    assert "dispatch the workflow again" in result.stderr


def test_validate_rejects_missing_values_with_correction():
    result = run_script("validate", android_version="", build_target="")

    assert result.returncode == 2
    assert "<missing>" in result.stderr
    assert "dispatch the workflow again" in result.stderr


def test_validate_treats_shell_syntax_as_data(tmp_path: Path):
    sentinel = tmp_path / "should-not-exist"
    malicious_value = f"{chr(36)}(touch {sentinel})"

    result = run_script("validate", android_version=malicious_value)

    assert result.returncode == 2
    assert not sentinel.exists()
    assert malicious_value in result.stderr


def test_run_emits_phases_and_github_summary(tmp_path: Path):
    summary = tmp_path / "summary.md"

    result = run_script("run", summary=summary)

    assert result.returncode == 0
    assert "== Collect host and tool/version diagnostics ==" in result.stdout
    assert "== Verify control-path boundary ==" in result.stdout
    assert "GitHub dispatch -> validation -> self-hosted runner -> script -> logs: PASS" in result.stdout
    assert "## Control path success" in summary.read_text()
    assert SUPPORTED_ANDROID_VERSION in summary.read_text()
    assert SUPPORTED_BUILD_TARGET in summary.read_text()


def test_run_rejects_missing_runner_mounts_when_required(tmp_path: Path):
    result = run_script(
        "run", summary=tmp_path / "summary.md", require_runner_mounts=True
    )

    assert result.returncode == 1
    assert "Required runner mounts are missing" in result.stderr
    assert "Control path: PASS" not in result.stdout


def test_workflow_is_manual_only_and_serializes_the_shared_runner():
    workflow = yaml.safe_load(WORKFLOW.read_text())
    triggers = workflow.get("on", workflow.get(True))
    inputs = triggers["workflow_dispatch"]["inputs"]

    assert set(triggers) == {"workflow_dispatch"}
    assert inputs["android_version"]["default"] == SUPPORTED_ANDROID_VERSION
    assert inputs["build_target"]["default"] == SUPPORTED_BUILD_TARGET
    assert inputs["android_version"]["type"] == "choice"
    assert inputs["build_target"]["type"] == "choice"
    assert workflow["concurrency"] == {
        "group": "aosp-control-path",
        "cancel-in-progress": False,
    }

    assert workflow["permissions"] == {"contents": "read"}
    validation_job = workflow["jobs"]["validate-inputs"]
    control_job = workflow["jobs"]["control-path"]
    assert validation_job["runs-on"] == "ubuntu-latest"
    assert control_job["needs"] == "validate-inputs"
    assert control_job["steps"][1]["env"]["REQUIRE_RUNNER_MOUNTS"] == "true"
    assert control_job["runs-on"] == ["self-hosted", "linux", "x64", "docker"]


def test_workflow_invokes_repository_script_for_both_boundaries():
    source = WORKFLOW.read_text()

    assert "bash scripts/control-path.sh validate" in source
    assert "bash scripts/control-path.sh run" in source
    assert "actions/checkout@v4" in source
