"""Deterministic synthetic resource-directory adapter."""

from threading import RLock

from careflow_voice_agent.application.resources import (
    ResourceMatch,
    ResourceProviderUnavailableError,
    ResourceSearchQuery,
)


class InMemoryResourceDirectory:
    """Search synthetic public places without network or provider dependencies."""

    def __init__(self, matches: tuple[ResourceMatch, ...]) -> None:
        if any(not isinstance(match, ResourceMatch) for match in matches):
            raise TypeError("matches must contain only ResourceMatch values")
        identifiers = [match.resource.id for match in matches]
        if len(set(identifiers)) != len(identifiers):
            raise ValueError("resource identifiers must be unique")
        self._matches = matches
        self._fail_next = False
        self._lock = RLock()

    def fail_next_search(self) -> None:
        """Inject one provider-style failure before returning any result."""

        with self._lock:
            self._fail_next = True

    def search(self, query: ResourceSearchQuery) -> tuple[ResourceMatch, ...]:
        with self._lock:
            if self._fail_next:
                self._fail_next = False
                raise ResourceProviderUnavailableError(
                    "the public-resource directory is unavailable"
                )
            return tuple(
                match
                for match in self._matches
                if match.resource.category is query.category
                and match.resource.locality.normalized == query.locality.normalized
            )
