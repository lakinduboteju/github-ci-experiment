from hostcheck.validation import DEFAULT_STORAGE_PATH, HostCheckConfig


def test_config_uses_host_storage_path(monkeypatch):
    monkeypatch.delenv("HOST_STORAGE_PATH", raising=False)
    config = HostCheckConfig.from_environment()
    assert config.storage_path == DEFAULT_STORAGE_PATH

    monkeypatch.setenv("HOST_STORAGE_PATH", "/mnt/runner")
    assert HostCheckConfig.from_environment().storage_path.as_posix() == "/mnt/runner"
