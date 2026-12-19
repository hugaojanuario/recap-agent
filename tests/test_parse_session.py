from datetime import UTC, date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from recap_agent.sessions import clean_user_text, parse_session

FIXTURES = Path(__file__).parent / "fixtures" / "projects" / "-work-app"
LOGIN_SESSION = FIXTURES / "11111111-aaaa-bbbb-cccc-000000000001.jsonl"
REPORT_SESSION = FIXTURES / "22222222-aaaa-bbbb-cccc-000000000002.jsonl"


def test_parses_only_human_messages_of_the_day() -> None:
    session = parse_session(LOGIN_SESSION, date(2026, 12, 8), UTC)

    assert session is not None
    texts = [message.text for message in session.user_messages]
    assert texts[0] == "investigar erro 500 no login"
    assert len(texts) == 2


def test_never_keeps_code_or_tool_output() -> None:
    session = parse_session(LOGIN_SESSION, date(2026, 12, 8), UTC)

    assert session is not None
    dumped = session.model_dump_json()
    assert "secret" not in dumped.lower()
    assert "SECRET ASSISTANT TEXT" not in dumped


def test_extracts_metadata() -> None:
    session = parse_session(LOGIN_SESSION, date(2026, 12, 8), UTC)

    assert session is not None
    assert session.session_id == "11111111-aaaa-bbbb-cccc-000000000001"
    assert session.title == "ABC-123 corrigir login"
    assert session.project_dir == "/work/app"
    assert session.git_branch == "feat/abc-123"
    assert session.started_at == datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
    assert session.ended_at == datetime(2026, 12, 8, 12, 30, tzinfo=UTC)
    assert session.files_changed == ["src/login.py", "tests/test_login.py"]


def test_falls_back_to_ai_title_and_text_blocks() -> None:
    session = parse_session(REPORT_SESSION, date(2026, 12, 8), UTC)

    assert session is not None
    assert session.title == "Ajustar relatório de vendas"
    assert session.user_messages[0].text == "ajustar filtro de data no relatório"


def test_returns_none_without_messages_on_the_day() -> None:
    assert parse_session(REPORT_SESSION, date(2026, 12, 9), UTC) is None


def test_uses_local_timezone_for_the_day() -> None:
    sao_paulo = ZoneInfo("America/Sao_Paulo")
    session = parse_session(LOGIN_SESSION, date(2026, 12, 9), sao_paulo)

    assert session is not None
    assert [m.text for m in session.user_messages] == ["mensagem do dia seguinte"]


def test_clean_user_text_redacts_pastes_and_code() -> None:
    text = 'veja\n<pasted_content id="a">\nsecret\n</pasted_content id="a">\n```\ncode\n```'

    assert clean_user_text(text) == "veja\n[pasted content omitted]\n[code omitted]"


def test_ignores_automated_sdk_sessions() -> None:
    path = FIXTURES / "33333333-aaaa-bbbb-cccc-000000000003.jsonl"

    assert parse_session(path, date(2026, 12, 8), UTC) is None
