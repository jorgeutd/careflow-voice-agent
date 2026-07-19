"""Runnable synthetic text preview for the bounded community concierge."""

from careflow_voice_agent.application.concierge import (
    CommunityConciergeSession,
    ConciergeReply,
)
from careflow_voice_agent.infrastructure.demo_resources import (
    build_demo_resource_finder,
)


def build_demo_session() -> CommunityConciergeSession:
    return CommunityConciergeSession(build_demo_resource_finder())


def _write_reply(reply: ConciergeReply) -> None:
    for message in reply.messages:
        print(message)


def main() -> None:
    """Run the local preview; no network, model, voice, or real data is used."""

    session = build_demo_session()
    _write_reply(session.start())
    while True:
        try:
            caller_text = input("> ")
        except (EOFError, KeyboardInterrupt):
            print()
            caller_text = "stop"
        reply = session.handle(caller_text)
        _write_reply(reply)
        if reply.should_end:
            return
