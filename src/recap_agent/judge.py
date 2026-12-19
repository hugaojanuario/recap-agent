from typing import cast

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.runnables import Runnable, RunnableLambda
from pydantic import BaseModel, Field

from recap_agent.sessions import Session
from recap_agent.summarize import session_digest

JUDGE_SYSTEM_PROMPT = """\
Você avalia a fidelidade de uma daily gerada automaticamente.
Recebe as FONTES (dados das sessões de trabalho) e a DAILY.
Liste cada afirmação factual da daily (o que foi feito, status, próximos passos e \
bloqueios) e verifique se ela é sustentada pelas fontes.
Uma afirmação é sem suporte quando inventa tarefas, arquivos, resultados, status ou \
bloqueios que não aparecem nem podem ser inferidos diretamente das fontes.
Frases genéricas de próximo passo como "continuar a tarefa" contam como sustentadas."""


class FaithfulnessVerdict(BaseModel):
    total_claims: int = Field(ge=0, description="Quantidade de afirmações factuais na daily")
    unsupported_claims: list[str] = Field(
        description="Afirmações da daily que as fontes não sustentam"
    )

    @property
    def score(self) -> float:
        if self.total_claims == 0:
            return 1.0
        return max(0.0, 1 - len(self.unsupported_claims) / self.total_claims)


class JudgeInput(BaseModel):
    sessions: list[Session]
    daily: str


def judge_messages(judge_input: JudgeInput) -> list[BaseMessage]:
    sources = "\n\n---\n\n".join(session_digest(session) for session in judge_input.sessions)
    return [
        SystemMessage(JUDGE_SYSTEM_PROMPT),
        HumanMessage(f"FONTES:\n{sources}\n\nDAILY:\n{judge_input.daily}"),
    ]


def build_judge(model: BaseChatModel) -> Runnable[JudgeInput, FaithfulnessVerdict]:
    structured = cast(
        Runnable[list[BaseMessage], FaithfulnessVerdict],
        model.with_structured_output(FaithfulnessVerdict),
    )
    return RunnableLambda(judge_messages) | structured
