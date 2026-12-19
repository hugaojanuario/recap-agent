import json
import time
from collections.abc import Callable
from datetime import date, tzinfo
from pathlib import Path

from langchain_core.callbacks import get_usage_metadata_callback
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
    latency_s: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0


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
    started = time.perf_counter()
    with get_usage_metadata_callback() as usage:
        output = generate(sessions)
    latency_s = time.perf_counter() - started
    return CaseResult(
        day=case.day,
        sessions=len(sessions),
        output=output,
        coverage=ticket_coverage(case.tickets, output),
        faithfulness=judge(sessions, output) if judge and sessions else None,
        latency_s=latency_s,
        input_tokens=sum(u["input_tokens"] for u in usage.usage_metadata.values()),
        output_tokens=sum(u["output_tokens"] for u in usage.usage_metadata.values()),
    )


class ModelReport(BaseModel):
    model: str
    results: list[CaseResult]

    @property
    def coverage(self) -> float:
        return sum(r.coverage.score for r in self.results) / len(self.results)

    @property
    def faithfulness(self) -> float | None:
        scores = [r.faithfulness.score for r in self.results if r.faithfulness]
        return sum(scores) / len(scores) if scores else None

    @property
    def latency_s(self) -> float:
        return sum(r.latency_s for r in self.results) / len(self.results)

    @property
    def input_tokens(self) -> int:
        return sum(r.input_tokens for r in self.results)

    @property
    def output_tokens(self) -> int:
        return sum(r.output_tokens for r in self.results)

    def cost_usd(self, input_price: float, output_price: float) -> float:
        return (self.input_tokens * input_price + self.output_tokens * output_price) / 1_000_000
