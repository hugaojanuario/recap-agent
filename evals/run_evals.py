import argparse
from pathlib import Path
from zoneinfo import ZoneInfo

from recap_agent.evaluation import DATASET_DIR, load_cases, run_case
from recap_agent.git_log import attach_commits
from recap_agent.graph import build_default_graph
from recap_agent.sessions import DEFAULT_PROJECTS_DIR, Session


def main() -> None:
    parser = argparse.ArgumentParser(description="Roda os evals do recap-agent")
    parser.add_argument("--dataset", type=Path, default=DATASET_DIR)
    parser.add_argument("--projects-dir", type=Path, default=DEFAULT_PROJECTS_DIR)
    parser.add_argument("--tz", type=ZoneInfo, default=None)
    parser.add_argument("--model", default=None)
    args = parser.parse_args()

    graph = build_default_graph(args.model)

    def generate(sessions: list[Session]) -> str:
        return graph.invoke({"sessions": attach_commits(sessions)})["daily"]

    cases = load_cases(args.dataset)
    if not cases:
        raise SystemExit(f"Nenhum caso em {args.dataset}")

    results = [run_case(case, generate, args.projects_dir, args.tz) for case in cases]
    for result in results:
        missing = ", ".join(result.coverage.missing) or "-"
        print(
            f"{result.day}  sessões={result.sessions}  "
            f"cobertura={result.coverage.score:.0%}  faltando={missing}"
        )
    average = sum(result.coverage.score for result in results) / len(results)
    print(f"\nCobertura média: {average:.0%} em {len(results)} dia(s)")


if __name__ == "__main__":
    main()
