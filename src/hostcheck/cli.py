from __future__ import annotations

import sys

from .validation import HostCheckConfig, SystemHostProbe, validate


def main() -> int:
    try:
        report = validate(HostCheckConfig.from_environment(), SystemHostProbe())
    except (OSError, ValueError, KeyError) as error:
        print(f"Host contract: FAIL\nConfiguration: {error}", file=sys.stderr)
        return 2
    print(report.summary())
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
