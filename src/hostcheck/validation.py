from __future__ import annotations

import os
import platform as platform_module
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import yaml
from dotenv import load_dotenv

GIB = 1024**3
DEFAULT_STORAGE_PATH = Path("/tmp/github-ci-experiment")
CONTRACT_FILE = "host-contract.yaml"


class HostProbe(Protocol):
    def platform(self) -> tuple[str, str, str, str]: ...
    def tool_available(self, name: str) -> bool: ...
    def docker_ready(self) -> bool: ...
    def cpu_count(self) -> int: ...
    def memory_bytes(self) -> int: ...
    def free_bytes(self, path: Path) -> int: ...
    def storage_ready(self, path: Path) -> str | None: ...


@dataclass(frozen=True)
class HostContract:
    system: str
    distribution: str
    versions: tuple[str, ...]
    architectures: tuple[str, ...]
    min_cpus: int
    min_memory_bytes: int
    min_disk_bytes: int
    required_tools: tuple[str, ...]

    @classmethod
    def load(cls, path: Path | None = None) -> HostContract:
        source = path or Path(__file__).with_name(CONTRACT_FILE)
        with source.open() as stream:
            raw = yaml.safe_load(stream)
        platform = raw["platform"]
        resources = raw["resources"]
        return cls(
            system=platform["system"],
            distribution=platform["distribution"],
            versions=tuple(platform["versions"]),
            architectures=tuple(platform["architectures"]),
            min_cpus=resources["min_cpus"],
            min_memory_bytes=resources["min_memory_gib"] * GIB,
            min_disk_bytes=resources["min_disk_gib"] * GIB,
            required_tools=tuple(raw["required_tools"]),
        )


@dataclass(frozen=True)
class HostCheckConfig:
    storage_path: Path
    contract: HostContract

    @classmethod
    def from_environment(cls, contract: HostContract | None = None) -> HostCheckConfig:
        load_dotenv(override=False)
        return cls(
            storage_path=Path(
                os.environ.get("HOST_STORAGE_PATH", str(DEFAULT_STORAGE_PATH))
            ).expanduser(),
            contract=contract or HostContract.load(),
        )


@dataclass(frozen=True)
class HostCheckReport:
    checks: tuple[tuple[str, bool, str], ...]

    @property
    def ok(self) -> bool:
        return all(passed for _, passed, _ in self.checks)

    @property
    def failures(self) -> list[str]:
        return [message for _, passed, message in self.checks if not passed]

    def summary(self) -> str:
        lines = [f"Host contract: {'PASS' if self.ok else 'FAIL'}"]
        lines.extend(
            f"{name}: {'PASS' if passed else 'FAIL'} — {message}"
            for name, passed, message in self.checks
        )
        return "\n".join(lines)


class SystemHostProbe:
    def platform(self) -> tuple[str, str, str, str]:
        system = platform_module.system()
        distribution = "unknown"
        version = "unknown"
        machine = platform_module.machine()
        if system == "Linux":
            try:
                release = platform_module.freedesktop_os_release()
                distribution = release.get("NAME", distribution)
                version = release.get("VERSION_ID", version)
            except (AttributeError, OSError):
                pass
        return system, distribution, version, machine

    def tool_available(self, name: str) -> bool:
        return shutil.which(name) is not None

    def docker_ready(self) -> bool:
        try:
            result = subprocess.run(
                ["docker", "info"],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return False
        return result.returncode == 0

    def cpu_count(self) -> int:
        return os.cpu_count() or 0

    def memory_bytes(self) -> int:
        try:
            with Path("/proc/meminfo").open() as meminfo:
                for line in meminfo:
                    if line.startswith("MemTotal:"):
                        return int(line.split()[1]) * 1024
        except OSError:
            pass
        return 0

    def free_bytes(self, path: Path) -> int:
        return shutil.disk_usage(path).free

    def storage_ready(self, path: Path) -> str | None:
        try:
            path.mkdir(parents=True, exist_ok=True)
            if not os.access(path, os.W_OK | os.X_OK):
                return "directory is not writable"
            with tempfile.NamedTemporaryFile(dir=path):
                pass
        except OSError as error:
            return f"cannot create or write directory: {error}"
        return None


def validate(config: HostCheckConfig, probe: HostProbe) -> HostCheckReport:
    contract = config.contract
    checks: list[tuple[str, bool, str]] = []
    system, distribution, version, machine = probe.platform()
    platform_ok = (
        system == contract.system
        and distribution == contract.distribution
        and version in contract.versions
        and machine in contract.architectures
    )
    checks.append(
        (
            "Platform",
            platform_ok,
            f"{distribution} {version} {machine}; "
            + (
                f"supported: {contract.distribution} {', '.join(contract.versions)} {', '.join(contract.architectures)}"
                if platform_ok
                else f"requires {contract.distribution} {', '.join(contract.versions)} {', '.join(contract.architectures)}"
            ),
        )
    )
    missing = [
        name for name in contract.required_tools if not probe.tool_available(name)
    ]
    checks.append(
        (
            "Tools",
            not missing,
            "all required tools available"
            if not missing
            else f"missing {', '.join(missing)}; install the missing command-line tools.",
        )
    )
    docker_ok = probe.docker_ready()
    checks.append(
        (
            "Docker",
            docker_ok,
            "daemon is available"
            if docker_ok
            else "Docker daemon is unavailable; start Docker and ensure this user can access it.",
        )
    )
    cpus = probe.cpu_count()
    checks.append(
        (
            "CPU",
            cpus >= contract.min_cpus,
            f"{cpus} logical CPUs (minimum {contract.min_cpus})"
            if cpus >= contract.min_cpus
            else f"{cpus} logical CPUs; need at least {contract.min_cpus} logical CPUs.",
        )
    )
    memory = probe.memory_bytes()
    checks.append(
        (
            "Memory",
            memory >= contract.min_memory_bytes,
            f"{memory / GIB:.1f} GiB available (minimum {contract.min_memory_bytes / GIB:.0f} GiB)"
            if memory >= contract.min_memory_bytes
            else f"{memory / GIB:.1f} GiB available; need at least {contract.min_memory_bytes / GIB:.0f} GiB.",
        )
    )
    error = probe.storage_ready(config.storage_path)
    try:
        free = probe.free_bytes(config.storage_path)
    except OSError as exc:
        free = 0
        error = error or f"cannot inspect free space: {exc}"
    if free < contract.min_disk_bytes:
        capacity_error = f"only {free / GIB:.1f} GiB free; need at least {contract.min_disk_bytes / GIB:.0f} GiB"
        error = f"{error}; {capacity_error}" if error else capacity_error
    checks.append(
        (
            "Storage",
            error is None,
            "configured storage location is ready"
            if error is None
            else f"{config.storage_path}: {error}",
        )
    )
    return HostCheckReport(tuple(checks))
