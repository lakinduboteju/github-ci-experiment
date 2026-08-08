from pathlib import Path

from hostcheck.validation import HostCheckConfig, HostContract, HostProbe, validate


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


def contract(**overrides):
    values = {
        "system": "Linux",
        "distribution": "Ubuntu",
        "versions": ("22.04", "24.04"),
        "architectures": ("x86_64", "amd64"),
        "min_cpus": 16,
        "min_memory_bytes": 32 * 1024**3,
        "min_disk_bytes": 500 * 1024**3,
        "required_tools": ("git",),
    }
    values.update(overrides)
    return HostContract(**values)


def test_healthy_host_produces_successful_compact_report(tmp_path: Path):
    report = validate(
        HostCheckConfig(tmp_path / "storage", contract()), HealthyProbe()
    )

    assert report.ok
    assert "Host contract: PASS" in report.summary()
    assert "Storage: PASS" in report.summary()


class BrokenProbe(HealthyProbe):
    def platform(self):
        return ("Darwin", "macOS", "unknown", "arm64")

    def tool_available(self, name):
        return False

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
    report = validate(
        HostCheckConfig(tmp_path / "storage", contract()), BrokenProbe()
    )

    assert not report.ok
    assert any("requires Ubuntu" in failure for failure in report.failures)
    assert any("git" in failure and "install" in failure for failure in report.failures)
    assert any("Docker" in failure and "daemon" in failure for failure in report.failures)
    assert any("16 logical CPUs" in failure for failure in report.failures)
    assert any("32 GiB" in failure for failure in report.failures)
    assert any("500 GiB" in failure for failure in report.failures)
    assert any("write" in failure for failure in report.failures)


def test_contract_is_loaded_from_yaml():
    loaded = HostContract.load()

    assert loaded.distribution == "Ubuntu"
    assert loaded.min_cpus == 16
    assert loaded.min_memory_bytes == 32 * 1024**3
    assert loaded.min_disk_bytes == 500 * 1024**3
