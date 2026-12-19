from pathlib import Path
from typing import Literal, cast

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.runnables import Runnable, RunnableLambda
from pydantic import BaseModel, Field

from recap_agent.sessions import Session

Status = Literal["done", "in_progress", "blocked"]

SUMMARY_SYSTEM_PROMPT = """\
Você resume uma sessão de trabalho de um desenvolvedor para a daily do time.
Use SOMENTE as informações fornecidas: título, branch, mensagens do desenvolvedor, \
arquivos alterados e commits. Não invente nada que não esteja nelas.

Regras:
- ticket: identificador e nome curto do chamado. Procure códigos como ABC-123 ou #123 \
no título, na branch e nas mensagens. Se não houver código, use um nome curto do tema.
- done: o que foi feito, em 1 ou 2 frases objetivas, no passado.
- status: "done" se a tarefa foi concluída (por exemplo, commit final, PR aberto ou \
o desenvolvedor disse que terminou), "blocked" se há um impedimento explícito, \
senão "in_progress".
- next_step: próximo passo concreto, em 1 frase. Se concluído, o que vem depois \
(por exemplo, aguardar review).
- blocker: somente se o desenvolvedor citar um impedimento explícito; senão null.
Escreva em português do Brasil."""


class SessionSummary(BaseModel):
    ticket: str = Field(description="Identificador e nome curto do chamado")
    done: str = Field(description="O que foi feito na sessão")
    status: Status = Field(description="Situação da tarefa ao fim da sessão")
    next_step: str = Field(description="Próximo passo concreto")
    blocker: str | None = Field(default=None, description="Impedimento explícito, se houver")


def session_digest(session: Session) -> str:
    lines = [
        f"Título da sessão: {session.title}",
        f"Projeto: {Path(session.project_dir).name or '-'}",
        f"Branch: {session.git_branch or '-'}",
        f"Horário: {session.started_at:%H:%M} às {session.ended_at:%H:%M}",
        "",
        "Mensagens do desenvolvedor:",
        *(f"- [{message.timestamp:%H:%M}] {message.text}" for message in session.user_messages),
    ]
    if session.files_changed:
        lines += ["", "Arquivos alterados:", *(f"- {path}" for path in session.files_changed)]
    if session.commits:
        lines += [
            "",
            "Commits:",
            *(f"- [{commit.timestamp:%H:%M}] {commit.message}" for commit in session.commits),
        ]
    return "\n".join(lines)


def summary_messages(session: Session) -> list[BaseMessage]:
    return [SystemMessage(SUMMARY_SYSTEM_PROMPT), HumanMessage(session_digest(session))]


def build_summarizer(model: BaseChatModel) -> Runnable[Session, SessionSummary]:
    structured = cast(
        Runnable[list[BaseMessage], SessionSummary], model.with_structured_output(SessionSummary)
    )
    return RunnableLambda(summary_messages) | structured
