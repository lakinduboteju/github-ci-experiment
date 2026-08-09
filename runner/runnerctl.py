"""Small, observable lifecycle controller for the persistent runner container."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_IMAGE = "github-ci-experiment/runner:2.328.0"
DEFAULT_CONTAINER = "github-ci-experiment-runner"
MOUNT_NAMES = ("state", "source", "cache", "output", "logs")
DEFAULT_ENV_FILE = Path(__file__).with_name(".env")


@dataclass(frozen=True)
class RunnerConfig:
    root: Path
    image: str = DEFAULT_IMAGE
    container: str = DEFAULT_CONTAINER

    @property
    def paths(self) -> dict[str, Path]:
        return {name: self.root / name for name in MOUNT_NAMES}

    def create_directories(self) -> None:
        for path in self.paths.values():
            path.mkdir(parents=True, exist_ok=True)


class Docker:
    def run(
        self, args: list[str], *, check: bool = True
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["docker", *args], check=check, text=True, capture_output=True)


def print_result(result: subprocess.CompletedProcess[str]) -> None:
    if getattr(result, "stdout", ""):
        print(result.stdout, end="")
    if getattr(result, "stderr", ""):
        print(result.stderr, end="", file=sys.stderr)


def container_args(config: RunnerConfig, credential_file: Path | None) -> list[str]:
    paths = config.paths
    args = [
        "run", "--detach", "--init", "--name", config.container,
        "--restart", "unless-stopped", "--security-opt",
        "no-new-privileges:true", "--cap-drop", "ALL",
    ]
    if credential_file is not None:
        args.extend([
            "--mount",
            f"type=bind,src={credential_file},dst=/run/secrets/runner.env,readonly",
        ])
    for name, destination in (
        ("state", "/runner-state"),
        ("source", "/workspace/source"),
        ("cache", "/workspace/cache"),
        ("output", "/workspace/output"),
        ("logs", "/workspace/logs"),
    ):
        args.extend(["--mount", f"type=bind,src={paths[name]},dst={destination}"])
    args.append(config.image)
    return args


def ensure_env_file(path: Path) -> None:
    if not path.is_file():
        raise ValueError(f"credential env file does not exist: {path}")
    if path.stat().st_mode & 0o077:
        raise ValueError(f"credential env file must not be readable by group or others: {path}")


def execute(config: RunnerConfig, env_file: Path, command: str, docker: Docker) -> int:
    if command == "setup":
        ensure_env_file(env_file)
        config.create_directories()
        print(f"Prepared runner directories under {config.root}")
        return 0
    if command == "start":
        config.create_directories()
        existing = docker.run(
            ["inspect", "--format", "{{.State.Status}}", config.container],
            check=False,
        )
        if existing.returncode == 0:
            docker.run(["start", config.container])
            print(f"Started {config.container}")
            return 0
        first_start = not (config.paths["state"] / ".runner").exists()
        if first_start:
            ensure_env_file(env_file)
        docker.run(container_args(config, env_file if first_start else None))
        print(f"Started {config.container}")
        return 0
    if command == "stop":
        return docker.run(["stop", "--time", "30", config.container], check=False).returncode
    if command == "status":
        result = docker.run(["inspect", "--format", "{{.State.Status}}", config.container], check=False)
        if result.returncode == 0:
            print("Runner container:", result.stdout.strip())
        return result.returncode
    if command == "diagnose":
        print_result(docker.run([
            "ps", "--filter", f"name=^{config.container}$",
            "--format", "table {{.Names}}\\t{{.Status}}\\t{{.Image}}",
        ], check=False))
        print_result(docker.run(["logs", "--tail", "100", config.container], check=False))
        return 0
    raise ValueError(f"unknown lifecycle command: {command}")


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description="Operate the persistent Docker runner")
    result.add_argument("command", choices=("setup", "start", "stop", "status", "diagnose"))
    result.add_argument(
        "--root",
        type=Path,
        default=Path(
            os.environ.get("RUNNER_ROOT", "/tmp/github-ci-experiment/runner")
        ),
    )
    result.add_argument(
        "--env-file",
        type=Path,
        default=Path(
            os.environ.get(
                "RUNNER_ENV_FILE", str(DEFAULT_ENV_FILE)
            )
        ).expanduser()
    )
    result.add_argument("--image", default=DEFAULT_IMAGE)
    result.add_argument("--container", default=DEFAULT_CONTAINER)
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        return execute(
            RunnerConfig(args.root, args.image, args.container),
            args.env_file,
            args.command,
            Docker(),
        )
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or "").strip()
        print(f"runnerctl: Docker command failed{': ' + detail if detail else ''}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f"runnerctl: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
