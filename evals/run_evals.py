import argparse
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from recap_agent.evaluation import DATASET_DIR, ModelReport, load_cases, run_case
from recap_agent.graph import build_default_graph
from recap_agent.judge import FaithfulnessVerdict, JudgeInput, build_judge
from recap_agent.llm import make_model, model_name
from recap_agent.sessions import DEFAULT_PROJECTS_DIR, Session

RESULTS_DIR = Path("evals/results")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Roda os evals do recap-agent")
    parser.add_argument("--dataset", type=Path, default=DATASET_DIR)
    parser.add_argument("--projects-dir", type=Path, default=DEFAULT_PROJECTS_DIR)
    parser.add_argument("--tz", type=ZoneInfo, default=None)
    parser.add_argument("--models", default=None, help="Modelos separados por vírgula")
    parser.add_argument("--judge-model", default=None)
    parser.add_argument("--no-judge", action="store_true")
    parser.add_argument("--price-input", type=float, default=0.0, help="USD por 1M tokens")
    parser.add_argument("--price-output", type=float, default=0.0, help="USD por 1M tokens")
    return parser.parse_args()


def evaluate_model(model: str, args: argparse.Namespace) -> ModelReport:
    graph = build_default_graph(model)
    judge_runnable = build_judge(make_model(args.judge_model))

    def generate(sessions: list[Session]) -> str:
        return graph.invoke({"sessions": sessions})["daily"]

    def judge(sessions: list[Session], daily: str) -> FaithfulnessVerdict:
        return judge_runnable.invoke(JudgeInput(sessions=sessions, daily=daily))

    results = [
        run_case(case, generate, args.projects_dir, args.tz, None if args.no_judge else judge)
        for case in load_cases(args.dataset)
    ]
    return ModelReport(model=model, results=results)


def print_report(report: ModelReport, args: argparse.Namespace) -> None:
    print(f"\n== {report.model}")
    for result in report.results:
        missing = ", ".join(result.coverage.missing) or "-"
        line = (
            f"{result.day}  sessões={result.sessions}  cobertura={result.coverage.score:.0%}  "
            f"faltando={missing}  latência={result.latency_s:.1f}s"
        )
        if result.faithfulness:
            line += f"  fidelidade={result.faithfulness.score:.0%}"
        print(line)
        for claim in result.faithfulness.unsupported_claims if result.faithfulness else []:
            print(f"    sem suporte: {claim}")

    faithfulness = report.faithfulness
    print(
        f"cobertura={report.coverage:.0%}  "
        f"fidelidade={'-' if faithfulness is None else f'{faithfulness:.0%}'}  "
        f"latência média={report.latency_s:.1f}s  "
        f"tokens={report.input_tokens}+{report.output_tokens}  "
        f"custo=US${report.cost_usd(args.price_input, args.price_output):.4f}"
    )


def save_reports(reports: list[ModelReport]) -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / f"{datetime.now():%Y%m%d-%H%M%S}.json"
    payload = "[" + ",".join(report.model_dump_json() for report in reports) + "]"
    path.write_text(payload, encoding="utf-8")
    return path


def main() -> None:
    args = parse_args()
    if not load_cases(args.dataset):
        raise SystemExit(f"Nenhum caso em {args.dataset}")

    models = args.models.split(",") if args.models else [model_name()]
    reports = [evaluate_model(model.strip(), args) for model in models]
    for report in reports:
        print_report(report, args)
    print(f"\nResultados salvos em {save_reports(reports)}")


if __name__ == "__main__":
    main()
