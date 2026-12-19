from recap_agent.metrics import ticket_coverage


def test_full_coverage_ignores_case_and_accents() -> None:
    result = ticket_coverage(["ABC-123", "Relatório"], "Ontem: abc-123 e relatorio de vendas")

    assert result.score == 1.0
    assert result.missing == []


def test_partial_coverage_lists_missing() -> None:
    result = ticket_coverage(["ABC-123", "ABC-456"], "Ontem trabalhei no ABC-123")

    assert result.score == 0.5
    assert result.found == ["ABC-123"]
    assert result.missing == ["ABC-456"]


def test_empty_expectation_is_full_coverage() -> None:
    assert ticket_coverage([], "qualquer coisa").score == 1.0
