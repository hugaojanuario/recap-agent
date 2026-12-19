# recap-agent

Agente que lê as sessões do Claude Code do último dia útil e gera o resumo da daily: o que foi feito, status, próximo passo e bloqueios de cada chamado.

Projeto de aprendizado de AI Engineering: LangGraph, saída estruturada, evals e observabilidade.

## Modo de trabalho (aprendizado)

O dono do repositório está aprendendo. Codamos juntos, uma etapa por vez.

- Trabalhe em UMA fase por vez (ver "Fases"). Não adiante fases futuras.
- Antes de codar, explique em poucas linhas o conceito da etapa e o plano (arquivos que vai criar ou alterar). Espere aprovação.
- Faça mudanças pequenas e fáceis de revisar. Prefira vários passos curtos a um passo grande.
- Explique decisões não óbvias em 1–2 frases. Não escreva comentários óbvios no código.
- Não adicione dependências sem perguntar.
- Faça um commit separado ao concluir cada etapa (depois que testes, lint e tipos passarem), sem esperar eu pedir. Use Conventional Commits em português (ex.: `chore: configura pytest`). Sem linha `Co-Authored-By` nem outra atribuição ao Claude: o autor é só eu. Não faça push.
- Ao concluir uma etapa: diga como rodar e testar e sugira 1–2 leituras oficiais sobre o conceito. Peça para eu escrever a nota em `docs/learning/NN-tema.md`; você só revisa.

## Stack

- Python 3.12+ com uv
- LangGraph + `langchain-google-genai` (Gemini)
- Pydantic para saídas estruturadas
- pytest, ruff, pyright
- Tracing: LangSmith (já vem com o `langchain-core`, sem dependência extra; opcional via `.env`)

## Comandos

```bash
uv sync
uv run pytest
uv run ruff check . && uv run ruff format .
uv run pyright
```

## Estrutura

```
src/recap_agent/
  sessions.py    # leitura e filtro dos JSONL do Claude Code (sem LLM)
  git_log.py     # commits do autor durante cada sessão
  llm.py         # fábrica do modelo Gemini
  summarize.py   # resumo estruturado de uma sessão (map)
  daily.py       # texto final da daily (reduce)
  graph.py       # grafo LangGraph: map-reduce + interrupt para bloqueios
  judge.py       # LLM-as-judge de fidelidade
  metrics.py     # cobertura de chamados
  evaluation.py  # casos de eval, execução e relatório por modelo
  cli.py         # comando recap-agent
evals/
  dataset/       # gabarito real (NÃO versionado)
  example/       # caso sintético que roda contra tests/fixtures
  results/       # resultados dos evals (NÃO versionado)
  run_evals.py
tests/
  fixtures/      # sessões sintéticas para testes
docs/learning/   # notas de aprendizado, uma por fase
```

## Fases

0. **Setup**: projeto uv, lint, tipos, testes e uma primeira chamada ao Gemini.
1. **Parser (sem LLM)**: ler `~/.claude/projects/**/*.jsonl`, investigar o formato, descobrir onde fica o nome da sessão (nome do chamado) e filtrar as sessões do último dia útil. Extrair mensagens do usuário, arquivos alterados e horários. Opcional: commits do dia via `git log`.
2. **Resumo de uma sessão**: prompt + saída estruturada com Pydantic (feito, status, próximo passo, bloqueio).
3. **Evals v1**: dataset com as dailies reais + métrica de cobertura (todos os chamados do dia apareceram?).
4. **Grafo LangGraph**: map (um resumo por sessão) → reduce (texto final da daily).
5. **Evals v2**: LLM-as-judge para fidelidade (nada inventado) + tracing.
6. **Iteração**: melhorar prompts e trocar modelos guiado pelas métricas; comparar custo, latência e qualidade.
7. **Human-in-the-loop e CLI**: perguntar bloqueios que não aparecem nas sessões e entregar o comando final.

## Estado atual

Atualize esta seção ao fim de cada etapa.

- **Fases 0 a 7: concluídas.** Rode `uv run recap-agent` (ver README).
- **Decisões tomadas:**
  - Mensagem humana = `type: "user"` com `message.content` em texto e `origin.kind == "human"` (ou sem `origin` e sem tags de comando). Sessões com `entrypoint` `sdk*` são automáticas e ficam de fora.
  - Nome do chamado: `custom-title` (`/rename`) > `ai-title` > `summary` > primeira mensagem.
  - `<pasted_content>` e blocos de código nas mensagens são trocados por marcadores antes de ir ao LLM.
  - Timestamps vêm em UTC; o "dia" usa o fuso local (ou `--tz`).
  - Arquivos alterados do transcript são incompletos (edições via Bash não aparecem); por isso os commits do `git log` entram no resumo.
- **Pendências:**
  - Validar no PC do trabalho com sessões reais (`uv run recap-agent --dry-run` primeiro).
  - Montar `evals/dataset/` com dailies reais e rodar `uv run python evals/run_evals.py`.
  - Escrever as notas em `docs/learning/`.

## Regras de dados (obrigatório)

- Os transcripts contêm código da empresa. NUNCA envie blocos de código ou saídas de tools para o LLM. Envie só mensagens do usuário, nomes de arquivos, mensagens de commit e horários.
- `evals/dataset/` e qualquer dado real ficam no `.gitignore`. Testes usam apenas fixtures sintéticas em `tests/fixtures/`.
- Chaves de API só via `.env`, que fica no `.gitignore`.
