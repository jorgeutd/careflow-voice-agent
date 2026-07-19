"""Provider-independent appointment entities and deterministic transition rules."""

from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class AppointmentDomainError(ValueError):
    """Base error for invalid appointment-domain input or state."""


class InvalidIdentifierError(AppointmentDomainError):
    """Raised when a strong identifier is empty or malformed."""


class InvalidDateTimeError(AppointmentDomainError):
    """Raised when a datetime does not identify a valid instant."""


class AmbiguousLocalTimeError(InvalidDateTimeError):
    """Raised when a repeated local time lacks an explicit UTC offset."""


class NonexistentLocalTimeError(InvalidDateTimeError):
    """Raised when a local time falls inside a daylight-saving gap."""


class InvalidTransitionError(AppointmentDomainError):
    """Raised when an appointment or workflow transition is not legal."""


class DomainInvariantError(AppointmentDomainError):
    """Raised when related domain values violate an entity invariant."""


@dataclass(frozen=True, slots=True)
class _Identifier:
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise InvalidIdentifierError("identifier must be a non-empty string")
        if self.value != self.value.strip():
            raise InvalidIdentifierError("identifier must not contain surrounding whitespace")
        if len(self.value) > 128:
            raise InvalidIdentifierError("identifier must not exceed 128 characters")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class FacilityId(_Identifier):
    """Strong identifier for a synthetic facility."""


@dataclass(frozen=True, slots=True)
class ServiceId(_Identifier):
    """Strong identifier for a synthetic service."""


@dataclass(frozen=True, slots=True)
class StaffId(_Identifier):
    """Strong identifier for a synthetic staff member."""


@dataclass(frozen=True, slots=True)
class SlotId(_Identifier):
    """Strong identifier for a bookable time slot."""


@dataclass(frozen=True, slots=True)
class AppointmentId(_Identifier):
    """Strong identifier for an appointment."""


@dataclass(frozen=True, slots=True)
class SubjectId(_Identifier):
    """Caller-scoped synthetic authorization subject."""


@dataclass(frozen=True, slots=True)
class PendingActionId(_Identifier):
    """Strong identifier for a pending mutation proposal."""


def require_aware(value: datetime, field_name: str) -> None:
    """Reject naive datetimes at domain boundaries."""

    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise InvalidDateTimeError(f"{field_name} must be timezone-aware")


def resolve_local_datetime(
    local_time: datetime,
    timezone_name: str,
    *,
    utc_offset: timedelta | None = None,
) -> datetime:
    """Resolve a wall time in an IANA zone, rejecting DST gaps and ambiguity.

    A repeated wall time must include the intended UTC offset. This is clearer
    at external boundaries than exposing Python's ``fold`` implementation
    detail.
    """

    if not isinstance(local_time, datetime):
        raise InvalidDateTimeError("local_time must be a datetime")
    if local_time.tzinfo is not None and local_time.utcoffset() is not None:
        raise InvalidDateTimeError("local_time must be naive before zone resolution")

    try:
        zone = ZoneInfo(timezone_name)
    except (TypeError, ZoneInfoNotFoundError) as error:
        raise InvalidDateTimeError("timezone_name must identify an installed IANA zone") from error

    candidates_by_offset: dict[timedelta, datetime] = {}
    for fold in (0, 1):
        candidate = local_time.replace(tzinfo=zone, fold=fold)
        candidate_offset = candidate.utcoffset()
        if candidate_offset is None:
            continue
        round_trip = candidate.astimezone(UTC).astimezone(zone).replace(tzinfo=None)
        if round_trip == local_time:
            candidates_by_offset[candidate_offset] = candidate

    if not candidates_by_offset:
        raise NonexistentLocalTimeError("local_time does not exist in the facility timezone")

    if utc_offset is not None:
        selected = candidates_by_offset.get(utc_offset)
        if selected is None:
            raise InvalidDateTimeError("utc_offset does not match the facility timezone")
        return selected

    if len(candidates_by_offset) > 1:
        raise AmbiguousLocalTimeError("ambiguous local_time requires an explicit utc_offset")

    return next(iter(candidates_by_offset.values()))


@dataclass(frozen=True, slots=True)
class TimeRange:
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        require_aware(self.start, "start")
        require_aware(self.end, "end")
        if self.end.astimezone(UTC) <= self.start.astimezone(UTC):
            raise InvalidDateTimeError("end must be after start")

    @property
    def duration(self) -> timedelta:
        return self.end.astimezone(UTC) - self.start.astimezone(UTC)


def _require_name(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise DomainInvariantError(f"{field_name} must be a non-empty string")
    if value != value.strip():
        raise DomainInvariantError(f"{field_name} must not contain surrounding whitespace")
    if len(value) > 160:
        raise DomainInvariantError(f"{field_name} must not exceed 160 characters")


@dataclass(frozen=True, slots=True)
class Facility:
    id: FacilityId
    name: str
    timezone_name: str

    def __post_init__(self) -> None:
        if not isinstance(self.id, FacilityId):
            raise DomainInvariantError("facility id must be a FacilityId")
        _require_name(self.name, "facility name")
        try:
            ZoneInfo(self.timezone_name)
        except (TypeError, ZoneInfoNotFoundError) as error:
            raise DomainInvariantError(
                "facility timezone must be an installed IANA zone"
            ) from error


@dataclass(frozen=True, slots=True)
class Service:
    id: ServiceId
    facility_id: FacilityId
    name: str
    duration: timedelta

    def __post_init__(self) -> None:
        if not isinstance(self.id, ServiceId):
            raise DomainInvariantError("service id must be a ServiceId")
        if not isinstance(self.facility_id, FacilityId):
            raise DomainInvariantError("service facility_id must be a FacilityId")
        _require_name(self.name, "service name")
        if not isinstance(self.duration, timedelta) or self.duration <= timedelta(0):
            raise DomainInvariantError("service duration must be positive")


@dataclass(frozen=True, slots=True)
class Staff:
    id: StaffId
    facility_id: FacilityId
    name: str
    service_ids: frozenset[ServiceId]

    def __post_init__(self) -> None:
        if not isinstance(self.id, StaffId):
            raise DomainInvariantError("staff id must be a StaffId")
        if not isinstance(self.facility_id, FacilityId):
            raise DomainInvariantError("staff facility_id must be a FacilityId")
        _require_name(self.name, "staff name")
        if not self.service_ids or any(
            not isinstance(service_id, ServiceId) for service_id in self.service_ids
        ):
            raise DomainInvariantError("staff service_ids must contain ServiceId values")


@dataclass(frozen=True, slots=True)
class Slot:
    id: SlotId
    facility_id: FacilityId
    service_id: ServiceId
    staff_id: StaffId
    period: TimeRange
    is_bookable: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.id, SlotId):
            raise DomainInvariantError("slot id must be a SlotId")
        if not isinstance(self.facility_id, FacilityId):
            raise DomainInvariantError("slot facility_id must be a FacilityId")
        if not isinstance(self.service_id, ServiceId):
            raise DomainInvariantError("slot service_id must be a ServiceId")
        if not isinstance(self.staff_id, StaffId):
            raise DomainInvariantError("slot staff_id must be a StaffId")
        if not isinstance(self.period, TimeRange):
            raise DomainInvariantError("slot period must be a TimeRange")
        if not isinstance(self.is_bookable, bool):
            raise DomainInvariantError("slot is_bookable must be a bool")


class AppointmentStatus(StrEnum):
    SCHEDULED = "scheduled"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class MutationKind(StrEnum):
    SCHEDULE = "schedule"
    RESCHEDULE = "reschedule"
    CONFIRM_APPOINTMENT = "confirm_appointment"
    CANCEL = "cancel"


class WorkflowState(StrEnum):
    READY = "ready"
    APPOINTMENT_SELECTED = "appointment_selected"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class Appointment:
    id: AppointmentId
    subject_id: SubjectId
    facility_id: FacilityId
    service_id: ServiceId
    staff_id: StaffId
    slot_id: SlotId
    period: TimeRange
    status: AppointmentStatus
    transportation_requested: bool
    accessibility_requests: tuple[str, ...]
    version: int
    created_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        expected_types = (
            (self.id, AppointmentId, "id"),
            (self.subject_id, SubjectId, "subject_id"),
            (self.facility_id, FacilityId, "facility_id"),
            (self.service_id, ServiceId, "service_id"),
            (self.staff_id, StaffId, "staff_id"),
            (self.slot_id, SlotId, "slot_id"),
        )
        for value, expected_type, field_name in expected_types:
            if not isinstance(value, expected_type):
                raise DomainInvariantError(
                    f"appointment {field_name} must be a {expected_type.__name__}"
                )
        if not isinstance(self.period, TimeRange):
            raise DomainInvariantError("appointment period must be a TimeRange")
        if not isinstance(self.status, AppointmentStatus):
            raise DomainInvariantError("appointment status must be an AppointmentStatus")
        if not isinstance(self.transportation_requested, bool):
            raise DomainInvariantError("transportation_requested must be a bool")
        if not isinstance(self.accessibility_requests, tuple):
            raise DomainInvariantError("accessibility_requests must be a tuple")
        for request in self.accessibility_requests:
            _require_name(request, "accessibility request")
        if not isinstance(self.version, int) or isinstance(self.version, bool) or self.version < 1:
            raise DomainInvariantError("appointment version must be a positive integer")
        require_aware(self.created_at, "created_at")
        require_aware(self.updated_at, "updated_at")
        if self.updated_at.astimezone(UTC) < self.created_at.astimezone(UTC):
            raise DomainInvariantError("updated_at must not precede created_at")


def proposal_workflow_state(action: MutationKind, state: WorkflowState) -> WorkflowState:
    """Validate and advance a workflow into its confirmation gate."""

    required_state = (
        WorkflowState.READY
        if action is MutationKind.SCHEDULE
        else WorkflowState.APPOINTMENT_SELECTED
    )
    if state is not required_state:
        raise InvalidTransitionError(
            f"{action.value} proposal requires workflow state {required_state.value}"
        )
    return WorkflowState.AWAITING_CONFIRMATION


def completed_workflow_state(state: WorkflowState) -> WorkflowState:
    """Validate and advance a confirmed mutation to completion."""

    if state is not WorkflowState.AWAITING_CONFIRMATION:
        raise InvalidTransitionError("mutation requires workflow state awaiting_confirmation")
    return WorkflowState.COMPLETED


def transition_appointment(
    appointment: Appointment,
    action: MutationKind,
    *,
    now: datetime,
    new_slot: Slot | None = None,
) -> Appointment:
    """Return the next immutable appointment state for a legal mutation."""

    require_aware(now, "now")

    if action is MutationKind.SCHEDULE:
        raise InvalidTransitionError("schedule creates an appointment; it cannot transition one")
    if appointment.status is AppointmentStatus.CANCELLED:
        raise InvalidTransitionError("cancelled appointments cannot transition")

    if action is MutationKind.CONFIRM_APPOINTMENT:
        if appointment.status is not AppointmentStatus.SCHEDULED:
            raise InvalidTransitionError("only scheduled appointments can be confirmed")
        return replace(
            appointment,
            status=AppointmentStatus.CONFIRMED,
            version=appointment.version + 1,
            updated_at=now,
        )

    if action is MutationKind.CANCEL:
        return replace(
            appointment,
            status=AppointmentStatus.CANCELLED,
            version=appointment.version + 1,
            updated_at=now,
        )

    if action is MutationKind.RESCHEDULE:
        if new_slot is None:
            raise InvalidTransitionError("reschedule requires a new slot")
        if new_slot.id == appointment.slot_id:
            raise InvalidTransitionError("reschedule requires a different slot")
        return replace(
            appointment,
            facility_id=new_slot.facility_id,
            service_id=new_slot.service_id,
            staff_id=new_slot.staff_id,
            slot_id=new_slot.id,
            period=new_slot.period,
            status=AppointmentStatus.SCHEDULED,
            version=appointment.version + 1,
            updated_at=now,
        )

    raise InvalidTransitionError(f"unsupported mutation action: {action}")
