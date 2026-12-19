from datetime import UTC, date
from pathlib import Path

from recap_agent.sessions import Commit, parse_session
from recap_agent.summarize import SessionSummary, session_digest, summary_messages

LOGIN_SESSION = (
    Path(__file__).parent
    / "fixtures"
    / "projects"
    / "-work-app"
    / "11111111-aaaa-bbbb-cccc-000000000001.jsonl"
)


def _session():
    session = parse_session(LOGIN_SESSION, date(2026, 12, 8), UTC)
    assert session is not None
    return session.model_copy(
        update={
            "commits": [
                Commit(
                    sha="abc1234",
                    timestamp=session.ended_at,
                    message="fix: corrige erro 500 no login",
                )
            ]
        }
    )


def test_digest_contains_only_allowed_information() -> None:
    digest = session_digest(_session())

    assert digest == (
        "Título da sessão: ABC-123 corrigir login\n"
        "Projeto: app\n"
        "Branch: feat/abc-123\n"
        "Horário: 12:00 às 12:30\n"
        "\n"
        "Mensagens do desenvolvedor:\n"
        "- [12:00] investigar erro 500 no login\n"
        "- [12:10] deu esse erro:\n[pasted content omitted]\ne tambem\n[code omitted]\nfim\n"
        "\n"
        "Arquivos alterados:\n"
        "- src/login.py\n"
        "- tests/test_login.py\n"
        "\n"
        "Commits:\n"
        "- [12:30] fix: corrige erro 500 no login"
    )


def test_summary_messages_have_system_and_digest() -> None:
    system, human = summary_messages(_session())

    assert "Não invente" in system.text
    assert human.text.startswith("Título da sessão: ABC-123")


def test_summary_schema_fields() -> None:
    assert set(SessionSummary.model_json_schema()["properties"]) == {
        "ticket",
        "done",
        "status",
        "next_step",
        "blocker",
    }
