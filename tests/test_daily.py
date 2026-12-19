from recap_agent.daily import DailyInput, daily_digest, daily_messages
from recap_agent.summarize import SessionSummary

SUMMARY = SessionSummary(
    ticket="ABC-1",
    done="corrigiu o login",
    status="in_progress",
    next_step="escrever testes",
)


def test_daily_digest_prefers_human_blocker() -> None:
    digest = daily_digest(DailyInput(summaries=[SUMMARY], blockers={"ABC-1": "aguardando acesso"}))

    assert digest == (
        "Chamado: ABC-1\n"
        "Feito: corrigiu o login\n"
        "Status: em andamento\n"
        "Próximo passo: escrever testes\n"
        "Bloqueio: aguardando acesso"
    )


def test_daily_messages_include_format_rules() -> None:
    system, human = daily_messages(DailyInput(summaries=[SUMMARY]))

    assert "Ontem:" in system.text
    assert "Bloqueio: nenhum" in human.text
