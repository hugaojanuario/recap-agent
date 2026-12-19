from datetime import UTC, datetime, timedelta

from langchain_core.runnables import RunnableLambda

from recap_agent.daily import DailyInput
from recap_agent.graph import NO_SESSIONS_DAILY, build_graph
from recap_agent.sessions import Session, UserMessage
from recap_agent.summarize import SessionSummary

START_AT = datetime(2026, 12, 8, 9, 0, tzinfo=UTC)


def _session(title: str, offset_hours: int) -> Session:
    started_at = START_AT + timedelta(hours=offset_hours)
    return Session(
        session_id=title,
        title=title,
        project_dir="/work/app",
        started_at=started_at,
        ended_at=started_at + timedelta(minutes=30),
        user_messages=[UserMessage(timestamp=started_at, text=f"trabalhar em {title}")],
    )


def _fake_summarizer(session: Session) -> SessionSummary:
    return SessionSummary(
        ticket=session.title,
        done=f"trabalhou em {session.title}",
        status="in_progress",
        next_step="continuar",
    )


def _fake_writer(daily_input: DailyInput) -> str:
    return " | ".join(summary.ticket for summary in daily_input.summaries)


def _graph():
    return build_graph(RunnableLambda(_fake_summarizer), RunnableLambda(_fake_writer))


def test_graph_summarizes_every_session_in_start_order() -> None:
    sessions = [_session("ABC-2", 3), _session("ABC-1", 0), _session("ABC-3", 5)]

    result = _graph().invoke({"sessions": sessions})

    assert result["daily"] == "ABC-1 | ABC-2 | ABC-3"
    assert len(result["recaps"]) == 3


def test_graph_without_sessions() -> None:
    assert _graph().invoke({"sessions": []})["daily"] == NO_SESSIONS_DAILY
