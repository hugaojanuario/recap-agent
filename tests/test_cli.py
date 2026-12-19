from pathlib import Path

import pytest

from recap_agent.cli import collect_blockers, main, parse_args

FIXTURES = Path(__file__).parent / "fixtures" / "projects"


def test_parse_args_defaults() -> None:
    args = parse_args([])

    assert args.date is None
    assert not args.no_ask
    assert not args.dry_run


def test_dry_run_prints_only_digests(capsys: pytest.CaptureFixture[str]) -> None:
    main(
        [
            "--date",
            "2026-12-08",
            "--projects-dir",
            str(FIXTURES),
            "--tz",
            "UTC",
            "--no-commits",
            "--dry-run",
        ]
    )

    output = capsys.readouterr().out
    assert output.startswith("2 sessão(ões) em 08/12/2026")
    assert "Título da sessão: ABC-123 corrigir login" in output
    assert "secret" not in output.lower()


def test_collect_blockers_asks_each_ticket() -> None:
    answers = iter(["sem acesso", ""])

    blockers = collect_blockers(["ABC-1", "ABC-2"], lambda prompt: next(answers))

    assert blockers == {"ABC-1": "sem acesso", "ABC-2": ""}
