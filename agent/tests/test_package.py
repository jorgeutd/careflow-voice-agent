from pytest import CaptureFixture

from careflow_voice_agent import __version__
from careflow_voice_agent.main import main


def test_package_version_is_defined() -> None:
    assert __version__ == "0.1.0"


def test_foundation_entrypoint_is_explicit(capsys: CaptureFixture[str]) -> None:
    main()

    output = capsys.readouterr().out
    assert "not implemented yet" in output
