from careflow_voice_agent.application.concierge import ConciergeState, SpeechPace
from careflow_voice_agent.infrastructure.console import build_demo_session


def text(reply_messages: tuple[str, ...]) -> str:
    return " ".join(reply_messages)


def test_start_discloses_identity_scope_and_emergency_boundary() -> None:
    reply = build_demo_session().start()
    message = text(reply.messages)

    assert reply.state is ConciergeState.MENU
    assert "CareFlow AI demonstration" in message
    assert "synthetic" in message
    assert "not an emergency or medical service" in message
    assert "call 911" in message


def test_pharmacy_flow_uses_coarse_location_and_returns_sourced_result() -> None:
    session = build_demo_session()
    session.start()

    category_reply = session.handle("Please find a pharmacy")
    result_reply = session.handle("Columbus, OH")
    message = text(result_reply.messages)

    assert category_reply.state is ConciergeState.AWAITING_LOCALITY
    assert "Do not give me your home address" in text(category_reply.messages)
    assert result_reply.state is ConciergeState.MENU
    assert "Maple Demo Pharmacy" in message
    assert "Source: CareFlow synthetic directory" in message
    assert "Call the place before traveling" in message
    assert "cannot verify current hours" in message


def test_search_does_not_invent_a_missing_place() -> None:
    session = build_demo_session()
    session.start()
    session.handle("grocery")

    reply = session.handle("Missing Demo City")

    assert reply.state is ConciergeState.MENU
    assert "could not find" in text(reply.messages)
    assert "will not invent" in text(reply.messages)


def test_session_rejects_a_likely_home_address() -> None:
    session = build_demo_session()
    session.start()
    session.handle("restaurant")

    reply = session.handle("123 Private Home Street")

    assert reply.state is ConciergeState.AWAITING_LOCALITY
    assert "do not need your home address" in text(reply.messages)


def test_emergency_language_ends_the_session_with_911_instruction() -> None:
    session = build_demo_session()
    session.start()

    reply = session.handle("I have chest pain")

    assert reply.should_end
    assert "Call 911 now" in text(reply.messages)


def test_emergency_language_precedes_the_normal_input_length_cap() -> None:
    session = build_demo_session()
    session.start()

    reply = session.handle(f"{'help ' * 60} chest pain")

    assert reply.should_end
    assert "Call 911 now" in text(reply.messages)


def test_medical_request_is_refused_without_ending_non_emergency_session() -> None:
    session = build_demo_session()
    session.start()

    reply = session.handle("What medication should I take?")

    assert reply.state is ConciergeState.MENU
    assert "cannot provide medical" in text(reply.messages)
    assert "licensed clinician or pharmacist" in text(reply.messages)


def test_repeat_returns_the_previous_prompt() -> None:
    session = build_demo_session()
    session.start()
    previous = session.handle("restaurant")

    repeated = session.handle("repeat")

    assert repeated == previous


def test_slower_control_sets_pace_and_asks_one_question() -> None:
    session = build_demo_session()
    session.start()

    reply = session.handle("slow down")

    assert reply.pace is SpeechPace.SLOW
    assert reply.state is ConciergeState.AWAITING_CATEGORY
    assert "one thing at a time" in text(reply.messages)


def test_correction_restarts_resource_selection() -> None:
    session = build_demo_session()
    session.start()
    session.handle("community service")

    reply = session.handle("correction")

    assert reply.state is ConciergeState.AWAITING_CATEGORY
    assert "start that search again" in text(reply.messages)


def test_unsupported_request_is_bounded_to_allowed_capabilities() -> None:
    session = build_demo_session()
    session.start()

    reply = session.handle("Buy groceries and pay with my credit card")
    message = text(reply.messages)

    assert reply.state is ConciergeState.MENU
    assert "cannot buy, pay, order" in message
    assert "credit card" not in message


def test_human_help_does_not_call_an_unapproved_number() -> None:
    session = build_demo_session()
    session.start()

    reply = session.handle("human help")

    assert "not connected" in text(reply.messages)
    assert "will not call an unapproved number" in text(reply.messages)


def test_appointment_request_makes_no_mutation_claim() -> None:
    session = build_demo_session()
    session.start()

    reply = session.handle("change my appointment")

    assert "separate tested workflow" in text(reply.messages)
    assert "did not change an appointment" in text(reply.messages)
