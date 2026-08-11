from pathlib import Path

import pytest

from runner.runnerctl import (
    DEFAULT_ENV_FILE,
    RunnerConfig,
    container_args,
    ensure_env_file,
    execute,
)


class FakeDocker:
    def __init__(self, returncode=0, container_exists=False):
        self.calls = []
        self.returncode = returncode
        self.container_exists = container_exists

    def run(self, args, *, check=True):
        self.calls.append((args, check))
        returncode = self.returncode
        if args[:1] == ["inspect"]:
            returncode = 0 if self.container_exists else 1
        return type("Result", (), {"returncode": returncode, "stdout": "running\n"})()


def credential_file(tmp_path: Path, mode=0o600) -> Path:
    path = tmp_path / "runner.env"
    path.write_text("RUNNER_URL=https://github.com/example/repo\nRUNNER_TOKEN=secret\n")
    path.chmod(mode)
    return path


def test_credential_file_requires_private_mode_and_names(tmp_path):
    ensure_env_file(credential_file(tmp_path))
    with pytest.raises(ValueError, match="must not be readable"):
        ensure_env_file(credential_file(tmp_path, 0o640))

    unreadable_to_host = tmp_path / "unreadable.env"
    unreadable_to_host.write_text("RUNNER_URL=private\nRUNNER_TOKEN=private\n")
    unreadable_to_host.chmod(0o600)
    ensure_env_file(unreadable_to_host)


def test_default_credential_file_is_module_local():
    assert DEFAULT_ENV_FILE.name == ".env"
    assert DEFAULT_ENV_FILE.parent.name == "runner"


def test_container_args_mount_only_approved_directories(tmp_path):
    config = RunnerConfig(tmp_path / "root")
    args = container_args(config, tmp_path / "runner.env")

    assert "--privileged" not in args
    assert "/var/run/docker.sock" not in " ".join(args)
    assert args[-1] == config.image
    mounts = [
        args[index + 1]
        for index, value in enumerate(args[:-1])
        if value == "--mount" and ",dst=/run/secrets/" not in args[index + 1]
    ]
    assert {mount.split(",dst=")[1] for mount in mounts} == {
        "/runner-state",
        "/workspace/source",
        "/workspace/cache",
        "/workspace/output",
        "/workspace/logs",
    }


def test_start_creates_persistent_directories_and_uses_env_file(tmp_path):
    env_file = credential_file(tmp_path)
    config = RunnerConfig(tmp_path / "root")
    docker = FakeDocker()

    assert execute(config, env_file, "start", docker) == 0
    assert all(path.is_dir() for path in config.paths.values())
    args, check = docker.calls[1]
    assert check is True
    assert "--env-file" not in args
    assert "/run/secrets/runner.env" in " ".join(args)
    assert "=secret" not in " ".join(args)
    assert str(env_file) in " ".join(args)


def test_start_restarts_existing_container_without_recreating_mounts(tmp_path):
    config = RunnerConfig(tmp_path / "root")
    docker = FakeDocker(container_exists=True)

    assert execute(config, tmp_path / "unused", "start", docker) == 0
    assert [call[0][0] for call in docker.calls] == ["inspect", "start"]


def test_restart_uses_persistent_state_without_credential_mount(tmp_path):
    env_file = credential_file(tmp_path)
    config = RunnerConfig(tmp_path / "root")
    config.create_directories()
    (config.paths["state"] / ".runner").write_text("registered")
    docker = FakeDocker()

    assert execute(config, env_file, "start", docker) == 0
    assert "/run/secrets/runner.env" not in " ".join(docker.calls[0][0])


def test_status_returns_docker_result_and_diagnose_does_not_fail_on_missing_logs(tmp_path):
    config = RunnerConfig(tmp_path / "root")
    docker = FakeDocker(returncode=1)

    assert execute(config, tmp_path / "unused", "status", docker) == 1
    assert execute(config, tmp_path / "unused", "diagnose", docker) == 0
    assert [call[0][0] for call in docker.calls] == ["inspect", "ps", "logs"]
