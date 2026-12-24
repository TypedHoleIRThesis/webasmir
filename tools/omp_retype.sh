#!/usr/bin/env bash
# Re-typing run: an LLM in oh-my-pi (omp) recovers the types of one binary through
# the asmwebir MCP server only. Built-in tools are off (no shell, no file reads),
# so the agent cannot read the C source or the debug build.
#
#   tools/omp_retype.sh [binary] [model]
#   tools/omp_retype.sh hand_example/tiny.O0.stripped commandcode/Qwen/Qwen3.8-27B
#
# Environment:
#   OMP_THINKING   thinking level (default: medium)
#   OMP_MAX_TIME   wall-clock limit (default: 30m)
#
# Each run gets its own directory results/omp/<binary>-<ts>/:
#   .omp/mcp.json   the MCP config of the run: asmwebir, plus every server of your
#                   user config (~/.omp/agent/mcp.json) disabled by name, so the agent
#                   sees only the asmwebir tools (a project entry overrides a user one)
#   events.jsonl    the omp event stream (every tool call and result)
#   answer.md       the agent's final answer
#   log/*.sqlite    the claim log written by the MCP server (claims, retractions, nogoods)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ARG="${1:-$ROOT/hand_example/tiny.O0.stripped}"
BIN="$(cd "$(dirname "$ARG")" && pwd)/$(basename "$ARG")"
MODEL="${2:-commandcode/Qwen/Qwen3.8-27B}"
RUN="$ROOT/results/omp/$(basename "$BIN")-$(date +%Y%m%d-%H%M%S)"

[ -x "$ROOT/.venv/bin/asmwebir-mcp" ] || { echo "missing .venv: uv venv && uv pip install --python .venv/bin/python -e '.[dev]'" >&2; exit 1; }
[ -f "$BIN" ] || { echo "no such binary: $BIN" >&2; exit 1; }
mkdir -p "$RUN/.omp" "$RUN/log"

"$ROOT/.venv/bin/python" - "$ROOT" "$RUN" <<'EOF'
import json, os, sys
root, run = sys.argv[1:]
servers = {"asmwebir": {"type": "stdio", "command": f"{root}/.venv/bin/asmwebir-mcp", "cwd": root,
                        "env": {"ASMWEBIR_LOG_DIR": f"{run}/log"}, "timeout": 600000}}
user = os.path.expanduser("~/.omp/agent/mcp.json")
if os.path.exists(user):
    for name in json.load(open(user)).get("mcpServers", {}):
        servers.setdefault(name, {"enabled": False})  # names only: nothing secret is copied
json.dump({"mcpServers": servers}, open(f"{run}/.omp/mcp.json", "w"), indent=1)
EOF

cd "$RUN"
export OMP_MCP_STARTUP_TIMEOUT_MS=0     # wait for the MCP server before the first turn
export OMP_MCP_REQUIRE_READY=1          # fail instead of running without the tools

# stdin from /dev/null: print mode otherwise waits for piped input
omp -p --mode json \
  --model "$MODEL" \
  --thinking "${OMP_THINKING:-medium}" \
  --tools '' --only-mcp asmwebir --no-lsp \
  --no-skills --no-rules --no-context-files \
  --auto-approve \
  --max-time "${OMP_MAX_TIME:-30m}" \
  --system-prompt "$(cat "$ROOT/tools/retype_prompt.md")" \
  "Recover the types of the binary at $BIN. Start with open_binary(\"$BIN\")." \
  < /dev/null > events.jsonl

# the last assistant text of the event stream
"$ROOT/.venv/bin/python" - events.jsonl > answer.md <<'EOF' || true
import json, sys

def texts(o):
    if isinstance(o, dict):
        if o.get("role") == "assistant" and isinstance(o.get("content"), list):
            t = "".join(p.get("text", "") for p in o["content"] if isinstance(p, dict) and p.get("type") == "text")
            if t.strip():
                yield t
        for v in o.values():
            yield from texts(v)
    elif isinstance(o, list):
        for v in o:
            yield from texts(v)

last = ""
for line in open(sys.argv[1]):
    try:
        for t in texts(json.loads(line)):
            last = t
    except ValueError:
        pass
print(last)
EOF

echo "run:    $RUN"
echo "answer: $RUN/answer.md"
ls "$RUN"/log/*.sqlite 2>/dev/null | sed 's/^/claims: /'
