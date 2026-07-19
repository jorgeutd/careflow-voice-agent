from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from careflow_voice_agent.application.resources import (
    CommunityResourceFinder,
    NoResourcesFoundError,
    ResourceIntegrityError,
    ResourceMatch,
    ResourceProviderUnavailableError,
    ResourceSearchQuery,
)
from careflow_voice_agent.domain.resources import (
    CommunityResource,
    Locality,
    ResourceCategory,
    ResourceDomainError,
    ResourceId,
)
from careflow_voice_agent.infrastructure.memory import FakeClock
from careflow_voice_agent.infrastructure.memory_resources import (
    InMemoryResourceDirectory,
)

NOW = datetime(2026, 7, 19, 15, 0, tzinfo=UTC)
LOCALITY = Locality("Columbus, OH")


def make_match(
    identifier: str,
    name: str,
    category: ResourceCategory,
    distance: str,
) -> ResourceMatch:
    return ResourceMatch(
        resource=CommunityResource(
            id=ResourceId(identifier),
            name=name,
            category=category,
            locality=LOCALITY,
            address=f"{identifier} Demo Street, Columbus, OH",
            source_name="Synthetic test directory",
            source_reference=f"synthetic://{identifier}",
            source_updated_at=NOW,
        ),
        distance_miles=Decimal(distance),
    )


def test_resource_finder_orders_and_caps_results() -> None:
    directory = InMemoryResourceDirectory(
        (
            make_match("far", "Far Market", ResourceCategory.GROCERY, "3.2"),
            make_match("near-z", "Zulu Market", ResourceCategory.GROCERY, "0.5"),
            make_match("near-a", "Alpha Market", ResourceCategory.GROCERY, "0.5"),
        )
    )
    finder = CommunityResourceFinder(clock=FakeClock(NOW), directory=directory)

    result = finder.find(
        ResourceSearchQuery(
            category=ResourceCategory.GROCERY,
            locality=Locality("columbus, oh"),
            max_results=2,
        )
    )

    assert [match.resource.id.value for match in result.matches] == ["near-a", "near-z"]
    assert result.retrieved_at == NOW


def test_resource_finder_returns_explicit_no_results_error() -> None:
    finder = CommunityResourceFinder(
        clock=FakeClock(NOW),
        directory=InMemoryResourceDirectory(()),
    )

    with pytest.raises(NoResourcesFoundError):
        finder.find(
            ResourceSearchQuery(
                category=ResourceCategory.PHARMACY,
                locality=LOCALITY,
            )
        )


def test_resource_directory_failure_is_explicit_and_one_shot() -> None:
    match = make_match("pharmacy", "Demo Pharmacy", ResourceCategory.PHARMACY, "1.0")
    directory = InMemoryResourceDirectory((match,))
    finder = CommunityResourceFinder(clock=FakeClock(NOW), directory=directory)
    query = ResourceSearchQuery(
        category=ResourceCategory.PHARMACY,
        locality=LOCALITY,
    )
    directory.fail_next_search()

    with pytest.raises(ResourceProviderUnavailableError):
        finder.find(query)

    assert finder.find(query).matches == (match,)


def test_resource_finder_rejects_wrong_provider_category() -> None:
    grocery = make_match("grocery", "Demo Grocery", ResourceCategory.GROCERY, "1.0")

    class BrokenDirectory:
        def search(self, query: ResourceSearchQuery) -> tuple[ResourceMatch, ...]:
            return (grocery,)

    finder = CommunityResourceFinder(clock=FakeClock(NOW), directory=BrokenDirectory())

    with pytest.raises(ResourceIntegrityError):
        finder.find(
            ResourceSearchQuery(
                category=ResourceCategory.PHARMACY,
                locality=LOCALITY,
            )
        )


def test_resource_finder_rejects_future_dated_provider_metadata() -> None:
    match = make_match("future", "Future Place", ResourceCategory.PHARMACY, "1.0")
    future_match = replace(
        match,
        resource=replace(
            match.resource,
            source_updated_at=NOW + timedelta(seconds=1),
        ),
    )
    finder = CommunityResourceFinder(
        clock=FakeClock(NOW),
        directory=InMemoryResourceDirectory((future_match,)),
    )

    with pytest.raises(ResourceIntegrityError):
        finder.find(
            ResourceSearchQuery(
                category=ResourceCategory.PHARMACY,
                locality=LOCALITY,
            )
        )


@pytest.mark.parametrize("maximum", [0, 6, True])
def test_resource_query_rejects_unsafe_result_caps(maximum: int) -> None:
    with pytest.raises(ValueError):
        ResourceSearchQuery(
            category=ResourceCategory.RESTAURANT,
            locality=LOCALITY,
            max_results=maximum,
        )


def test_resource_records_require_single_line_coarse_location() -> None:
    with pytest.raises(ResourceDomainError):
        Locality("Columbus\n100 Private Home Street")


def test_resource_match_requires_finite_non_negative_distance() -> None:
    resource = make_match(
        "restaurant",
        "Demo Restaurant",
        ResourceCategory.RESTAURANT,
        "1.0",
    ).resource

    with pytest.raises(ValueError):
        ResourceMatch(resource=resource, distance_miles=Decimal("NaN"))
    with pytest.raises(ValueError):
        ResourceMatch(resource=resource, distance_miles=Decimal("-0.1"))
