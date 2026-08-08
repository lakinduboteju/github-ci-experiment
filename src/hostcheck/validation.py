from __future__ import annotations

import os
import platform as platform_module
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

GIB = 1024**3
MIN_CPUS = 16
MIN_MEMORY_BYTES = 32 * GIB
MIN_DISK_BYTES = 500 * GIB
DEFAULT_TOOLS = ("docker", "git", "curl", "python3", "make", "tar", "gzip")
DEFAULT_STORAGE_NAMES = ("runner-state", "aosp-source", "downloads", "output", "logs")


class HostProbe(Protocol):
    def platform(self) -> tuple[str, str, str, str]: ...
    def tool_available(self, name: str) -> bool: ...
    def docker_ready(self) -> bool: ...
    def cpu_count(self) -> int: ...
    def memory_bytes(self) -> int: ...
    def free_bytes(self, path: Path) -> int: ...
    def storage_ready(self, path: Path) -> str | None: ...


@dataclass(frozen=True)
class HostCheckConfig:
    min_cpus: int = MIN_CPUS
    min_memory_bytes: int = MIN_MEMORY_BYTES
    min_disk_bytes: int = MIN_DISK_BYTES
    required_tools: tuple[str, ...] = DEFAULT_TOOLS
    storage_paths: dict[str, Path] = field(default_factory=dict)

    def __post_init__(self):
        if (
            self.min_cpus < MIN_CPUS
            or self.min_memory_bytes < MIN_MEMORY_BYTES
            or self.min_disk_bytes < MIN_DISK_BYTES
        ):
            raise ValueError(
                "configured thresholds cannot be lower than the supported host minimums"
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
    checks: list[tuple[str, bool, str]] = []
    system, distribution, version, machine = probe.platform()
    platform_ok = (
        system == "Linux"
        and distribution == "Ubuntu"
        and version in {"22.04", "24.04"}
        and machine in {"x86_64", "amd64"}
    )
    checks.append(
        (
            "Platform",
            platform_ok,
            f"{distribution} {version} {machine}; "
            + (
                "supported: Ubuntu 22.04 or 24.04 x86_64"
                if platform_ok
                else "requires Ubuntu 22.04 or 24.04 x86_64"
            ),
        )
    )
    missing = [name for name in config.required_tools if not probe.tool_available(name)]
    checks.append(
        (
            "Tools",
            not missing,
            "all required tools available"
            if not missing
            else f"missing {', '.join(missing)}; Install the missing command-line tools.",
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
            cpus >= config.min_cpus,
            f"{cpus} logical CPUs (minimum {config.min_cpus})"
            if cpus >= config.min_cpus
            else f"{cpus} logical CPUs; need at least {config.min_cpus} logical CPUs.",
        )
    )
    memory = probe.memory_bytes()
    checks.append(
        (
            "Memory",
            memory >= config.min_memory_bytes,
            f"{memory / GIB:.1f} GiB available (minimum {config.min_memory_bytes / GIB:.0f} GiB)"
            if memory >= config.min_memory_bytes
            else f"{memory / GIB:.1f} GiB available; need at least {config.min_memory_bytes / GIB:.0f} GiB.",
        )
    )
    storage_failures = []
    if not config.storage_paths:
        storage_failures.append(
            "no storage locations configured; set runner-state, source, downloads, output, and logs paths"
        )
    for name, path in config.storage_paths.items():
        error = probe.storage_ready(path)
        try:
            free = probe.free_bytes(path)
        except OSError as exc:
            free = 0
            error = error or f"cannot inspect free space: {exc}"
        if free < config.min_disk_bytes:
            capacity_error = f"only {free / GIB:.1f} GiB free; need at least {config.min_disk_bytes / GIB:.0f} GiB"
            error = f"{error}; {capacity_error}" if error else capacity_error
        if error:
            storage_failures.append(f"{name} ({path}): {error}")
    checks.append(
        (
            "Storage",
            not storage_failures,
            "all configured locations are ready"
            if not storage_failures
            else "; ".join(storage_failures),
        )
    )
    return HostCheckReport(tuple(checks))
