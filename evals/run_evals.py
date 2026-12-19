import argparse
from pathlib import Path
from zoneinfo import ZoneInfo

from recap_agent.evaluation import DATASET_DIR, load_cases, run_case
from recap_agent.graph import build_default_graph
from recap_agent.judge import FaithfulnessVerdict, JudgeInput, build_judge
from recap_agent.llm import make_model
from recap_agent.sessions import DEFAULT_PROJECTS_DIR, Session


def main() -> None:
    parser = argparse.ArgumentParser(description="Roda os evals do recap-agent")
    parser.add_argument("--dataset", type=Path, default=DATASET_DIR)
    parser.add_argument("--projects-dir", type=Path, default=DEFAULT_PROJECTS_DIR)
    parser.add_argument("--tz", type=ZoneInfo, default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--judge-model", default=None)
    parser.add_argument("--no-judge", action="store_true")
    args = parser.parse_args()

    graph = build_default_graph(args.model)

    def generate(sessions: list[Session]) -> str:
        return graph.invoke({"sessions": sessions})["daily"]

    judge_runnable = build_judge(make_model(args.judge_model or args.model))

    def judge(sessions: list[Session], daily: str) -> FaithfulnessVerdict:
        return judge_runnable.invoke(JudgeInput(sessions=sessions, daily=daily))

    cases = load_cases(args.dataset)
    if not cases:
        raise SystemExit(f"Nenhum caso em {args.dataset}")

    results = [
        run_case(case, generate, args.projects_dir, args.tz, None if args.no_judge else judge)
        for case in cases
    ]
    for result in results:
        missing = ", ".join(result.coverage.missing) or "-"
        line = (
            f"{result.day}  sessões={result.sessions}  "
            f"cobertura={result.coverage.score:.0%}  faltando={missing}"
        )
        if result.faithfulness:
            line += f"  fidelidade={result.faithfulness.score:.0%}"
        print(line)
        if result.faithfulness:
            for claim in result.faithfulness.unsupported_claims:
                print(f"    sem suporte: {claim}")

    coverage = sum(result.coverage.score for result in results) / len(results)
    print(f"\nCobertura média: {coverage:.0%} em {len(results)} dia(s)")
    judged = [result.faithfulness.score for result in results if result.faithfulness]
    if judged:
        print(f"Fidelidade média: {sum(judged) / len(judged):.0%}")


if __name__ == "__main__":
    main()
