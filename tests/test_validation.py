from pathlib import Path

from hostcheck.validation import HostCheckConfig, HostProbe, validate


class HealthyProbe(HostProbe):
    def platform(self):
        return ("Linux", "Ubuntu", "24.04", "x86_64")

    def tool_available(self, name):
        return True

    def docker_ready(self):
        return True

    def cpu_count(self):
        return 32

    def memory_bytes(self):
        return 64 * 1024**3

    def free_bytes(self, path):
        return 700 * 1024**3

    def storage_ready(self, path):
        return None


def test_healthy_host_produces_successful_compact_report(tmp_path: Path):
    config = HostCheckConfig(
        storage_paths={"source": tmp_path / "source", "logs": tmp_path / "logs"}
    )

    report = validate(config, HealthyProbe())

    assert report.ok
    assert report.failures == []
    assert "Host contract: PASS" in report.summary()
    assert "Docker: PASS" in report.summary()
    assert "Storage: PASS" in report.summary()


class BrokenProbe(HealthyProbe):
    def platform(self):
        return ("Darwin", "macOS", "unknown", "arm64")

    def tool_available(self, name):
        return name != "git"

    def docker_ready(self):
        return False

    def cpu_count(self):
        return 4

    def memory_bytes(self):
        return 8 * 1024**3

    def free_bytes(self, path):
        return 10 * 1024**3

    def storage_ready(self, path):
        return "cannot create or write directory"


def test_failed_host_aggregates_actionable_failures(tmp_path: Path):
    config = HostCheckConfig(
        storage_paths={"source": tmp_path / "source"},
        required_tools=("git",),
    )

    report = validate(config, BrokenProbe())

    assert not report.ok
    assert any("Ubuntu 22.04 or 24.04" in failure for failure in report.failures)
    assert any("git" in failure and "Install" in failure for failure in report.failures)
    assert any(
        "Docker" in failure and "daemon" in failure for failure in report.failures
    )
    assert any("16 logical CPUs" in failure for failure in report.failures)
    assert any("32 GiB" in failure for failure in report.failures)
    assert any("500 GiB" in failure for failure in report.failures)
    assert any(
        "source" in failure and "write" in failure for failure in report.failures
    )


def test_missing_storage_configuration_fails():
    report = validate(HostCheckConfig(), HealthyProbe())

    assert not report.ok
    assert any(
        "no storage locations configured" in failure for failure in report.failures
    )


def test_thresholds_cannot_weaken_supported_minimums():
    try:
        HostCheckConfig(min_cpus=1)
    except ValueError as error:
        assert "cannot be lower" in str(error)
    else:
        raise AssertionError("weakened resource minimum was accepted")
