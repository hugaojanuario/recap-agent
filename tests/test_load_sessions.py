import os
import shutil
from datetime import UTC, date
from pathlib import Path

from recap_agent.sessions import iter_session_files, load_sessions

FIXTURES = Path(__file__).parent / "fixtures" / "projects"


def test_ignores_subagent_files() -> None:
    names = [path.name for path in iter_session_files(FIXTURES)]

    assert names == [
        "11111111-aaaa-bbbb-cccc-000000000001.jsonl",
        "22222222-aaaa-bbbb-cccc-000000000002.jsonl",
        "33333333-aaaa-bbbb-cccc-000000000003.jsonl",
    ]


def test_loads_sessions_of_the_day_sorted_by_start() -> None:
    sessions = load_sessions(date(2026, 12, 8), FIXTURES, UTC)

    assert [session.title for session in sessions] == [
        "ABC-123 corrigir login",
        "Ajustar relatório de vendas",
    ]


def test_skips_files_not_modified_since_the_day(tmp_path: Path) -> None:
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    for path in tmp_path.rglob("*.jsonl"):
        os.utime(path, (0, 0))

    assert load_sessions(date(2026, 12, 8), tmp_path, UTC) == []
