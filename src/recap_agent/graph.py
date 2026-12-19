import operator
from typing import Annotated, TypedDict

from langchain_core.runnables import Runnable
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Send, interrupt
from pydantic import BaseModel

from recap_agent.daily import DailyInput, build_writer
from recap_agent.llm import make_model
from recap_agent.sessions import Commit, Session, UserMessage
from recap_agent.summarize import SessionSummary, build_summarizer

NO_SESSIONS_DAILY = "Nenhuma sessão do Claude Code encontrada no dia."


class SessionRecap(BaseModel):
    session: Session
    summary: SessionSummary


class RecapState(TypedDict, total=False):
    sessions: list[Session]
    recaps: Annotated[list[SessionRecap], operator.add]
    blockers: dict[str, str]
    daily: str


class SummaryTask(TypedDict):
    session: Session


def make_checkpointer() -> InMemorySaver:
    state_types = [Session, UserMessage, Commit, SessionSummary, SessionRecap]
    allowed = [(cls.__module__, cls.__name__) for cls in state_types]
    return InMemorySaver(serde=JsonPlusSerializer(allowed_msgpack_modules=allowed))


def ordered_summaries(state: RecapState) -> list[SessionSummary]:
    recaps = sorted(state.get("recaps", []), key=lambda recap: recap.session.started_at)
    return [recap.summary for recap in recaps]


def build_graph(
    summarizer: Runnable[Session, SessionSummary],
    writer: Runnable[DailyInput, str],
    ask_blockers: bool = False,
    checkpointer: BaseCheckpointSaver | None = None,
) -> CompiledStateGraph:
    def fan_out(state: RecapState) -> list[Send] | str:
        sessions = state.get("sessions", [])
        if not sessions:
            return "write_daily"
        return [Send("summarize_session", SummaryTask(session=s)) for s in sessions]

    def summarize_session(state: SummaryTask) -> RecapState:
        summary = summarizer.invoke(state["session"])
        return {"recaps": [SessionRecap(session=state["session"], summary=summary)]}

    def ask_human_for_blockers(state: RecapState) -> RecapState:
        tickets = list(dict.fromkeys(summary.ticket for summary in ordered_summaries(state)))
        answers: dict[str, str] = interrupt({"tickets": tickets})
        return {"blockers": {ticket: text for ticket, text in answers.items() if text.strip()}}

    def write_daily(state: RecapState) -> RecapState:
        summaries = ordered_summaries(state)
        if not summaries:
            return {"daily": NO_SESSIONS_DAILY}
        daily_input = DailyInput(summaries=summaries, blockers=state.get("blockers", {}))
        return {"daily": writer.invoke(daily_input)}

    builder = StateGraph(RecapState)
    builder.add_node("summarize_session", summarize_session)
    builder.add_node("write_daily", write_daily)
    builder.add_conditional_edges(START, fan_out, ["summarize_session", "write_daily"])
    if ask_blockers:
        builder.add_node("ask_blockers", ask_human_for_blockers)
        builder.add_edge("summarize_session", "ask_blockers")
        builder.add_edge("ask_blockers", "write_daily")
    else:
        builder.add_edge("summarize_session", "write_daily")
    builder.add_edge("write_daily", END)
    return builder.compile(checkpointer=checkpointer, name="recap-agent")


def build_default_graph(
    model: str | None = None,
    ask_blockers: bool = False,
    checkpointer: BaseCheckpointSaver | None = None,
) -> CompiledStateGraph:
    chat_model = make_model(model)
    return build_graph(
        build_summarizer(chat_model), build_writer(chat_model), ask_blockers, checkpointer
    )
