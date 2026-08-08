from hostcheck import cli
from hostcheck.validation import HostCheckReport


def test_main_returns_configuration_error_code(monkeypatch, capsys):
    monkeypatch.setattr(
        cli.HostCheckConfig,
        "from_environment",
        classmethod(lambda cls: (_ for _ in ()).throw(ValueError("bad config"))),
    )

    assert cli.main() == 2
    assert "bad config" in capsys.readouterr().err


def test_main_returns_host_failure_code(monkeypatch, capsys):
    monkeypatch.setattr(
        cli,
        "validate",
        lambda config, probe: HostCheckReport((("CPU", False, "need more CPUs"),)),
    )

    assert cli.main() == 1
    assert "Host contract: FAIL" in capsys.readouterr().out
