"""Provider-independent nearby public-resource search contracts."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol

from careflow_voice_agent.domain.appointments import require_aware
from careflow_voice_agent.domain.resources import (
    CommunityResource,
    Locality,
    ResourceCategory,
)


class ResourceSearchError(RuntimeError):
    """Base error for community-resource discovery."""


class NoResourcesFoundError(ResourceSearchError):
    """Raised when a directory has no matching public resources."""


class ResourceProviderUnavailableError(ResourceSearchError):
    """Raised when a resource provider cannot return a trustworthy result."""


class ResourceIntegrityError(ResourceSearchError):
    """Raised when a provider violates the typed search contract."""


@dataclass(frozen=True, slots=True)
class ResourceSearchQuery:
    category: ResourceCategory
    locality: Locality
    max_results: int = 3

    def __post_init__(self) -> None:
        if not isinstance(self.category, ResourceCategory):
            raise TypeError("category must be a ResourceCategory")
        if not isinstance(self.locality, Locality):
            raise TypeError("locality must be a Locality")
        if (
            not isinstance(self.max_results, int)
            or isinstance(self.max_results, bool)
            or not 1 <= self.max_results <= 5
        ):
            raise ValueError("max_results must be an integer from 1 through 5")


@dataclass(frozen=True, slots=True)
class ResourceMatch:
    resource: CommunityResource
    distance_miles: Decimal

    def __post_init__(self) -> None:
        if not isinstance(self.resource, CommunityResource):
            raise TypeError("resource must be a CommunityResource")
        if (
            not isinstance(self.distance_miles, Decimal)
            or not self.distance_miles.is_finite()
            or self.distance_miles < Decimal(0)
        ):
            raise ValueError("distance_miles must be a finite non-negative Decimal")


@dataclass(frozen=True, slots=True)
class ResourceSearchResult:
    query: ResourceSearchQuery
    matches: tuple[ResourceMatch, ...]
    retrieved_at: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.query, ResourceSearchQuery):
            raise TypeError("query must be a ResourceSearchQuery")
        if not self.matches:
            raise ValueError("resource search result must contain at least one match")
        if len(self.matches) > self.query.max_results:
            raise ValueError("resource search result exceeds the requested result cap")
        if any(not isinstance(match, ResourceMatch) for match in self.matches):
            raise TypeError("matches must contain only ResourceMatch values")
        require_aware(self.retrieved_at, "retrieved_at")


class Clock(Protocol):
    def now(self) -> datetime:
        """Return a timezone-aware current instant."""


class ResourceDirectory(Protocol):
    def search(self, query: ResourceSearchQuery) -> tuple[ResourceMatch, ...]:
        """Return typed public-resource matches or an explicit provider error."""


class CommunityResourceFinder:
    """Validate, order, and cap nearby-resource results."""

    def __init__(self, *, clock: Clock, directory: ResourceDirectory) -> None:
        self._clock = clock
        self._directory = directory

    def find(self, query: ResourceSearchQuery) -> ResourceSearchResult:
        matches = self._directory.search(query)
        retrieved_at = self._clock.now()
        require_aware(retrieved_at, "clock.now")
        for match in matches:
            if not isinstance(match, ResourceMatch):
                raise ResourceIntegrityError("resource provider returned an invalid match")
            if match.resource.category is not query.category:
                raise ResourceIntegrityError("resource provider returned the wrong category")
            if match.resource.source_updated_at > retrieved_at:
                raise ResourceIntegrityError("resource provider returned future-dated metadata")

        ordered = tuple(
            sorted(
                matches,
                key=lambda match: (
                    match.distance_miles,
                    match.resource.name.casefold(),
                    match.resource.id.value,
                ),
            )[: query.max_results]
        )
        if not ordered:
            raise NoResourcesFoundError("no matching public resources were found")

        return ResourceSearchResult(
            query=query,
            matches=ordered,
            retrieved_at=retrieved_at,
        )
