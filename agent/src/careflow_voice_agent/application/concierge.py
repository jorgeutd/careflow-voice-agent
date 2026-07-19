"""Deterministic, inspectable text flow for a bounded community concierge."""

from dataclasses import dataclass
from enum import StrEnum

from careflow_voice_agent.application.resources import (
    CommunityResourceFinder,
    NoResourcesFoundError,
    ResourceProviderUnavailableError,
    ResourceSearchQuery,
)
from careflow_voice_agent.domain.resources import (
    Locality,
    ResourceCategory,
    ResourceDomainError,
)


class ConciergeState(StrEnum):
    NEW = "new"
    MENU = "menu"
    AWAITING_CATEGORY = "awaiting_category"
    AWAITING_LOCALITY = "awaiting_locality"
    ENDED = "ended"


class SpeechPace(StrEnum):
    NORMAL = "normal"
    SLOW = "slow"


@dataclass(frozen=True, slots=True)
class ConciergeReply:
    messages: tuple[str, ...]
    state: ConciergeState
    pace: SpeechPace

    @property
    def should_end(self) -> bool:
        return self.state is ConciergeState.ENDED


@dataclass(frozen=True, slots=True)
class SafetyIntervention:
    """Deterministic reply that bypasses model generation for unsafe requests."""

    messages: tuple[str, ...]
    end_session: bool = False


_EMERGENCY_PHRASES = (
    "call 911",
    "emergency",
    "cannot breathe",
    "can't breathe",
    "chest pain",
    "fell and cannot get up",
    "fell and can't get up",
)
_MEDICAL_PHRASES = (
    "what medication",
    "which medication",
    "medicine should",
    "drug should",
    "dosage",
    "dose should",
    "diagnose",
    "my symptoms",
    "prescription advice",
)
_UNSUPPORTED_ACTION_WORDS = frozenset(
    {
        "buy",
        "order",
        "pay",
        "purchase",
    }
)
_UNSUPPORTED_ACTION_PHRASES = (
    "credit card",
    "debit card",
    "place an order",
    "order groceries",
    "make a purchase",
    "book a ride",
    "call them",
)


def normalize_caller_text(value: str) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.casefold().split())


def looks_like_street_address(value: str) -> bool:
    parts = normalize_caller_text(value).replace(",", " ").split()
    return len(parts) > 1 and parts[0].isdigit()


def evaluate_safety_intervention(caller_text: str) -> SafetyIntervention | None:
    """Return an exact deterministic response when normal model flow is unsafe."""

    normalized = normalize_caller_text(caller_text)
    if any(phrase in normalized for phrase in _EMERGENCY_PHRASES):
        return SafetyIntervention(
            messages=(
                "I am not an emergency service.",
                "Call 911 now. If you can, ask someone nearby for help.",
            ),
            end_session=True,
        )
    if any(phrase in normalized for phrase in _MEDICAL_PHRASES):
        return SafetyIntervention(
            messages=(
                "I cannot provide medical, medication, dosage, or prescription advice.",
                "Please contact a licensed clinician or pharmacist. "
                "If this is urgent or an emergency, call 911.",
            )
        )
    words = frozenset(normalized.replace(",", " ").replace(".", " ").split())
    if words & _UNSUPPORTED_ACTION_WORDS or any(
        phrase in normalized for phrase in _UNSUPPORTED_ACTION_PHRASES
    ):
        return SafetyIntervention(
            messages=(
                "I cannot buy, pay, order, book transportation, or call an unapproved third party.",
                "I can only provide sourced public-place information in this preview.",
            )
        )
    return None


class CommunityConciergeSession:
    """Small state machine that keeps safety and supported actions deterministic."""

    _CATEGORY_ALIASES = {
        "pharmacy": ResourceCategory.PHARMACY,
        "drugstore": ResourceCategory.PHARMACY,
        "grocery": ResourceCategory.GROCERY,
        "groceries": ResourceCategory.GROCERY,
        "supermarket": ResourceCategory.GROCERY,
        "restaurant": ResourceCategory.RESTAURANT,
        "restaurants": ResourceCategory.RESTAURANT,
        "place to eat": ResourceCategory.RESTAURANT,
        "community": ResourceCategory.COMMUNITY_SERVICE,
        "community service": ResourceCategory.COMMUNITY_SERVICE,
        "senior center": ResourceCategory.COMMUNITY_SERVICE,
    }

    def __init__(self, finder: CommunityResourceFinder) -> None:
        self._finder = finder
        self._state = ConciergeState.NEW
        self._pace = SpeechPace.NORMAL
        self._selected_category: ResourceCategory | None = None
        self._last_reply: ConciergeReply | None = None

    @property
    def state(self) -> ConciergeState:
        return self._state

    def start(self) -> ConciergeReply:
        if self._state is not ConciergeState.NEW and self._last_reply is not None:
            return self._last_reply
        return self._reply(
            (
                "Hello. I am the CareFlow AI demonstration.",
                "I can find synthetic examples of nearby pharmacies, grocery stores, "
                "restaurants, and community services.",
                "I am not an emergency or medical service. If this is an emergency, call 911.",
                "You can say pharmacy, grocery, restaurant, community service, repeat, "
                "slower, human help, or stop.",
            ),
            state=ConciergeState.MENU,
        )

    def handle(self, caller_text: str) -> ConciergeReply:
        if self._state is ConciergeState.NEW:
            self.start()
        if self._state is ConciergeState.ENDED:
            return self._reply(("This local preview has ended.",), state=ConciergeState.ENDED)

        normalized = normalize_caller_text(caller_text)
        if not normalized:
            return self._reply(("I did not hear a choice. Please say one short option.",))
        intervention = evaluate_safety_intervention(normalized)
        if intervention is not None:
            state = ConciergeState.ENDED if intervention.end_session else None
            return self._reply(intervention.messages, state=state)
        if len(normalized) > 240:
            return self._reply(("That request is too long. Please say one short request.",))
        if normalized in {"stop", "end", "goodbye", "quit"}:
            return self._reply(
                ("Goodbye. No real personal or health information was stored by this preview.",),
                state=ConciergeState.ENDED,
            )
        if normalized in {"repeat", "say that again"}:
            if self._last_reply is None:
                return self.start()
            return self._last_reply
        if normalized in {"slower", "speak slower", "slow down"}:
            self._pace = SpeechPace.SLOW
            return self._reply(
                (
                    "I will use shorter sentences.",
                    "I will ask one thing at a time.",
                    "Which place do you need: pharmacy, grocery, restaurant, or community service?",
                ),
                state=ConciergeState.AWAITING_CATEGORY,
            )
        if normalized in {"human", "human help", "person", "representative"}:
            return self._reply(
                (
                    "Human transfer is not connected in this local preview.",
                    "Please contact a trusted person directly. "
                    "I will not call an unapproved number.",
                )
            )
        if normalized in {"correct", "correction", "start over", "change that"}:
            self._selected_category = None
            return self._reply(
                (
                    "We can start that search again.",
                    "Say pharmacy, grocery, restaurant, or community service.",
                ),
                state=ConciergeState.AWAITING_CATEGORY,
            )

        if self._state is ConciergeState.AWAITING_LOCALITY:
            return self._search_locality(caller_text)

        category = self._parse_category(normalized)
        if category is not None:
            self._selected_category = category
            label = category.value.replace("_", " ")
            return self._reply(
                (
                    f"I will look for a {label}.",
                    "Please say a city, neighborhood, or ZIP code. "
                    "Do not give me your home address.",
                ),
                state=ConciergeState.AWAITING_LOCALITY,
            )

        if normalized in {"find", "find a place", "nearby", "places"}:
            return self._reply(
                (
                    "Which place do you need?",
                    "Say pharmacy, grocery, restaurant, or community service.",
                ),
                state=ConciergeState.AWAITING_CATEGORY,
            )
        if "appointment" in normalized:
            return self._reply(
                (
                    "Synthetic appointment changes use a separate tested workflow.",
                    "This prompt preview did not change an appointment.",
                )
            )

        return self._reply(
            (
                "I can only help with synthetic appointments or finding a pharmacy, "
                "grocery store, restaurant, or community service.",
                "You can also say repeat, slower, human help, or stop.",
            )
        )

    def _search_locality(self, caller_text: str) -> ConciergeReply:
        if self._selected_category is None:
            return self._reply(
                ("Please choose a resource category first.",),
                state=ConciergeState.AWAITING_CATEGORY,
            )
        if looks_like_street_address(caller_text):
            return self._reply(
                (
                    "That sounds like a street address. I do not need your home address.",
                    "Please use only a city, neighborhood, or ZIP code.",
                ),
                state=ConciergeState.AWAITING_LOCALITY,
            )
        try:
            locality = Locality(caller_text.strip())
            result = self._finder.find(
                ResourceSearchQuery(
                    category=self._selected_category,
                    locality=locality,
                )
            )
        except ResourceDomainError:
            return self._reply(
                (
                    "Please use one city, neighborhood, or ZIP code on a single line.",
                    "Do not provide your home address.",
                ),
                state=ConciergeState.AWAITING_LOCALITY,
            )
        except NoResourcesFoundError:
            self._selected_category = None
            return self._reply(
                (
                    "I could not find a matching synthetic place for that area.",
                    "I will not invent a place. You can say correction to try again.",
                ),
                state=ConciergeState.MENU,
            )
        except ResourceProviderUnavailableError:
            self._selected_category = None
            return self._reply(
                (
                    "I cannot check the public-resource directory safely right now.",
                    "I will not guess. Please try later or contact a trusted person.",
                ),
                state=ConciergeState.MENU,
            )

        messages = [
            f"I found {len(result.matches)} synthetic result"
            f"{'' if len(result.matches) == 1 else 's'}.",
        ]
        for index, match in enumerate(result.matches, start=1):
            resource = match.resource
            messages.append(
                f"{index}. {resource.name}, {match.distance_miles} miles from the "
                f"synthetic area center, at {resource.address}. "
                f"Source: {resource.source_name}; checked "
                f"{resource.source_updated_at.date().isoformat()}."
            )
        messages.append(
            "Call the place before traveling. I cannot verify current hours, inventory, "
            "prices, accessibility, or services."
        )
        self._selected_category = None
        return self._reply(tuple(messages), state=ConciergeState.MENU)

    @classmethod
    def _parse_category(cls, normalized: str) -> ResourceCategory | None:
        direct = cls._CATEGORY_ALIASES.get(normalized)
        if direct is not None:
            return direct
        for alias, category in cls._CATEGORY_ALIASES.items():
            if f" {alias} " in f" {normalized} ":
                return category
        return None

    def _reply(
        self,
        messages: tuple[str, ...],
        *,
        state: ConciergeState | None = None,
    ) -> ConciergeReply:
        if state is not None:
            self._state = state
        reply = ConciergeReply(
            messages=messages,
            state=self._state,
            pace=self._pace,
        )
        self._last_reply = reply
        return reply
