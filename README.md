# recap-agent

LangGraph agent that turns your Claude Code sessions into a daily standup recap, with evals for coverage and faithfulness.

It reads the sessions of the last business day from `~/.claude/projects`, summarizes each one with Gemini (map), asks you about blockers that do not show up in the sessions (human-in-the-loop) and writes the final daily (reduce).

```
sessions.jsonl ─► parser ─► summarize_session (one per session, in parallel) ─► ask_blockers ─► write_daily
                  + git log
```

## Privacy

Session transcripts can contain company code. Only these fields are ever sent to the LLM: your own typed messages (with pasted content and code blocks redacted), file names, commit messages and timestamps. Tool calls, tool outputs and assistant replies never leave your machine. Run `recap-agent --dry-run` to see exactly what would be sent.

## Setup

```bash
uv sync
cp .env.example .env   # set GOOGLE_API_KEY (https://aistudio.google.com)
```

## Usage

```bash
uv run recap-agent                          # last business day, asks about blockers
uv run recap-agent --date 2026-12-08        # a specific day
uv run recap-agent --no-ask                 # no questions
uv run recap-agent --dry-run                # print what would be sent to the LLM
uv run recap-agent --tz America/Sao_Paulo   # timezone used to define "the day"
```

Name your sessions with `/rename ABC-123 short description` in Claude Code: the custom title is used as the ticket name.

## Evals

Each file in `evals/dataset/` (git-ignored, real data) is one day:

```json
{"day": "2026-12-08", "tickets": ["ABC-123", "ABC-456"], "reference": "optional real daily text"}
```

```bash
uv run python evals/run_evals.py                                      # coverage + LLM-as-judge faithfulness
uv run python evals/run_evals.py --models gemini-3.5-flash-lite,other  # compare models
uv run python evals/run_evals.py --price-input 0.1 --price-output 0.4 # cost in USD per 1M tokens
uv run python evals/run_evals.py --dataset evals/example --projects-dir tests/fixtures/projects --tz UTC
```

Metrics:

- **coverage**: share of the expected tickets that appear in the daily.
- **faithfulness**: share of the daily's claims supported by the sessions, judged by an LLM.
- **latency, tokens and cost** of the generation (the judge is not counted).

Results are saved to `evals/results/` (git-ignored).

## Tracing

Set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` in `.env` to trace every run in LangSmith. Traces contain the same redacted data that is sent to the LLM.

## Development

```bash
uv run pytest
uv run ruff check . && uv run ruff format .
uv run pyright
```
