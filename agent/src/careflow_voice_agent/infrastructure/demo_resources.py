"""Shared synthetic resource fixtures for local CareFlow demonstrations."""

from datetime import UTC, datetime
from decimal import Decimal

from careflow_voice_agent.application.resources import (
    Clock,
    CommunityResourceFinder,
    ResourceMatch,
)
from careflow_voice_agent.domain.resources import (
    CommunityResource,
    Locality,
    ResourceCategory,
    ResourceId,
)
from careflow_voice_agent.infrastructure.memory_resources import (
    InMemoryResourceDirectory,
)


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


def build_demo_resource_finder(*, clock: Clock | None = None) -> CommunityResourceFinder:
    checked_at = datetime(2026, 7, 19, 12, 0, tzinfo=UTC)
    locality = Locality("Columbus, OH")
    directory = InMemoryResourceDirectory(
        (
            ResourceMatch(
                resource=CommunityResource(
                    id=ResourceId("resource-pharmacy-1"),
                    name="Maple Demo Pharmacy",
                    category=ResourceCategory.PHARMACY,
                    locality=locality,
                    address="100 Demo Lane, Columbus, OH",
                    source_name="CareFlow synthetic directory",
                    source_reference="synthetic://resource-pharmacy-1",
                    source_updated_at=checked_at,
                ),
                distance_miles=Decimal("0.8"),
            ),
            ResourceMatch(
                resource=CommunityResource(
                    id=ResourceId("resource-grocery-1"),
                    name="Oak Demo Market",
                    category=ResourceCategory.GROCERY,
                    locality=locality,
                    address="200 Example Avenue, Columbus, OH",
                    source_name="CareFlow synthetic directory",
                    source_reference="synthetic://resource-grocery-1",
                    source_updated_at=checked_at,
                ),
                distance_miles=Decimal("1.1"),
            ),
            ResourceMatch(
                resource=CommunityResource(
                    id=ResourceId("resource-restaurant-1"),
                    name="River Demo Kitchen",
                    category=ResourceCategory.RESTAURANT,
                    locality=locality,
                    address="300 Sample Street, Columbus, OH",
                    source_name="CareFlow synthetic directory",
                    source_reference="synthetic://resource-restaurant-1",
                    source_updated_at=checked_at,
                ),
                distance_miles=Decimal("1.4"),
            ),
            ResourceMatch(
                resource=CommunityResource(
                    id=ResourceId("resource-community-1"),
                    name="North Demo Community Center",
                    category=ResourceCategory.COMMUNITY_SERVICE,
                    locality=locality,
                    address="400 Practice Road, Columbus, OH",
                    source_name="CareFlow synthetic directory",
                    source_reference="synthetic://resource-community-1",
                    source_updated_at=checked_at,
                ),
                distance_miles=Decimal("1.7"),
            ),
        )
    )
    return CommunityResourceFinder(clock=clock or SystemClock(), directory=directory)
