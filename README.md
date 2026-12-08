# AsmWebIR

LLM decompilation by forward edits: a lifter turns an ELF x86-64 (SysV) binary into a typed, hole-bearing IR plus certain *premises*; LLM agents add labelled *claims* to an append-only knowledge store; contradictions become *nogoods* with instruction witnesses; *webs* make one claim apply everywhere it must agree.

Design and formal rules: `asmwebir-full.pdf` and the Obsidian vault `../../kb/` (start at `kb/Home.md`).

```sh
uv pip install --python .venv/bin/python -e '.[dev]'
./tools/build_fixtures.sh          # pinned GCC in Docker
.venv/bin/pytest
```

<!-- | Benchmark file | Purpose |
|---|---|
| [benchmark/README.md](benchmark/README.md) | Research protocol: comparison conditions, experiment design, scoring, and remaining work. |
| [benchmark/LAUNCH.md](benchmark/LAUNCH.md) | How to prepare and launch model trials, configure REA, and check the setup. |
| [benchmark/EVALUATE.md](benchmark/EVALUATE.md) | How to compile and test recovered C, calculate behavioral accuracy, and read reports. |
| [benchmark/TYPE_METRICS.md](benchmark/TYPE_METRICS.md) | Type matching rules, metric denominators, DWARF reference requirements, and limitations. |
| [benchmark/skills/webasmir-recovery/SKILL.md](benchmark/skills/webasmir-recovery/SKILL.md) | Guidance given to models using the WebAsmIR MCP tools. |
| [benchmark/prompts/launch.md](benchmark/prompts/launch.md) | Task prompt used by the current model launcher. |
| [benchmark/prompts/task.md](benchmark/prompts/task.md) | Proposed task prompt for the broader research protocol. |
| [benchmark/reports/tiny-gpt-6.1-sol-2026-11-15.md](benchmark/reports/tiny-gpt-6.1-sol-2026-11-15.md) | Tiny-example results, source/type comparisons, signedness explanation, and token/time measurements. |
| [benchmark/run_models.sh](benchmark/run_models.sh) | Script that launches model trials. |
| [benchmark/evaluate_models.sh](benchmark/evaluate_models.sh) | Script that evaluates submitted C and type predictions. | -->

## MCP server and LLM re-typing runs

`asmwebir-mcp` serves the section 16 tools (`open_binary`, `list_functions`, `view`, `claim`,
`retract`, `why`, `list_holes`, `list_nogoods`, `list_claims`, `blast`, `complete`) and the section 25
draft tools (`draft_open`, `draft_view`, `draft_edit`, `draft_submit`, `draft_close`) over stdio.
Views are structured (`while`/`if`) where the rewrite library applies, flat otherwise. Besides type
and name claims, `dead @addr of f` hides a statement (needs evidence) and `raise @addr of f = <C>`
replaces a value by a C expression (proved by z3 or tested; undefined behaviour refutes it).
With `ASMWEBIR_LOG_DIR` set, each opened binary gets an append-only claim log there.

```sh
.venv/bin/pytest tests/test_mcp.py            # the server over real stdio
claude mcp add asmwebir -- "$PWD/.venv/bin/asmwebir-mcp"   # Claude Code
omp                                           # oh-my-pi: picks up .omp/mcp.json in this folder
```

A re-typing run lets an LLM in oh-my-pi recover the types of one binary through these tools only
(built-in tools off, so it cannot read the source):

```sh
tools/omp_retype.sh hand_example/tiny.O0.stripped commandcode/Qwen/Qwen3.8-27B
```

The run directory `results/omp/<binary>-<ts>/` holds the event stream (`events.jsonl`), the
final answer (`answer.md`) and the claim log (`log/*.sqlite`). The agent's prompt is
`tools/retype_prompt.md`.

To re-type a whole directory of stripped binaries (default: the O0 samples) and get the
re-typed IR of each one:

```sh
.venv/bin/python tools/omp_retype_dir.py                                  # tests/fixtures/samples/bin/O0
.venv/bin/python tools/omp_retype_dir.py tests/fixtures/samples/bin/O0 --only 05_anon_union --jobs 2
```

Each binary gets `results/omp/<dir>-<ts>/<name>/` with the same files plus
`ir.retyped.txt`: the logged claims and retractions replayed on a fresh session, then every
function's view. The agent only sees a private copy of the stripped binary, not its
`.dbg`/`.elf` twins. `summary.md` has one row per binary: cost, tool calls, claims,
retractions, nogoods, open holes before and after.
