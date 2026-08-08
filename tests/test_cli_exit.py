from hostcheck import cli
from hostcheck.validation import HostCheckReport


def test_main_returns_configuration_error_code(monkeypatch, capsys):
    monkeypatch.setenv("HOSTCHECK_MIN_CPUS", "invalid")

    assert cli.main() == 2
    assert "HOSTCHECK_MIN_CPUS must be a positive integer" in capsys.readouterr().err


def test_main_returns_host_failure_code(monkeypatch, capsys):
    monkeypatch.setattr(
        cli,
        "validate",
        lambda config, probe: HostCheckReport((("CPU", False, "need more CPUs"),)),
    )

    assert cli.main() == 1
    assert "Host contract: FAIL" in capsys.readouterr().out
