from datetime import UTC, date
from pathlib import Path

from recap_agent.evaluation import load_cases, run_case
from recap_agent.sessions import Session

ROOT = Path(__file__).parent.parent
FIXTURES = Path(__file__).parent / "fixtures" / "projects"


def test_load_example_cases() -> None:
    [case] = load_cases(ROOT / "evals" / "example")

    assert case.day == date(2026, 12, 8)
    assert case.tickets == ["ABC-123", "relatório de vendas"]


def test_run_case_scores_generated_text() -> None:
    [case] = load_cases(ROOT / "evals" / "example")

    def generate(sessions: list[Session]) -> str:
        return sessions[0].title

    result = run_case(case, generate, FIXTURES, UTC)

    assert result.sessions == 2
    assert result.coverage.score == 0.5
    assert result.coverage.missing == ["relatório de vendas"]
