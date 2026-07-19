"""Local-only configuration loading for the LiveKit/OpenAI operator runtime."""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import dotenv_values, load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[4]
LIVEKIT_ENVIRONMENT_KEYS = (
    "LIVEKIT_URL",
    "LIVEKIT_API_KEY",
    "LIVEKIT_API_SECRET",
)


class VoiceConfigurationError(RuntimeError):
    """Raised when the operator runtime is missing safe local configuration."""


def load_local_environment(project_root: Path = PROJECT_ROOT) -> None:
    """Load ignored local secrets without printing or returning their values."""

    load_dotenv(project_root / ".env", override=False)
    livekit_values = dotenv_values(project_root / ".env.local")
    for key in LIVEKIT_ENVIRONMENT_KEYS:
        value = livekit_values.get(key)
        if isinstance(value, str) and value.strip():
            os.environ[key] = value.strip()


def missing_livekit_environment(
    environ: Mapping[str, str] | None = None,
) -> tuple[str, ...]:
    source = os.environ if environ is None else environ
    return tuple(key for key in LIVEKIT_ENVIRONMENT_KEYS if not source.get(key, "").strip())


@dataclass(frozen=True, slots=True)
class VoiceRuntimeSettings:
    openai_api_key: str = field(repr=False)
    stt_model: str = "gpt-4o-mini-transcribe"
    llm_model: str = "gpt-4.1-mini"
    tts_model: str = "gpt-4o-mini-tts"
    tts_voice: str = "ash"
    request_timeout_seconds: float = 20.0
    max_retries: int = 1
    max_tool_steps: int = 2

    @classmethod
    def from_environment(
        cls,
        environ: Mapping[str, str] | None = None,
    ) -> "VoiceRuntimeSettings":
        source = os.environ if environ is None else environ
        api_key = source.get("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise VoiceConfigurationError(
                "OPENAI_API_KEY is missing; add it to the ignored root .env file"
            )
        if "\n" in api_key or "\r" in api_key:
            raise VoiceConfigurationError("OPENAI_API_KEY must be a single-line value")

        timeout = _bounded_float(
            source.get("OPENAI_REQUEST_TIMEOUT_SECONDS", "20"),
            field_name="OPENAI_REQUEST_TIMEOUT_SECONDS",
            minimum=1.0,
            maximum=60.0,
        )
        retries = _bounded_int(
            source.get("OPENAI_MAX_RETRIES", "1"),
            field_name="OPENAI_MAX_RETRIES",
            minimum=0,
            maximum=2,
        )
        return cls(
            openai_api_key=api_key,
            stt_model=_model_value(source, "OPENAI_STT_MODEL", "gpt-4o-mini-transcribe"),
            llm_model=_model_value(source, "OPENAI_LLM_MODEL", "gpt-4.1-mini"),
            tts_model=_model_value(source, "OPENAI_TTS_MODEL", "gpt-4o-mini-tts"),
            tts_voice=_model_value(source, "OPENAI_TTS_VOICE", "ash"),
            request_timeout_seconds=timeout,
            max_retries=retries,
        )


def _model_value(source: Mapping[str, str], key: str, default: str) -> str:
    value = source.get(key, default).strip()
    if not value or "\n" in value or "\r" in value or len(value) > 120:
        raise VoiceConfigurationError(f"{key} must be a non-empty single-line value")
    return value


def _bounded_float(
    value: str,
    *,
    field_name: str,
    minimum: float,
    maximum: float,
) -> float:
    try:
        parsed = float(value)
    except ValueError as error:
        raise VoiceConfigurationError(f"{field_name} must be numeric") from error
    if not minimum <= parsed <= maximum:
        raise VoiceConfigurationError(f"{field_name} must be between {minimum:g} and {maximum:g}")
    return parsed


def _bounded_int(
    value: str,
    *,
    field_name: str,
    minimum: int,
    maximum: int,
) -> int:
    try:
        parsed = int(value)
    except ValueError as error:
        raise VoiceConfigurationError(f"{field_name} must be an integer") from error
    if not minimum <= parsed <= maximum:
        raise VoiceConfigurationError(f"{field_name} must be between {minimum} and {maximum}")
    return parsed


def main() -> None:
    """Report configuration readiness without printing any secret value."""

    load_local_environment()
    errors: list[str] = []
    try:
        VoiceRuntimeSettings.from_environment()
    except VoiceConfigurationError as error:
        errors.append(str(error))
    missing_livekit = missing_livekit_environment()
    if missing_livekit:
        errors.append(f"missing LiveKit variables: {', '.join(missing_livekit)}")
    if errors:
        for message in errors:
            print(f"Configuration error: {message}")
        raise SystemExit(2)
    print("CareFlow operator configuration is ready.")
