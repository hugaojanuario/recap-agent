from typing import cast

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import Runnable, RunnableLambda
from pydantic import BaseModel

from recap_agent.summarize import SessionSummary

DAILY_SYSTEM_PROMPT = """\
Você escreve a fala da daily de um desenvolvedor a partir dos resumos das sessões \
de trabalho do último dia útil.
Use SOMENTE os resumos fornecidos. Não invente tarefas, status ou bloqueios.
Junte resumos do mesmo chamado em um único item.

Formato exato, em português do Brasil, sem markdown além dos hífens:
Ontem:
- <chamado>: <o que foi feito> (<status>)
Hoje:
- <chamado>: <próximo passo>
Bloqueios:
- <chamado>: <bloqueio>

Status: "concluído", "em andamento" ou "bloqueado".
Se não houver bloqueios, escreva "- Nenhum" em Bloqueios."""

STATUS_LABELS = {"done": "concluído", "in_progress": "em andamento", "blocked": "bloqueado"}


class DailyInput(BaseModel):
    summaries: list[SessionSummary]
    blockers: dict[str, str] = {}


def daily_digest(daily_input: DailyInput) -> str:
    blocks = []
    for summary in daily_input.summaries:
        blocker = daily_input.blockers.get(summary.ticket) or summary.blocker
        blocks.append(
            "\n".join(
                [
                    f"Chamado: {summary.ticket}",
                    f"Feito: {summary.done}",
                    f"Status: {STATUS_LABELS[summary.status]}",
                    f"Próximo passo: {summary.next_step}",
                    f"Bloqueio: {blocker or 'nenhum'}",
                ]
            )
        )
    return "\n\n".join(blocks)


def daily_messages(daily_input: DailyInput) -> list[BaseMessage]:
    return [SystemMessage(DAILY_SYSTEM_PROMPT), HumanMessage(daily_digest(daily_input))]


def build_writer(model: BaseChatModel) -> Runnable[DailyInput, str]:
    return cast(
        Runnable[DailyInput, str],
        RunnableLambda(daily_messages) | model | StrOutputParser(),
    )
