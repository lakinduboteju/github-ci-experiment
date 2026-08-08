from __future__ import annotations

import os
import sys
from pathlib import Path

from .validation import (
    DEFAULT_STORAGE_NAMES,
    GIB,
    HostCheckConfig,
    SystemHostProbe,
    validate,
)


def _positive_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError as error:
        raise ValueError(f"{name} must be a positive integer") from error
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def config_from_environment() -> HostCheckConfig:
    data_dir = Path(
        os.environ.get("HOSTCHECK_DATA_DIR", "~/.github-ci-experiment")
    ).expanduser()
    paths = {
        name: Path(
            os.environ.get(
                f"HOSTCHECK_{name.upper().replace('-', '_')}", data_dir / name
            )
        )
        for name in DEFAULT_STORAGE_NAMES
    }
    return HostCheckConfig(
        min_cpus=_positive_int("HOSTCHECK_MIN_CPUS", 16),
        min_memory_bytes=_positive_int("HOSTCHECK_MIN_MEMORY_GIB", 32) * GIB,
        min_disk_bytes=_positive_int("HOSTCHECK_MIN_DISK_GIB", 500) * GIB,
        storage_paths=paths,
    )


def main() -> int:
    try:
        report = validate(config_from_environment(), SystemHostProbe())
    except ValueError as error:
        print(f"Host contract: FAIL\nConfiguration: {error}", file=sys.stderr)
        return 2
    print(report.summary())
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
