"""Deterministic in-memory adapters for appointment-domain tests and local use."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from threading import RLock

from careflow_voice_agent.application.appointments import (
    AppointmentCommit,
    CatalogIntegrityError,
    ConfirmationReplayError,
    IdempotencyConflictError,
    IdempotencyKey,
    OperationCancelledError,
    SlotUnavailableError,
    StaleConfirmationError,
)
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
    require_aware,
    transition_appointment,
)


@dataclass(slots=True)
class FakeClock:
    """Manually advanced clock with no wall-clock dependency."""

    current: datetime

    def __post_init__(self) -> None:
        require_aware(self.current, "current")

    def now(self) -> datetime:
        return self.current

    def advance(self, delta: timedelta) -> None:
        if not isinstance(delta, timedelta) or delta < timedelta(0):
            raise ValueError("clock advance must be a non-negative timedelta")
        self.current += delta


class DeterministicIdentifierGenerator:
    """Return predictable, thread-safe identifiers scoped by namespace."""

    def __init__(self) -> None:
        self._counts: defaultdict[str, int] = defaultdict(int)
        self._lock = RLock()

    def next_value(self, namespace: str) -> str:
        if not isinstance(namespace, str) or not namespace.strip():
            raise ValueError("identifier namespace must be a non-empty string")
        with self._lock:
            self._counts[namespace] += 1
            return f"{namespace}-{self._counts[namespace]:04d}"


class InMemoryAppointmentRepository:
    """Catalog, availability, and transactional appointment adapter.

    One lock is the transaction boundary for slot occupancy, appointment
    versions, confirmation consumption, and idempotency records.
    """

    def __init__(
        self,
        *,
        facilities: tuple[Facility, ...],
        services: tuple[Service, ...],
        staff: tuple[Staff, ...],
        slots: tuple[Slot, ...],
    ) -> None:
        self._facilities = self._unique_by_id(facilities, "facility")
        self._services = self._unique_by_id(services, "service")
        self._staff = self._unique_by_id(staff, "staff")
        self._slots = self._unique_by_id(slots, "slot")
        self._appointments: dict[AppointmentId, Appointment] = {}
        self._occupied_slots: dict[SlotId, AppointmentId] = {}
        self._idempotency: dict[IdempotencyKey, tuple[str, Appointment]] = {}
        self._consumed_confirmations: set[PendingActionId] = set()
        self._cancel_next = False
        self._write_count = 0
        self._lock = RLock()

    @staticmethod
    def _unique_by_id[T: Facility | Service | Staff | Slot](
        values: tuple[T, ...],
        entity_name: str,
    ) -> dict[object, T]:
        result: dict[object, T] = {}
        for value in values:
            entity_id = value.id
            if entity_id in result:
                raise ValueError(f"duplicate {entity_name} id")
            result[entity_id] = value
        return result

    @property
    def write_count(self) -> int:
        with self._lock:
            return self._write_count

    def cancel_next_commit(self) -> None:
        """Inject one deterministic cancellation before any state is changed."""

        with self._lock:
            self._cancel_next = True

    def get_facility(self, facility_id: FacilityId) -> Facility | None:
        return self._facilities.get(facility_id)

    def get_service(self, service_id: ServiceId) -> Service | None:
        return self._services.get(service_id)

    def get_staff(self, staff_id: StaffId) -> Staff | None:
        return self._staff.get(staff_id)

    def get_slot(self, slot_id: SlotId) -> Slot | None:
        return self._slots.get(slot_id)

    def is_slot_available(self, slot_id: SlotId) -> bool:
        with self._lock:
            slot = self._slots.get(slot_id)
            return slot is not None and slot.is_bookable and slot_id not in self._occupied_slots

    def get_for_subject(
        self,
        appointment_id: AppointmentId,
        subject_id: SubjectId,
    ) -> Appointment | None:
        with self._lock:
            appointment = self._appointments.get(appointment_id)
            if appointment is None or appointment.subject_id != subject_id:
                return None
            return appointment

    def get_idempotent_result(
        self,
        idempotency_key: IdempotencyKey,
        request_fingerprint: str,
    ) -> Appointment | None:
        with self._lock:
            prior = self._idempotency.get(idempotency_key)
            if prior is None:
                return None
            prior_fingerprint, prior_result = prior
            if prior_fingerprint != request_fingerprint:
                raise IdempotencyConflictError(
                    "idempotency key was already used for a different payload"
                )
            return prior_result

    def is_confirmation_consumed(self, pending_action_id: PendingActionId) -> bool:
        with self._lock:
            return pending_action_id in self._consumed_confirmations

    def commit(self, mutation: AppointmentCommit) -> Appointment:
        with self._lock:
            prior = self._idempotency.get(mutation.idempotency_key)
            if prior is not None:
                prior_fingerprint, prior_result = prior
                if prior_fingerprint != mutation.request_fingerprint:
                    raise IdempotencyConflictError(
                        "idempotency key was already used for a different payload"
                    )
                return prior_result

            if mutation.pending_action_id in self._consumed_confirmations:
                raise ConfirmationReplayError("confirmation has already been consumed")

            if self._cancel_next:
                self._cancel_next = False
                raise OperationCancelledError("appointment commit was cancelled")

            if mutation.action is MutationKind.SCHEDULE:
                self._validate_schedule(mutation)
            else:
                self._validate_existing_mutation(mutation)

            self._apply_occupancy_change(mutation)
            self._appointments[mutation.appointment.id] = mutation.appointment
            self._consumed_confirmations.add(mutation.pending_action_id)
            self._idempotency[mutation.idempotency_key] = (
                mutation.request_fingerprint,
                mutation.appointment,
            )
            self._write_count += 1
            return mutation.appointment

    def _validate_schedule(self, mutation: AppointmentCommit) -> None:
        appointment = mutation.appointment
        if mutation.expected_appointment_version is not None:
            raise CatalogIntegrityError("schedule cannot expect an appointment version")
        if appointment.id in self._appointments:
            raise StaleConfirmationError("appointment id already exists")
        if appointment.version != 1 or appointment.status is not AppointmentStatus.SCHEDULED:
            raise CatalogIntegrityError("new appointment must be scheduled at version one")
        self._require_open_slot(appointment.slot_id)

    def _validate_existing_mutation(self, mutation: AppointmentCommit) -> None:
        appointment = mutation.appointment
        expected_version = mutation.expected_appointment_version
        if expected_version is None:
            raise StaleConfirmationError("existing mutation requires an appointment version")
        current = self._appointments.get(appointment.id)
        if (
            current is None
            or current.subject_id != appointment.subject_id
            or current.version != expected_version
        ):
            raise StaleConfirmationError("appointment changed before commit")

        new_slot: Slot | None = None
        if mutation.action is MutationKind.RESCHEDULE:
            new_slot = self._slots.get(appointment.slot_id)
            if new_slot is None:
                raise SlotUnavailableError("new slot does not exist")
            occupant = self._occupied_slots.get(new_slot.id)
            if occupant is not None and occupant != appointment.id:
                raise SlotUnavailableError("slot became unavailable before commit")

        expected = transition_appointment(
            current,
            mutation.action,
            now=appointment.updated_at,
            new_slot=new_slot,
        )
        if expected != appointment:
            raise CatalogIntegrityError("persisted mutation does not match domain transition")

    def _require_open_slot(self, slot_id: SlotId) -> None:
        slot = self._slots.get(slot_id)
        if slot is None or not slot.is_bookable or slot_id in self._occupied_slots:
            raise SlotUnavailableError("slot became unavailable before commit")

    def _apply_occupancy_change(self, mutation: AppointmentCommit) -> None:
        appointment = mutation.appointment
        if mutation.action is MutationKind.SCHEDULE:
            self._occupied_slots[appointment.slot_id] = appointment.id
            return

        current_slot_id: SlotId | None = None
        for slot_id, appointment_id in self._occupied_slots.items():
            if appointment_id == appointment.id:
                current_slot_id = slot_id
                break

        if mutation.action is MutationKind.RESCHEDULE:
            self._require_open_slot(appointment.slot_id)
            if current_slot_id is not None:
                del self._occupied_slots[current_slot_id]
            self._occupied_slots[appointment.slot_id] = appointment.id
        elif mutation.action is MutationKind.CANCEL and current_slot_id is not None:
            del self._occupied_slots[current_slot_id]
