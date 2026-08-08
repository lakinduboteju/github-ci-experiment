from hostcheck.cli import config_from_environment


def test_environment_config_overrides_thresholds_and_storage(monkeypatch):
    monkeypatch.setenv("HOSTCHECK_MIN_CPUS", "24")
    monkeypatch.setenv("HOSTCHECK_MIN_MEMORY_GIB", "64")
    monkeypatch.setenv("HOSTCHECK_MIN_DISK_GIB", "750")
    monkeypatch.setenv("HOSTCHECK_DATA_DIR", "/srv/aosp-ci")
    monkeypatch.setenv("HOSTCHECK_AOSP_SOURCE", "/mnt/aosp/source")

    config = config_from_environment()

    assert config.min_cpus == 24
    assert config.min_memory_bytes == 64 * 1024**3
    assert config.min_disk_bytes == 750 * 1024**3
    assert config.storage_paths["aosp-source"].as_posix() == "/mnt/aosp/source"
    assert config.storage_paths["logs"].as_posix() == "/srv/aosp-ci/logs"


def test_invalid_threshold_is_rejected(monkeypatch):
    monkeypatch.setenv("HOSTCHECK_MIN_CPUS", "zero")

    try:
        config_from_environment()
    except ValueError as error:
        assert str(error) == "HOSTCHECK_MIN_CPUS must be a positive integer"
    else:
        raise AssertionError("invalid threshold was accepted")
