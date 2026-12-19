from datetime import UTC, date
from pathlib import Path

from recap_agent.evaluation import ModelReport, load_cases, run_case
from recap_agent.judge import FaithfulnessVerdict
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


def test_run_case_calls_judge_with_sessions_and_output() -> None:
    [case] = load_cases(ROOT / "evals" / "example")
    seen: list[tuple[int, str]] = []

    def judge(sessions: list[Session], output: str) -> FaithfulnessVerdict:
        seen.append((len(sessions), output))
        return FaithfulnessVerdict(total_claims=2, unsupported_claims=["x"])

    result = run_case(case, lambda sessions: "daily", FIXTURES, UTC, judge)

    assert seen == [(2, "daily")]
    assert result.faithfulness is not None
    assert result.faithfulness.score == 0.5


def test_model_report_aggregates_metrics() -> None:
    [case] = load_cases(ROOT / "evals" / "example")
    first = run_case(case, lambda sessions: "ABC-123 relatório de vendas", FIXTURES, UTC)
    second = first.model_copy(
        update={"latency_s": 3.0, "input_tokens": 1_000_000, "output_tokens": 500_000}
    )
    first = first.model_copy(update={"latency_s": 1.0, "input_tokens": 0, "output_tokens": 0})

    report = ModelReport(model="m", results=[first, second])

    assert report.coverage == 1.0
    assert report.faithfulness is None
    assert report.latency_s == 2.0
    assert report.cost_usd(input_price=0.1, output_price=0.4) == 0.3
