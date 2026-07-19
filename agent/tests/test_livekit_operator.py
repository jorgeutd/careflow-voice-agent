from pathlib import Path

import pytest

from careflow_voice_agent.infrastructure import livekit_agent
from careflow_voice_agent.infrastructure.demo_resources import (
    build_demo_resource_finder,
)
from careflow_voice_agent.infrastructure.livekit_agent import (
    AGENT_INSTRUCTIONS,
    CareFlowAgent,
    ResourceToolInputError,
    build_resource_tool_payload,
    configuration_status,
)
from careflow_voice_agent.infrastructure.livekit_config import (
    VoiceConfigurationError,
    VoiceRuntimeSettings,
    load_local_environment,
    missing_livekit_environment,
)


def test_voice_settings_require_openai_key_without_exposing_it() -> None:
    with pytest.raises(VoiceConfigurationError, match="OPENAI_API_KEY is missing"):
        VoiceRuntimeSettings.from_environment({})

    settings = VoiceRuntimeSettings.from_environment({"OPENAI_API_KEY": "synthetic-test-key"})

    assert settings.openai_api_key == "synthetic-test-key"
    assert "synthetic-test-key" not in repr(settings)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("OPENAI_REQUEST_TIMEOUT_SECONDS", "0"),
        ("OPENAI_REQUEST_TIMEOUT_SECONDS", "not-a-number"),
        ("OPENAI_MAX_RETRIES", "3"),
        ("OPENAI_MAX_RETRIES", "not-an-integer"),
    ],
)
def test_voice_settings_bound_timeout_and_retries(name: str, value: str) -> None:
    with pytest.raises(VoiceConfigurationError):
        VoiceRuntimeSettings.from_environment(
            {
                "OPENAI_API_KEY": "synthetic-test-key",
                name: value,
            }
        )


def test_local_environment_keeps_openai_key_and_imports_livekit_credentials(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / ".env").write_text(
        "OPENAI_API_KEY=synthetic-openai\nLIVEKIT_URL=\n",
        encoding="utf-8",
    )
    (tmp_path / ".env.local").write_text(
        "\n".join(
            (
                "LIVEKIT_URL=wss://synthetic.livekit.cloud",
                "LIVEKIT_API_KEY=synthetic-livekit-key",
                "LIVEKIT_API_SECRET=synthetic-livekit-secret",
                "OPENAI_API_KEY=must-not-override",
            )
        ),
        encoding="utf-8",
    )
    for key in (
        "OPENAI_API_KEY",
        "LIVEKIT_URL",
        "LIVEKIT_API_KEY",
        "LIVEKIT_API_SECRET",
    ):
        monkeypatch.delenv(key, raising=False)

    load_local_environment(tmp_path)

    assert VoiceRuntimeSettings.from_environment().openai_api_key == "synthetic-openai"
    assert missing_livekit_environment() == ()


def test_spawned_job_loads_local_environment_before_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    loaded = False
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    def fake_load_local_environment() -> None:
        nonlocal loaded
        loaded = True
        monkeypatch.setenv("OPENAI_API_KEY", "synthetic-job-key")

    monkeypatch.setattr(
        livekit_agent,
        "load_local_environment",
        fake_load_local_environment,
    )

    settings = livekit_agent.load_voice_runtime_settings()

    assert loaded
    assert settings.openai_api_key == "synthetic-job-key"


def test_resource_tool_payload_returns_only_sourced_synthetic_results() -> None:
    payload = build_resource_tool_payload(
        build_demo_resource_finder(),
        category="pharmacy",
        locality="Columbus, OH",
    )

    assert payload["status"] == "ok"
    results = payload["results"]
    assert isinstance(results, list)
    assert results == [
        {
            "name": "Maple Demo Pharmacy",
            "address": "100 Demo Lane, Columbus, OH",
            "distance_miles": "0.8",
            "source": "CareFlow synthetic directory",
            "source_checked_date": "2026-07-19",
        }
    ]
    assert "not verified" in str(payload["verification_notice"])


def test_resource_tool_payload_fails_closed_for_private_or_unsupported_input() -> None:
    finder = build_demo_resource_finder()

    with pytest.raises(ResourceToolInputError, match="street address"):
        build_resource_tool_payload(
            finder,
            category="pharmacy",
            locality="123 Private Home Street",
        )
    with pytest.raises(ResourceToolInputError, match="unsupported"):
        build_resource_tool_payload(
            finder,
            category="hospital",
            locality="Columbus, OH",
        )


def test_resource_tool_payload_does_not_invent_missing_places() -> None:
    payload = build_resource_tool_payload(
        build_demo_resource_finder(),
        category="grocery",
        locality="Missing Demo City",
    )

    assert payload == {
        "status": "no_results",
        "category": "grocery",
        "message": "No matching synthetic place was found. Do not invent a result.",
    }


def test_agent_instructions_preserve_deterministic_boundaries() -> None:
    assert "read-only synthetic public-place discovery" in AGENT_INSTRUCTIONS
    assert "home address" in AGENT_INSTRUCTIONS
    assert "city, neighborhood, or ZIP code" in AGENT_INSTRUCTIONS
    assert "no appointment was changed" in AGENT_INSTRUCTIONS
    assert "Do not provide medical" in AGENT_INSTRUCTIONS
    assert "Speak only in clear US English" in AGENT_INSTRUCTIONS


def test_agent_exposes_only_the_read_only_resource_tool() -> None:
    agent = CareFlowAgent(build_demo_resource_finder())

    assert [tool.info.name for tool in agent.tools] == ["find_community_resource"]


def test_configuration_status_reports_names_only() -> None:
    ready, missing = configuration_status(
        {
            "OPENAI_API_KEY": "synthetic-test-key",
            "LIVEKIT_URL": "wss://synthetic.livekit.cloud",
        }
    )

    assert ready
    assert missing == ("LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")
