import argparse
import sys
import uuid
from collections.abc import Callable
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo

from langchain_core.runnables import RunnableConfig
from langgraph.types import Command

from recap_agent.git_log import attach_commits
from recap_agent.graph import build_default_graph, make_checkpointer
from recap_agent.sessions import DEFAULT_PROJECTS_DIR, Session, last_business_day, load_sessions
from recap_agent.summarize import session_digest

Ask = Callable[[str], str]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="recap-agent", description="Gera a daily a partir das sessões do Claude Code"
    )
    parser.add_argument("--date", type=date.fromisoformat, help="Dia (padrão: último dia útil)")
    parser.add_argument("--projects-dir", type=Path, default=DEFAULT_PROJECTS_DIR)
    parser.add_argument("--tz", type=ZoneInfo, default=None, help="Fuso, ex.: America/Sao_Paulo")
    parser.add_argument("--model", default=None)
    parser.add_argument("--no-ask", action="store_true", help="Não pergunta bloqueios")
    parser.add_argument("--no-commits", action="store_true", help="Ignora o git log")
    parser.add_argument(
        "--dry-run", action="store_true", help="Mostra o que seria enviado ao LLM e sai"
    )
    return parser.parse_args(argv)


def collect_blockers(tickets: list[str], ask: Ask) -> dict[str, str]:
    print("\nAlgum bloqueio que não aparece nas sessões? (Enter para nenhum)")
    return {ticket: ask(f"  {ticket}: ").strip() for ticket in tickets}


def load_day(args: argparse.Namespace, day: date) -> list[Session]:
    sessions = load_sessions(day, args.projects_dir, args.tz)
    return sessions if args.no_commits else attach_commits(sessions)


def generate_daily(sessions: list[Session], args: argparse.Namespace, ask: Ask) -> str:
    ask_blockers = not args.no_ask and sys.stdin.isatty()
    graph = build_default_graph(args.model, ask_blockers, make_checkpointer())
    config: RunnableConfig = {"configurable": {"thread_id": str(uuid.uuid4())}}

    result = graph.invoke({"sessions": sessions}, config)
    while "__interrupt__" in result:
        [pending] = result["__interrupt__"]
        answers = collect_blockers(pending.value["tickets"], ask)
        result = graph.invoke(Command(resume=answers), config)
    return result["daily"]


def main(argv: list[str] | None = None, ask: Ask = input) -> None:
    args = parse_args(argv)
    day = args.date or last_business_day(date.today())
    sessions = load_day(args, day)

    if args.dry_run:
        print(f"{len(sessions)} sessão(ões) em {day:%d/%m/%Y}\n")
        print("\n\n---\n\n".join(session_digest(session) for session in sessions))
        return

    print(f"Gerando a daily de {day:%d/%m/%Y} a partir de {len(sessions)} sessão(ões)...")
    print(f"\n{generate_daily(sessions, args, ask)}")
