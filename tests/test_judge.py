from datetime import UTC, datetime

from recap_agent.judge import FaithfulnessVerdict, JudgeInput, judge_messages
from recap_agent.sessions import Session, UserMessage

NOW = datetime(2026, 12, 8, 9, 0, tzinfo=UTC)


def test_score_from_unsupported_claims() -> None:
    verdict = FaithfulnessVerdict(total_claims=4, unsupported_claims=["inventou deploy"])

    assert verdict.score == 0.75


def test_score_without_claims_is_perfect() -> None:
    assert FaithfulnessVerdict(total_claims=0, unsupported_claims=[]).score == 1.0


def test_judge_messages_join_sources_and_daily() -> None:
    session = Session(
        session_id="s1",
        title="ABC-1",
        project_dir="/work/app",
        started_at=NOW,
        ended_at=NOW,
        user_messages=[UserMessage(timestamp=NOW, text="corrigir login")],
    )

    _, human = judge_messages(JudgeInput(sessions=[session], daily="Ontem: ABC-1"))

    assert human.text.startswith("FONTES:\nTítulo da sessão: ABC-1")
    assert human.text.endswith("DAILY:\nOntem: ABC-1")
