"""Deterministic appointment commands, ports, confirmation, and orchestration."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Protocol

from careflow_voice_agent.domain.appointments import (
    Appointment,
    AppointmentId,
    AppointmentStatus,
    Facility,
    FacilityId,
    MutationKind,
    PendingActionId,
    Service,
    ServiceId,
    Slot,
    SlotId,
    Staff,
    StaffId,
    SubjectId,
    WorkflowState,
    completed_workflow_state,
    proposal_workflow_state,
    require_aware,
    transition_appointment,
)


class AppointmentApplicationError(RuntimeError):
    """Base error for appointment application use cases."""


class CatalogNotFoundError(AppointmentApplicationError):
    """Raised when a requested synthetic catalog object does not exist."""


class CatalogIntegrityError(AppointmentApplicationError):
    """Raised when related synthetic catalog objects are inconsistent."""


class AppointmentNotFoundError(AppointmentApplicationError):
    """Raised for both missing and unauthorized appointment lookups."""


class SlotUnavailableError(AppointmentApplicationError):
    """Raised when a slot cannot be proposed or committed."""


class ConfirmationRequiredError(AppointmentApplicationError):
    """Raised when explicit caller confirmation is absent or rejected."""


class ConfirmationMismatchError(AppointmentApplicationError):
    """Raised when confirmation is not bound to the exact pending action."""


class ConfirmationExpiredError(AppointmentApplicationError):
    """Raised when a pending action or confirmation has expired."""


class ConfirmationReplayError(AppointmentApplicationError):
    """Raised when a consumed confirmation is used for another request."""


class StaleConfirmationError(AppointmentApplicationError):
    """Raised when appointment state changed after the caller's proposal."""


class IdempotencyConflictError(AppointmentApplicationError):
    """Raised when one idempotency key is reused for another payload."""


class OperationCancelledError(AppointmentApplicationError):
    """Raised when persistence cancellation prevents a mutation."""


@dataclass(frozen=True, slots=True)
class IdempotencyKey:
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise ValueError("idempotency key must be a non-empty string")
        if self.value != self.value.strip():
            raise ValueError("idempotency key must not contain surrounding whitespace")
        if len(self.value) > 128:
            raise ValueError("idempotency key must not exceed 128 characters")


def _require_subject(subject_id: SubjectId) -> None:
    if not isinstance(subject_id, SubjectId):
        raise TypeError("subject_id must be a SubjectId")


@dataclass(frozen=True, slots=True)
class ScheduleAppointmentCommand:
    subject_id: SubjectId
    slot_id: SlotId
    transportation_requested: bool = False
    accessibility_requests: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _require_subject(self.subject_id)
        if not isinstance(self.slot_id, SlotId):
            raise TypeError("slot_id must be a SlotId")
        if not isinstance(self.transportation_requested, bool):
            raise TypeError("transportation_requested must be a bool")
        if not isinstance(self.accessibility_requests, tuple):
            raise TypeError("accessibility_requests must be a tuple")
        if len(set(self.accessibility_requests)) != len(self.accessibility_requests):
            raise ValueError("accessibility_requests must not contain duplicates")
        for request in self.accessibility_requests:
            if not isinstance(request, str) or not request.strip():
                raise ValueError("accessibility request must be a non-empty string")
            if request != request.strip() or len(request) > 160:
                raise ValueError("accessibility request must be trimmed and at most 160 characters")


@dataclass(frozen=True, slots=True)
class RescheduleAppointmentCommand:
    subject_id: SubjectId
    appointment_id: AppointmentId
    slot_id: SlotId

    def __post_init__(self) -> None:
        _require_subject(self.subject_id)
        if not isinstance(self.appointment_id, AppointmentId):
            raise TypeError("appointment_id must be an AppointmentId")
        if not isinstance(self.slot_id, SlotId):
            raise TypeError("slot_id must be a SlotId")


@dataclass(frozen=True, slots=True)
class ConfirmAppointmentCommand:
    subject_id: SubjectId
    appointment_id: AppointmentId

    def __post_init__(self) -> None:
        _require_subject(self.subject_id)
        if not isinstance(self.appointment_id, AppointmentId):
            raise TypeError("appointment_id must be an AppointmentId")


@dataclass(frozen=True, slots=True)
class CancelAppointmentCommand:
    subject_id: SubjectId
    appointment_id: AppointmentId

    def __post_init__(self) -> None:
        _require_subject(self.subject_id)
        if not isinstance(self.appointment_id, AppointmentId):
            raise TypeError("appointment_id must be an AppointmentId")


type AppointmentCommand = (
    ScheduleAppointmentCommand
    | RescheduleAppointmentCommand
    | ConfirmAppointmentCommand
    | CancelAppointmentCommand
)


class ConfirmationDecision(StrEnum):
    CONFIRM = "confirm"
    REJECT = "reject"


@dataclass(frozen=True, slots=True)
class PendingAction:
    id: PendingActionId
    action: MutationKind
    subject_id: SubjectId
    appointment_id: AppointmentId
    command_fingerprint: str
    confirmation_fingerprint: str
    summary: str
    expected_appointment_version: int | None
    workflow_version: int
    issued_at: datetime
    expires_at: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.id, PendingActionId):
            raise TypeError("pending action id must be a PendingActionId")
        if not isinstance(self.action, MutationKind):
            raise TypeError("pending action action must be a MutationKind")
        _require_subject(self.subject_id)
        if not isinstance(self.appointment_id, AppointmentId):
            raise TypeError("pending action appointment_id must be an AppointmentId")
        _require_sha256(self.command_fingerprint, "command_fingerprint")
        _require_sha256(self.confirmation_fingerprint, "confirmation_fingerprint")
        if not isinstance(self.summary, str) or not self.summary.strip():
            raise ValueError("pending action summary must be non-empty")
        if self.expected_appointment_version is not None and (
            not isinstance(self.expected_appointment_version, int)
            or isinstance(self.expected_appointment_version, bool)
            or self.expected_appointment_version < 1
        ):
            raise ValueError("expected appointment version must be positive")
        _require_positive_version(self.workflow_version)
        require_aware(self.issued_at, "issued_at")
        require_aware(self.expires_at, "expires_at")
        if self.expires_at <= self.issued_at:
            raise ValueError("pending action expiry must follow issue time")


@dataclass(frozen=True, slots=True)
class ExplicitConfirmation:
    pending_action_id: PendingActionId
    confirmation_fingerprint: str
    workflow_version: int
    confirmed_at: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.pending_action_id, PendingActionId):
            raise TypeError("confirmation pending_action_id must be a PendingActionId")
        _require_sha256(self.confirmation_fingerprint, "confirmation_fingerprint")
        _require_positive_version(self.workflow_version)
        require_aware(self.confirmed_at, "confirmed_at")


@dataclass(frozen=True, slots=True)
class AppointmentRecap:
    action: MutationKind
    appointment_id: AppointmentId
    status: AppointmentStatus
    facility_name: str
    service_name: str
    staff_name: str
    starts_at: datetime
    ends_at: datetime
    transportation_requested: bool
    accessibility_requests: tuple[str, ...]
    text: str


@dataclass(frozen=True, slots=True)
class MutationResult:
    appointment: Appointment
    recap: AppointmentRecap
    workflow_state: WorkflowState


@dataclass(frozen=True, slots=True)
class AppointmentCommit:
    action: MutationKind
    appointment: Appointment
    expected_appointment_version: int | None
    idempotency_key: IdempotencyKey
    request_fingerprint: str
    pending_action_id: PendingActionId


class Clock(Protocol):
    def now(self) -> datetime:
        """Return the current timezone-aware instant."""


class IdentifierGenerator(Protocol):
    def next_value(self, namespace: str) -> str:
        """Return a unique deterministic value within the namespace."""


class AvailabilityRepository(Protocol):
    def get_facility(self, facility_id: FacilityId) -> Facility | None:
        """Return a facility without consulting a provider SDK."""

    def get_service(self, service_id: ServiceId) -> Service | None:
        """Return a service without consulting a provider SDK."""

    def get_staff(self, staff_id: StaffId) -> Staff | None:
        """Return a staff member without consulting a provider SDK."""

    def get_slot(self, slot_id: SlotId) -> Slot | None:
        """Return a slot, including blocked slots."""

    def is_slot_available(self, slot_id: SlotId) -> bool:
        """Return whether a slot can currently accept an appointment."""


class AppointmentRepository(Protocol):
    def get_for_subject(
        self,
        appointment_id: AppointmentId,
        subject_id: SubjectId,
    ) -> Appointment | None:
        """Return an appointment only when the subject is authorized."""

    def get_idempotent_result(
        self,
        idempotency_key: IdempotencyKey,
        request_fingerprint: str,
    ) -> Appointment | None:
        """Return the prior result or raise when a key has another payload."""

    def is_confirmation_consumed(self, pending_action_id: PendingActionId) -> bool:
        """Return whether a pending action already authorized a successful write."""

    def commit(self, mutation: AppointmentCommit) -> Appointment:
        """Atomically enforce idempotency, confirmation, version, and slot rules."""


def _require_sha256(value: str, field_name: str) -> None:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise ValueError(f"{field_name} must be a lowercase SHA-256 hex digest")


def _require_positive_version(value: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError("workflow_version must be a positive integer")


def _sha256(payload: object) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def command_action(command: AppointmentCommand) -> MutationKind:
    if isinstance(command, ScheduleAppointmentCommand):
        return MutationKind.SCHEDULE
    if isinstance(command, RescheduleAppointmentCommand):
        return MutationKind.RESCHEDULE
    if isinstance(command, ConfirmAppointmentCommand):
        return MutationKind.CONFIRM_APPOINTMENT
    if isinstance(command, CancelAppointmentCommand):
        return MutationKind.CANCEL
    raise TypeError("unsupported appointment command")


def command_fingerprint(command: AppointmentCommand) -> str:
    """Build a stable digest from every material command field."""

    if isinstance(command, ScheduleAppointmentCommand):
        payload: object = {
            "action": MutationKind.SCHEDULE.value,
            "subject_id": command.subject_id.value,
            "slot_id": command.slot_id.value,
            "transportation_requested": command.transportation_requested,
            "accessibility_requests": command.accessibility_requests,
        }
    elif isinstance(command, RescheduleAppointmentCommand):
        payload = {
            "action": MutationKind.RESCHEDULE.value,
            "subject_id": command.subject_id.value,
            "appointment_id": command.appointment_id.value,
            "slot_id": command.slot_id.value,
        }
    elif isinstance(command, ConfirmAppointmentCommand):
        payload = {
            "action": MutationKind.CONFIRM_APPOINTMENT.value,
            "subject_id": command.subject_id.value,
            "appointment_id": command.appointment_id.value,
        }
    elif isinstance(command, CancelAppointmentCommand):
        payload = {
            "action": MutationKind.CANCEL.value,
            "subject_id": command.subject_id.value,
            "appointment_id": command.appointment_id.value,
        }
    else:
        raise TypeError("unsupported appointment command")
    return _sha256(payload)


def _pending_fingerprint(
    *,
    pending_action_id: PendingActionId,
    action: MutationKind,
    subject_id: SubjectId,
    appointment_id: AppointmentId,
    command_digest: str,
    summary: str,
    expected_appointment_version: int | None,
    workflow_version: int,
    issued_at: datetime,
    expires_at: datetime,
) -> str:
    return _sha256(
        {
            "pending_action_id": pending_action_id.value,
            "action": action.value,
            "subject_id": subject_id.value,
            "appointment_id": appointment_id.value,
            "command_fingerprint": command_digest,
            "summary": summary,
            "expected_appointment_version": expected_appointment_version,
            "workflow_version": workflow_version,
            "issued_at": issued_at.isoformat(),
            "expires_at": expires_at.isoformat(),
        }
    )


class AppointmentWorkflow:
    """Provider-free use case service with an explicit confirmation gate."""

    def __init__(
        self,
        *,
        clock: Clock,
        identifiers: IdentifierGenerator,
        availability: AvailabilityRepository,
        appointments: AppointmentRepository,
        confirmation_ttl: timedelta = timedelta(minutes=2),
    ) -> None:
        if confirmation_ttl <= timedelta(0):
            raise ValueError("confirmation_ttl must be positive")
        self._clock = clock
        self._identifiers = identifiers
        self._availability = availability
        self._appointments = appointments
        self._confirmation_ttl = confirmation_ttl

    def get_appointment(
        self,
        appointment_id: AppointmentId,
        subject_id: SubjectId,
    ) -> Appointment:
        """Look up an appointment without revealing unauthorized records."""

        appointment = self._appointments.get_for_subject(appointment_id, subject_id)
        if appointment is None:
            raise AppointmentNotFoundError("appointment not found")
        return appointment

    def propose(
        self,
        command: AppointmentCommand,
        *,
        workflow_state: WorkflowState,
        workflow_version: int,
    ) -> PendingAction:
        """Validate a command and produce the exact summary a caller must approve."""

        _require_positive_version(workflow_version)
        action = command_action(command)
        proposal_workflow_state(action, workflow_state)
        now = self._clock.now()
        require_aware(now, "clock.now")

        expected_version: int | None
        if isinstance(command, ScheduleAppointmentCommand):
            slot = self._available_slot(command.slot_id)
            appointment_id = AppointmentId(self._identifiers.next_value("appointment"))
            expected_version = None
            summary = self._schedule_summary(command, slot)
        else:
            appointment = self.get_appointment(command.appointment_id, command.subject_id)
            appointment_id = appointment.id
            expected_version = appointment.version
            summary = self._existing_mutation_summary(command, appointment, now)

        pending_action_id = PendingActionId(self._identifiers.next_value("pending-action"))
        expires_at = now + self._confirmation_ttl
        command_digest = command_fingerprint(command)
        confirmation_digest = _pending_fingerprint(
            pending_action_id=pending_action_id,
            action=action,
            subject_id=command.subject_id,
            appointment_id=appointment_id,
            command_digest=command_digest,
            summary=summary,
            expected_appointment_version=expected_version,
            workflow_version=workflow_version,
            issued_at=now,
            expires_at=expires_at,
        )
        return PendingAction(
            id=pending_action_id,
            action=action,
            subject_id=command.subject_id,
            appointment_id=appointment_id,
            command_fingerprint=command_digest,
            confirmation_fingerprint=confirmation_digest,
            summary=summary,
            expected_appointment_version=expected_version,
            workflow_version=workflow_version,
            issued_at=now,
            expires_at=expires_at,
        )

    def record_confirmation(
        self,
        pending: PendingAction,
        decision: ConfirmationDecision,
    ) -> ExplicitConfirmation:
        """Record a trusted interpretation of the caller's explicit decision."""

        if not isinstance(pending, PendingAction):
            raise TypeError("pending must be a PendingAction")
        if decision is not ConfirmationDecision.CONFIRM:
            raise ConfirmationRequiredError("caller did not confirm the pending action")
        now = self._clock.now()
        require_aware(now, "clock.now")
        if now >= pending.expires_at:
            raise ConfirmationExpiredError("pending action expired before confirmation")
        return ExplicitConfirmation(
            pending_action_id=pending.id,
            confirmation_fingerprint=pending.confirmation_fingerprint,
            workflow_version=pending.workflow_version,
            confirmed_at=now,
        )

    def execute(
        self,
        command: AppointmentCommand,
        *,
        pending: PendingAction,
        confirmation: ExplicitConfirmation | None,
        idempotency_key: IdempotencyKey,
        workflow_state: WorkflowState,
        workflow_version: int,
    ) -> MutationResult:
        """Execute one confirmed mutation and recap only the persisted result."""

        completed_state = completed_workflow_state(workflow_state)
        _require_positive_version(workflow_version)
        action = command_action(command)
        request_digest = command_fingerprint(command)
        self._validate_pending(
            command=command,
            action=action,
            request_digest=request_digest,
            pending=pending,
            workflow_version=workflow_version,
        )
        self._validate_confirmation(pending, confirmation)

        prior = self._appointments.get_idempotent_result(idempotency_key, request_digest)
        if prior is not None:
            return self._result(action, prior, completed_state)
        if self._appointments.is_confirmation_consumed(pending.id):
            raise ConfirmationReplayError("confirmation has already been consumed")

        now = self._clock.now()
        require_aware(now, "clock.now")
        if now >= pending.expires_at:
            raise ConfirmationExpiredError("confirmation expired before mutation")
        if confirmation is None:
            raise ConfirmationRequiredError("explicit caller confirmation is required")
        if confirmation.confirmed_at < pending.issued_at or confirmation.confirmed_at > now:
            raise ConfirmationMismatchError("confirmation timestamp is outside the pending action")

        if isinstance(command, ScheduleAppointmentCommand):
            if pending.expected_appointment_version is not None:
                raise ConfirmationMismatchError(
                    "schedule proposal must not bind an existing version"
                )
            slot = self._available_slot(command.slot_id)
            if self._schedule_summary(command, slot) != pending.summary:
                raise StaleConfirmationError("schedule details changed after confirmation")
            appointment = Appointment(
                id=pending.appointment_id,
                subject_id=command.subject_id,
                facility_id=slot.facility_id,
                service_id=slot.service_id,
                staff_id=slot.staff_id,
                slot_id=slot.id,
                period=slot.period,
                status=AppointmentStatus.SCHEDULED,
                transportation_requested=command.transportation_requested,
                accessibility_requests=command.accessibility_requests,
                version=1,
                created_at=now,
                updated_at=now,
            )
        else:
            current = self.get_appointment(command.appointment_id, command.subject_id)
            if current.version != pending.expected_appointment_version:
                raise StaleConfirmationError("appointment changed after the pending action")
            if self._existing_mutation_summary(command, current, now) != pending.summary:
                raise StaleConfirmationError("appointment details changed after confirmation")
            new_slot = (
                self._available_slot(command.slot_id)
                if isinstance(command, RescheduleAppointmentCommand)
                else None
            )
            appointment = transition_appointment(current, action, now=now, new_slot=new_slot)

        persisted = self._appointments.commit(
            AppointmentCommit(
                action=action,
                appointment=appointment,
                expected_appointment_version=pending.expected_appointment_version,
                idempotency_key=idempotency_key,
                request_fingerprint=request_digest,
                pending_action_id=pending.id,
            )
        )
        return self._result(action, persisted, completed_state)

    def _validate_pending(
        self,
        *,
        command: AppointmentCommand,
        action: MutationKind,
        request_digest: str,
        pending: PendingAction,
        workflow_version: int,
    ) -> None:
        if not isinstance(pending, PendingAction):
            raise TypeError("pending must be a PendingAction")
        if (
            pending.action is not action
            or pending.subject_id != command.subject_id
            or pending.command_fingerprint != request_digest
            or pending.workflow_version != workflow_version
        ):
            raise ConfirmationMismatchError("command does not match the pending action")
        if (
            not isinstance(command, ScheduleAppointmentCommand)
            and pending.appointment_id != command.appointment_id
        ):
            raise ConfirmationMismatchError("appointment does not match the pending action")
        expected_confirmation_digest = _pending_fingerprint(
            pending_action_id=pending.id,
            action=pending.action,
            subject_id=pending.subject_id,
            appointment_id=pending.appointment_id,
            command_digest=pending.command_fingerprint,
            summary=pending.summary,
            expected_appointment_version=pending.expected_appointment_version,
            workflow_version=pending.workflow_version,
            issued_at=pending.issued_at,
            expires_at=pending.expires_at,
        )
        if pending.confirmation_fingerprint != expected_confirmation_digest:
            raise ConfirmationMismatchError("pending action fields were changed after proposal")

    @staticmethod
    def _validate_confirmation(
        pending: PendingAction,
        confirmation: ExplicitConfirmation | None,
    ) -> None:
        if confirmation is None:
            raise ConfirmationRequiredError("explicit caller confirmation is required")
        if (
            confirmation.pending_action_id != pending.id
            or confirmation.confirmation_fingerprint != pending.confirmation_fingerprint
            or confirmation.workflow_version != pending.workflow_version
        ):
            raise ConfirmationMismatchError("confirmation does not match the pending action")

    def _available_slot(self, slot_id: SlotId) -> Slot:
        slot = self._availability.get_slot(slot_id)
        if slot is None:
            raise CatalogNotFoundError("slot not found")
        self._slot_context(slot)
        if not slot.is_bookable or not self._availability.is_slot_available(slot.id):
            raise SlotUnavailableError("slot is unavailable")
        return slot

    def _slot_context(self, slot: Slot) -> tuple[Facility, Service, Staff]:
        facility = self._availability.get_facility(slot.facility_id)
        service = self._availability.get_service(slot.service_id)
        staff = self._availability.get_staff(slot.staff_id)
        if facility is None or service is None or staff is None:
            raise CatalogIntegrityError("slot references missing catalog data")
        if (
            service.facility_id != facility.id
            or staff.facility_id != facility.id
            or service.id not in staff.service_ids
            or slot.period.duration != service.duration
        ):
            raise CatalogIntegrityError("slot references inconsistent catalog data")
        return facility, service, staff

    def _schedule_summary(self, command: ScheduleAppointmentCommand, slot: Slot) -> str:
        facility, service, staff = self._slot_context(slot)
        accessibility = (
            ", ".join(command.accessibility_requests) if command.accessibility_requests else "none"
        )
        transportation = "requested" if command.transportation_requested else "not requested"
        return (
            f"Schedule {service.name} at {facility.name} with {staff.name} "
            f"from {slot.period.start.isoformat()} to {slot.period.end.isoformat()}; "
            f"transportation {transportation}; accessibility: {accessibility}."
        )

    def _existing_mutation_summary(
        self,
        command: RescheduleAppointmentCommand
        | ConfirmAppointmentCommand
        | CancelAppointmentCommand,
        appointment: Appointment,
        now: datetime,
    ) -> str:
        if isinstance(command, RescheduleAppointmentCommand):
            new_slot = self._available_slot(command.slot_id)
            facility, service, staff = self._slot_context(new_slot)
            transition_appointment(
                appointment,
                MutationKind.RESCHEDULE,
                now=now,
                new_slot=new_slot,
            )
            return (
                f"Reschedule appointment {appointment.id.value} from "
                f"{appointment.period.start.isoformat()} to {service.name} at {facility.name} "
                f"with {staff.name} from {new_slot.period.start.isoformat()} "
                f"to {new_slot.period.end.isoformat()}."
            )
        if isinstance(command, ConfirmAppointmentCommand):
            transition_appointment(appointment, MutationKind.CONFIRM_APPOINTMENT, now=now)
            return (
                f"Confirm appointment {appointment.id.value} for "
                f"{appointment.period.start.isoformat()}."
            )
        transition_appointment(appointment, MutationKind.CANCEL, now=now)
        return (
            f"Cancel appointment {appointment.id.value} for {appointment.period.start.isoformat()}."
        )

    def _result(
        self,
        action: MutationKind,
        persisted: Appointment,
        workflow_state: WorkflowState,
    ) -> MutationResult:
        facility = self._availability.get_facility(persisted.facility_id)
        service = self._availability.get_service(persisted.service_id)
        staff = self._availability.get_staff(persisted.staff_id)
        if facility is None or service is None or staff is None:
            raise CatalogIntegrityError("persisted appointment references missing catalog data")
        accessibility = (
            ", ".join(persisted.accessibility_requests)
            if persisted.accessibility_requests
            else "none"
        )
        transportation = "requested" if persisted.transportation_requested else "not requested"
        text = (
            f"Appointment {persisted.id.value} is {persisted.status.value}: "
            f"{service.name} at {facility.name} with {staff.name}, "
            f"from {persisted.period.start.isoformat()} to "
            f"{persisted.period.end.isoformat()}; transportation {transportation}; "
            f"accessibility: {accessibility}."
        )
        return MutationResult(
            appointment=persisted,
            recap=AppointmentRecap(
                action=action,
                appointment_id=persisted.id,
                status=persisted.status,
                facility_name=facility.name,
                service_name=service.name,
                staff_name=staff.name,
                starts_at=persisted.period.start,
                ends_at=persisted.period.end,
                transportation_requested=persisted.transportation_requested,
                accessibility_requests=persisted.accessibility_requests,
                text=text,
            ),
            workflow_state=workflow_state,
        )
