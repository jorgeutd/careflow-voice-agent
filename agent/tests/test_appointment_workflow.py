from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta

import pytest

from careflow_voice_agent.application.appointments import (
    AppointmentCommand,
    AppointmentNotFoundError,
    AppointmentWorkflow,
    CancelAppointmentCommand,
    ConfirmAppointmentCommand,
    ConfirmationDecision,
    ConfirmationExpiredError,
    ConfirmationMismatchError,
    ConfirmationReplayError,
    ConfirmationRequiredError,
    ExplicitConfirmation,
    IdempotencyConflictError,
    IdempotencyKey,
    MutationResult,
    OperationCancelledError,
    PendingAction,
    RescheduleAppointmentCommand,
    ScheduleAppointmentCommand,
    SlotUnavailableError,
    StaleConfirmationError,
)
from careflow_voice_agent.domain.appointments import (
    AmbiguousLocalTimeError,
    AppointmentId,
    AppointmentStatus,
    DomainInvariantError,
    Facility,
    FacilityId,
    InvalidDateTimeError,
    InvalidTransitionError,
    NonexistentLocalTimeError,
    PendingActionId,
    Service,
    ServiceId,
    Slot,
    SlotId,
    Staff,
    StaffId,
    SubjectId,
    TimeRange,
    WorkflowState,
    resolve_local_datetime,
)
from careflow_voice_agent.infrastructure.memory import (
    DeterministicIdentifierGenerator,
    FakeClock,
    InMemoryAppointmentRepository,
)


@dataclass(frozen=True, slots=True)
class Harness:
    clock: FakeClock
    store: InMemoryAppointmentRepository
    workflow: AppointmentWorkflow
    subject_a: SubjectId
    subject_b: SubjectId
    slot_one: SlotId
    slot_two: SlotId
    slot_three: SlotId
    blocked_slot: SlotId


@pytest.fixture
def harness() -> Harness:
    facility_id = FacilityId("facility-maple-demo")
    service_id = ServiceId("service-wellness-demo")
    staff_id = StaffId("staff-river-demo")
    facility = Facility(
        id=facility_id,
        name="Maple Grove Demo Residence",
        timezone_name="America/New_York",
    )
    service = Service(
        id=service_id,
        facility_id=facility_id,
        name="Synthetic Wellness Visit",
        duration=timedelta(minutes=30),
    )
    staff = Staff(
        id=staff_id,
        facility_id=facility_id,
        name="River Demo",
        service_ids=frozenset({service_id}),
    )

    starts = (
        resolve_local_datetime(
            datetime(2026, 7, 21, 9, 0),
            facility.timezone_name,
        ),
        resolve_local_datetime(
            datetime(2026, 7, 21, 10, 0),
            facility.timezone_name,
        ),
        resolve_local_datetime(
            datetime(2026, 7, 21, 11, 0),
            facility.timezone_name,
        ),
        resolve_local_datetime(
            datetime(2026, 7, 21, 12, 0),
            facility.timezone_name,
        ),
    )
    slot_ids = (
        SlotId("slot-one"),
        SlotId("slot-two"),
        SlotId("slot-three"),
        SlotId("slot-blocked"),
    )
    slots = tuple(
        Slot(
            id=slot_id,
            facility_id=facility_id,
            service_id=service_id,
            staff_id=staff_id,
            period=TimeRange(start=start, end=start + service.duration),
            is_bookable=index != 3,
        )
        for index, (slot_id, start) in enumerate(zip(slot_ids, starts, strict=True))
    )
    store = InMemoryAppointmentRepository(
        facilities=(facility,),
        services=(service,),
        staff=(staff,),
        slots=slots,
    )
    clock = FakeClock(datetime(2026, 7, 20, 13, 0, tzinfo=UTC))
    workflow = AppointmentWorkflow(
        clock=clock,
        identifiers=DeterministicIdentifierGenerator(),
        availability=store,
        appointments=store,
    )
    return Harness(
        clock=clock,
        store=store,
        workflow=workflow,
        subject_a=SubjectId("synthetic-subject-a"),
        subject_b=SubjectId("synthetic-subject-b"),
        slot_one=slot_ids[0],
        slot_two=slot_ids[1],
        slot_three=slot_ids[2],
        blocked_slot=slot_ids[3],
    )


def _propose_and_confirm(
    harness: Harness,
    command: AppointmentCommand,
    *,
    proposal_state: WorkflowState,
    workflow_version: int,
) -> tuple[PendingAction, ExplicitConfirmation]:
    pending = harness.workflow.propose(
        command,
        workflow_state=proposal_state,
        workflow_version=workflow_version,
    )
    confirmation = harness.workflow.record_confirmation(
        pending,
        ConfirmationDecision.CONFIRM,
    )
    return pending, confirmation


def _execute(
    harness: Harness,
    command: AppointmentCommand,
    pending: PendingAction,
    confirmation: ExplicitConfirmation | None,
    *,
    key: str,
    workflow_version: int,
) -> MutationResult:
    return harness.workflow.execute(
        command,
        pending=pending,
        confirmation=confirmation,
        idempotency_key=IdempotencyKey(key),
        workflow_state=WorkflowState.AWAITING_CONFIRMATION,
        workflow_version=workflow_version,
    )


def _schedule(
    harness: Harness,
    *,
    slot_id: SlotId | None = None,
    subject_id: SubjectId | None = None,
    key: str = "schedule-key",
) -> tuple[
    MutationResult,
    ScheduleAppointmentCommand,
    PendingAction,
    ExplicitConfirmation,
]:
    command = ScheduleAppointmentCommand(
        subject_id=subject_id or harness.subject_a,
        slot_id=slot_id or harness.slot_one,
        transportation_requested=True,
        accessibility_requests=("slower speech",),
    )
    pending, confirmation = _propose_and_confirm(
        harness,
        command,
        proposal_state=WorkflowState.READY,
        workflow_version=1,
    )
    result = _execute(
        harness,
        command,
        pending,
        confirmation,
        key=key,
        workflow_version=1,
    )
    return result, command, pending, confirmation


def test_successful_schedule_recaps_the_persisted_result(harness: Harness) -> None:
    result, _, _, _ = _schedule(harness)

    stored = harness.workflow.get_appointment(result.appointment.id, harness.subject_a)
    assert result.appointment == stored
    assert stored.status is AppointmentStatus.SCHEDULED
    assert stored.version == 1
    assert result.workflow_state is WorkflowState.COMPLETED
    assert result.recap.appointment_id == stored.id
    assert result.recap.status is stored.status
    assert result.recap.starts_at == stored.period.start
    assert result.recap.ends_at == stored.period.end
    assert result.recap.transportation_requested is True
    assert result.recap.accessibility_requests == ("slower speech",)
    assert stored.id.value in result.recap.text
    assert stored.status.value in result.recap.text


def test_successful_reschedule_releases_the_original_slot(harness: Harness) -> None:
    scheduled, _, _, _ = _schedule(harness)
    command = RescheduleAppointmentCommand(
        subject_id=harness.subject_a,
        appointment_id=scheduled.appointment.id,
        slot_id=harness.slot_two,
    )
    pending, confirmation = _propose_and_confirm(
        harness,
        command,
        proposal_state=WorkflowState.APPOINTMENT_SELECTED,
        workflow_version=2,
    )

    result = _execute(
        harness,
        command,
        pending,
        confirmation,
        key="reschedule-key",
        workflow_version=2,
    )

    assert result.appointment.slot_id == harness.slot_two
    assert result.appointment.status is AppointmentStatus.SCHEDULED
    assert result.appointment.version == 2
    assert harness.store.is_slot_available(harness.slot_one)
    assert not harness.store.is_slot_available(harness.slot_two)
    assert result.recap.starts_at == result.appointment.period.start


def test_successful_appointment_confirmation(harness: Harness) -> None:
    scheduled, _, _, _ = _schedule(harness)
    command = ConfirmAppointmentCommand(
        subject_id=harness.subject_a,
        appointment_id=scheduled.appointment.id,
    )
    pending, confirmation = _propose_and_confirm(
        harness,
        command,
        proposal_state=WorkflowState.APPOINTMENT_SELECTED,
        workflow_version=2,
    )

    result = _execute(
        harness,
        command,
        pending,
        confirmation,
        key="confirm-key",
        workflow_version=2,
    )

    assert result.appointment.status is AppointmentStatus.CONFIRMED
    assert result.appointment.version == 2
    assert result.recap.status is AppointmentStatus.CONFIRMED


def test_successful_cancellation_releases_the_slot(harness: Harness) -> None:
    scheduled, _, _, _ = _schedule(harness)
    command = CancelAppointmentCommand(
        subject_id=harness.subject_a,
        appointment_id=scheduled.appointment.id,
    )
    pending, confirmation = _propose_and_confirm(
        harness,
        command,
        proposal_state=WorkflowState.APPOINTMENT_SELECTED,
        workflow_version=2,
    )

    result = _execute(
        harness,
        command,
        pending,
        confirmation,
        key="cancel-key",
        workflow_version=2,
    )

    assert result.appointment.status is AppointmentStatus.CANCELLED
    assert result.appointment.version == 2
    assert harness.store.is_slot_available(harness.slot_one)


def test_mutation_cannot_occur_before_confirmation(harness: Harness) -> None:
    command = ScheduleAppointmentCommand(harness.subject_a, harness.slot_one)
    pending = harness.workflow.propose(
        command,
        workflow_state=WorkflowState.READY,
        workflow_version=1,
    )

    with pytest.raises(ConfirmationRequiredError):
        _execute(
            harness,
            command,
            pending,
            None,
            key="unconfirmed-key",
            workflow_version=1,
        )

    assert harness.store.write_count == 0
    assert harness.store.is_slot_available(harness.slot_one)


def test_changed_material_input_invalidates_confirmation(harness: Harness) -> None:
    original = ScheduleAppointmentCommand(harness.subject_a, harness.slot_one)
    pending, confirmation = _propose_and_confirm(
        harness,
        original,
        proposal_state=WorkflowState.READY,
        workflow_version=1,
    )
    changed = ScheduleAppointmentCommand(harness.subject_a, harness.slot_two)

    with pytest.raises(ConfirmationMismatchError):
        _execute(
            harness,
            changed,
            pending,
            confirmation,
            key="changed-key",
            workflow_version=1,
        )

    assert harness.store.write_count == 0


def test_changed_pending_fields_invalidate_confirmation(harness: Harness) -> None:
    command = ScheduleAppointmentCommand(harness.subject_a, harness.slot_one)
    pending, confirmation = _propose_and_confirm(
        harness,
        command,
        proposal_state=WorkflowState.READY,
        workflow_version=1,
    )
    changed_pending = replace(pending, summary="A different summary.")

    with pytest.raises(ConfirmationMismatchError):
        _execute(
            harness,
            command,
            changed_pending,
            confirmation,
            key="changed-summary-key",
            workflow_version=1,
        )

    changed_target = replace(
        pending,
        appointment_id=AppointmentId("different-target-appointment"),
    )
    with pytest.raises(ConfirmationMismatchError):
        _execute(
            harness,
            command,
            changed_target,
            confirmation,
            key="changed-target-key",
            workflow_version=1,
        )


def test_expired_confirmation_fails_closed(harness: Harness) -> None:
    command = ScheduleAppointmentCommand(harness.subject_a, harness.slot_one)
    pending, confirmation = _propose_and_confirm(
        harness,
        command,
        proposal_state=WorkflowState.READY,
        workflow_version=1,
    )
    harness.clock.advance(timedelta(minutes=2))

    with pytest.raises(ConfirmationExpiredError):
        _execute(
            harness,
            command,
            pending,
            confirmation,
            key="expired-key",
            workflow_version=1,
        )

    assert harness.store.write_count == 0


def test_stale_confirmation_fails_after_appointment_changes(harness: Harness) -> None:
    scheduled, _, _, _ = _schedule(harness)
    stale_command = CancelAppointmentCommand(
        harness.subject_a,
        scheduled.appointment.id,
    )
    stale_pending, stale_confirmation = _propose_and_confirm(
        harness,
        stale_command,
        proposal_state=WorkflowState.APPOINTMENT_SELECTED,
        workflow_version=2,
    )
    current_command = ConfirmAppointmentCommand(
        harness.subject_a,
        scheduled.appointment.id,
    )
    current_pending, current_confirmation = _propose_and_confirm(
        harness,
        current_command,
        proposal_state=WorkflowState.APPOINTMENT_SELECTED,
        workflow_version=3,
    )
    _execute(
        harness,
        current_command,
        current_pending,
        current_confirmation,
        key="current-change-key",
        workflow_version=3,
    )

    with pytest.raises(StaleConfirmationError):
        _execute(
            harness,
            stale_command,
            stale_pending,
            stale_confirmation,
            key="stale-key",
            workflow_version=2,
        )


def test_consumed_confirmation_cannot_be_replayed_with_a_new_key(harness: Harness) -> None:
    _, command, pending, confirmation = _schedule(harness)

    with pytest.raises(ConfirmationReplayError):
        _execute(
            harness,
            command,
            pending,
            confirmation,
            key="replay-key",
            workflow_version=1,
        )

    assert harness.store.write_count == 1


def test_mismatched_confirmation_fails_closed(harness: Harness) -> None:
    command = ScheduleAppointmentCommand(harness.subject_a, harness.slot_one)
    pending, confirmation = _propose_and_confirm(
        harness,
        command,
        proposal_state=WorkflowState.READY,
        workflow_version=1,
    )
    mismatched = replace(
        confirmation,
        pending_action_id=PendingActionId("different-pending-action"),
    )

    with pytest.raises(ConfirmationMismatchError):
        _execute(
            harness,
            command,
            pending,
            mismatched,
            key="mismatch-key",
            workflow_version=1,
        )


def test_duplicate_idempotency_key_returns_original_without_second_write(
    harness: Harness,
) -> None:
    first, command, pending, confirmation = _schedule(harness)

    duplicate = _execute(
        harness,
        command,
        pending,
        confirmation,
        key="schedule-key",
        workflow_version=1,
    )

    assert duplicate == first
    assert harness.store.write_count == 1


@pytest.mark.parametrize("action", ("reschedule", "confirm", "cancel"))
def test_existing_mutations_are_idempotent(harness: Harness, action: str) -> None:
    scheduled, _, _, _ = _schedule(harness)
    if action == "reschedule":
        command: AppointmentCommand = RescheduleAppointmentCommand(
            harness.subject_a,
            scheduled.appointment.id,
            harness.slot_two,
        )
    elif action == "confirm":
        command = ConfirmAppointmentCommand(
            harness.subject_a,
            scheduled.appointment.id,
        )
    else:
        command = CancelAppointmentCommand(
            harness.subject_a,
            scheduled.appointment.id,
        )
    pending, confirmation = _propose_and_confirm(
        harness,
        command,
        proposal_state=WorkflowState.APPOINTMENT_SELECTED,
        workflow_version=2,
    )
    first = _execute(
        harness,
        command,
        pending,
        confirmation,
        key=f"{action}-idempotency-key",
        workflow_version=2,
    )

    duplicate = _execute(
        harness,
        command,
        pending,
        confirmation,
        key=f"{action}-idempotency-key",
        workflow_version=2,
    )

    assert duplicate == first
    assert harness.store.write_count == 2


def test_same_idempotency_key_with_different_payload_fails(harness: Harness) -> None:
    _schedule(harness, key="shared-key")
    different = ScheduleAppointmentCommand(harness.subject_b, harness.slot_two)
    pending, confirmation = _propose_and_confirm(
        harness,
        different,
        proposal_state=WorkflowState.READY,
        workflow_version=1,
    )

    with pytest.raises(IdempotencyConflictError):
        _execute(
            harness,
            different,
            pending,
            confirmation,
            key="shared-key",
            workflow_version=1,
        )

    assert harness.store.write_count == 1


def test_slot_unavailable_during_proposal(harness: Harness) -> None:
    _schedule(harness)
    command = ScheduleAppointmentCommand(harness.subject_b, harness.slot_one)

    with pytest.raises(SlotUnavailableError):
        harness.workflow.propose(
            command,
            workflow_state=WorkflowState.READY,
            workflow_version=1,
        )


def test_blocked_slot_is_unavailable_during_proposal(harness: Harness) -> None:
    command = ScheduleAppointmentCommand(harness.subject_a, harness.blocked_slot)

    with pytest.raises(SlotUnavailableError):
        harness.workflow.propose(
            command,
            workflow_state=WorkflowState.READY,
            workflow_version=1,
        )


def test_slot_becomes_unavailable_between_proposal_and_mutation(harness: Harness) -> None:
    first = ScheduleAppointmentCommand(harness.subject_a, harness.slot_one)
    second = ScheduleAppointmentCommand(harness.subject_b, harness.slot_one)
    first_pending, first_confirmation = _propose_and_confirm(
        harness,
        first,
        proposal_state=WorkflowState.READY,
        workflow_version=1,
    )
    second_pending, second_confirmation = _propose_and_confirm(
        harness,
        second,
        proposal_state=WorkflowState.READY,
        workflow_version=1,
    )
    _execute(
        harness,
        first,
        first_pending,
        first_confirmation,
        key="first-slot-key",
        workflow_version=1,
    )

    with pytest.raises(SlotUnavailableError):
        _execute(
            harness,
            second,
            second_pending,
            second_confirmation,
            key="second-slot-key",
            workflow_version=1,
        )

    assert harness.store.write_count == 1


def test_concurrent_slot_contention_allows_exactly_one_commit(harness: Harness) -> None:
    commands = (
        ScheduleAppointmentCommand(harness.subject_a, harness.slot_three),
        ScheduleAppointmentCommand(harness.subject_b, harness.slot_three),
    )
    proposals = tuple(
        _propose_and_confirm(
            harness,
            command,
            proposal_state=WorkflowState.READY,
            workflow_version=1,
        )
        for command in commands
    )

    def execute_candidate(index: int) -> str:
        pending, confirmation = proposals[index]
        try:
            _execute(
                harness,
                commands[index],
                pending,
                confirmation,
                key=f"contention-key-{index}",
                workflow_version=1,
            )
        except SlotUnavailableError:
            return "unavailable"
        return "scheduled"

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = tuple(executor.map(execute_candidate, range(2)))

    assert sorted(outcomes) == ["scheduled", "unavailable"]
    assert harness.store.write_count == 1
    assert not harness.store.is_slot_available(harness.slot_three)


def test_invalid_workflow_and_appointment_transitions_fail(harness: Harness) -> None:
    schedule_command = ScheduleAppointmentCommand(harness.subject_a, harness.slot_one)
    with pytest.raises(InvalidTransitionError):
        harness.workflow.propose(
            schedule_command,
            workflow_state=WorkflowState.APPOINTMENT_SELECTED,
            workflow_version=1,
        )

    scheduled, _, _, _ = _schedule(harness)
    confirm_command = ConfirmAppointmentCommand(
        harness.subject_a,
        scheduled.appointment.id,
    )
    pending, confirmation = _propose_and_confirm(
        harness,
        confirm_command,
        proposal_state=WorkflowState.APPOINTMENT_SELECTED,
        workflow_version=2,
    )
    _execute(
        harness,
        confirm_command,
        pending,
        confirmation,
        key="first-confirm-key",
        workflow_version=2,
    )

    with pytest.raises(InvalidTransitionError):
        harness.workflow.propose(
            confirm_command,
            workflow_state=WorkflowState.APPOINTMENT_SELECTED,
            workflow_version=3,
        )


def test_unauthorized_lookup_does_not_expose_an_appointment(harness: Harness) -> None:
    scheduled, _, _, _ = _schedule(harness)

    with pytest.raises(AppointmentNotFoundError) as unauthorized:
        harness.workflow.get_appointment(scheduled.appointment.id, harness.subject_b)
    with pytest.raises(AppointmentNotFoundError) as missing:
        harness.workflow.get_appointment(
            AppointmentId("missing-appointment"),
            harness.subject_b,
        )

    assert str(unauthorized.value) == str(missing.value) == "appointment not found"


def test_commit_cancellation_propagates_without_fabricated_success(
    harness: Harness,
) -> None:
    command = ScheduleAppointmentCommand(harness.subject_a, harness.slot_one)
    pending, confirmation = _propose_and_confirm(
        harness,
        command,
        proposal_state=WorkflowState.READY,
        workflow_version=1,
    )
    harness.store.cancel_next_commit()

    with pytest.raises(OperationCancelledError):
        _execute(
            harness,
            command,
            pending,
            confirmation,
            key="cancelled-operation-key",
            workflow_version=1,
        )

    assert harness.store.write_count == 0
    assert harness.store.is_slot_available(harness.slot_one)
    assert harness.store.get_for_subject(pending.appointment_id, harness.subject_a) is None


def test_timezone_resolution_handles_daylight_saving_boundaries() -> None:
    with pytest.raises(NonexistentLocalTimeError):
        resolve_local_datetime(
            datetime(2026, 3, 8, 2, 30),
            "America/New_York",
        )

    repeated = datetime(2026, 11, 1, 1, 30)
    with pytest.raises(AmbiguousLocalTimeError):
        resolve_local_datetime(repeated, "America/New_York")

    daylight = resolve_local_datetime(
        repeated,
        "America/New_York",
        utc_offset=timedelta(hours=-4),
    )
    standard = resolve_local_datetime(
        repeated,
        "America/New_York",
        utc_offset=timedelta(hours=-5),
    )
    assert daylight.utcoffset() == timedelta(hours=-4)
    assert standard.utcoffset() == timedelta(hours=-5)
    assert daylight.astimezone(UTC) != standard.astimezone(UTC)
    assert TimeRange(start=daylight, end=standard).duration == timedelta(hours=1)

    before_gap = resolve_local_datetime(
        datetime(2026, 3, 8, 1, 30),
        "America/New_York",
    )
    after_gap = resolve_local_datetime(
        datetime(2026, 3, 8, 3, 30),
        "America/New_York",
    )
    assert TimeRange(start=before_gap, end=after_gap).duration == timedelta(hours=1)

    with pytest.raises(InvalidDateTimeError):
        TimeRange(
            start=datetime(2026, 7, 21, 9, 0),
            end=datetime(2026, 7, 21, 9, 30),
        )


def test_typed_identifiers_are_checked_at_runtime() -> None:
    with pytest.raises(DomainInvariantError):
        Facility(  # type: ignore[arg-type]
            id=SlotId("wrong-id-type"),
            name="Synthetic Facility",
            timezone_name="America/New_York",
        )
