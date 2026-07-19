"""Typed public-resource records for the provider-free community concierge."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from careflow_voice_agent.domain.appointments import require_aware


class ResourceDomainError(ValueError):
    """Base error for invalid community-resource data."""


def _require_trimmed_text(value: str, field_name: str, *, maximum: int) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ResourceDomainError(f"{field_name} must be a non-empty string")
    if value != value.strip():
        raise ResourceDomainError(f"{field_name} must not contain surrounding whitespace")
    if "\n" in value or "\r" in value:
        raise ResourceDomainError(f"{field_name} must be a single line")
    if len(value) > maximum:
        raise ResourceDomainError(f"{field_name} must not exceed {maximum} characters")


@dataclass(frozen=True, slots=True)
class ResourceId:
    value: str

    def __post_init__(self) -> None:
        _require_trimmed_text(self.value, "resource id", maximum=128)


@dataclass(frozen=True, slots=True)
class Locality:
    """Coarse search area such as a city, neighborhood, or ZIP code."""

    value: str

    def __post_init__(self) -> None:
        _require_trimmed_text(self.value, "locality", maximum=80)
        if len(self.value) < 2:
            raise ResourceDomainError("locality must contain at least two characters")

    @property
    def normalized(self) -> str:
        return " ".join(self.value.casefold().split())


class ResourceCategory(StrEnum):
    PHARMACY = "pharmacy"
    GROCERY = "grocery"
    RESTAURANT = "restaurant"
    COMMUNITY_SERVICE = "community_service"


@dataclass(frozen=True, slots=True)
class CommunityResource:
    """Public place metadata returned by a directory provider."""

    id: ResourceId
    name: str
    category: ResourceCategory
    locality: Locality
    address: str
    source_name: str
    source_reference: str
    source_updated_at: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.id, ResourceId):
            raise ResourceDomainError("resource id must be a ResourceId")
        _require_trimmed_text(self.name, "resource name", maximum=160)
        if not isinstance(self.category, ResourceCategory):
            raise ResourceDomainError("resource category must be a ResourceCategory")
        if not isinstance(self.locality, Locality):
            raise ResourceDomainError("resource locality must be a Locality")
        _require_trimmed_text(self.address, "resource address", maximum=240)
        _require_trimmed_text(self.source_name, "source name", maximum=120)
        _require_trimmed_text(self.source_reference, "source reference", maximum=500)
        require_aware(self.source_updated_at, "source_updated_at")
