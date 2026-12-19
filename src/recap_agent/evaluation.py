import json
from collections.abc import Callable
from datetime import date, tzinfo
from pathlib import Path

from pydantic import BaseModel

from recap_agent.git_log import attach_commits
from recap_agent.judge import FaithfulnessVerdict
from recap_agent.metrics import CoverageResult, ticket_coverage
from recap_agent.sessions import Session, load_sessions

DATASET_DIR = Path("evals/dataset")

Generator = Callable[[list[Session]], str]
Judge = Callable[[list[Session], str], FaithfulnessVerdict]


class EvalCase(BaseModel):
    day: date
    tickets: list[str]
    reference: str | None = None


class CaseResult(BaseModel):
    day: date
    sessions: int
    output: str
    coverage: CoverageResult
    faithfulness: FaithfulnessVerdict | None = None


def load_cases(dataset_dir: Path) -> list[EvalCase]:
    return [
        EvalCase.model_validate(json.loads(path.read_text(encoding="utf-8")))
        for path in sorted(dataset_dir.glob("*.json"))
    ]


def run_case(
    case: EvalCase,
    generate: Generator,
    projects_dir: Path,
    tz: tzinfo | None = None,
    judge: Judge | None = None,
) -> CaseResult:
    sessions = attach_commits(load_sessions(case.day, projects_dir, tz))
    output = generate(sessions)
    return CaseResult(
        day=case.day,
        sessions=len(sessions),
        output=output,
        coverage=ticket_coverage(case.tickets, output),
        faithfulness=judge(sessions, output) if judge and sessions else None,
    )
