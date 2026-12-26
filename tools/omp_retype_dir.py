#!/usr/bin/env python3
"""Batch re-typing: an LLM in oh-my-pi (omp) re-types every stripped binary of a
directory through the asmwebir MCP server, then the final typed IR is rebuilt
from the claim log.

    .venv/bin/python tools/omp_retype_dir.py                       # samples/bin/O0, Qwen3.8-27B
    .venv/bin/python tools/omp_retype_dir.py tests/fixtures/samples/bin/O0 \
        --model commandcode/Qwen/Qwen3.8-27B --only 05_anon_union,07_singly_linked_list

For each binary the agent runs once, with omp's built-in tools off and every other
MCP server disabled, so it only sees the asmwebir tools. It gets a private copy of
the stripped binary inside its run directory, so the `.dbg` / `.elf` twins next to
the original are not reachable by a path it can see. The agent's claims and
retractions land in the server's claim log (ASMWEBIR_LOG_DIR); after the run they
are replayed in order on a fresh Session (lifting is deterministic, so claim ids
must come out identical; any mismatch is reported) and every function's view is
written out. That view is the re-typed IR.

Layout (one directory per batch):
    results/omp/<dir-name>-<ts>/
      summary.md, summary.json         one row per binary
      <name>/
        input/<name>.stripped          the copy the agent opened
        .omp/mcp.json                  the run's MCP config
        events.jsonl                   omp event stream (every tool call and result)
        omp.stderr.log                 omp diagnostics
        answer.md                      the agent's final answer
        log/*.sqlite                   claim log (claims, retractions, nogoods)
        ir.retyped.txt                 final IR: claims, nogoods, then every function's view
        replay.log                     engine output while replaying (debug prints)
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import contextlib
import gc
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = ROOT / "tests/fixtures/samples/bin/O0"
DEFAULT_MODEL = "commandcode/Qwen/Qwen3.8-27B"  # there is no Qwen3.7-27B in `omp models`
PROMPT = ROOT / "tools/retype_prompt.md"
SERVER = ROOT / ".venv/bin/asmwebir-mcp"


@dataclass
class Row:
    name: str
    exit_code: int | None = None
    seconds: float = 0.0
    model_s: float = 0.0  # time the model spent producing responses
    tools_s: float = 0.0  # time from each response to its last tool result (MCP server, engine)
    cost_usd: float = 0.0
    tool_calls: int = 0
    tool_errors: int = 0
    claims: int = 0
    retractions: int = 0
    nogoods: int = 0
    functions: int = 0
    holes_before: int = 0
    holes_after: int = 0
    replay_mismatches: list[str] = field(default_factory=list)
    error: str = ""


# -- omp run ---------------------------------------------------------------------------

def write_mcp_config(run: Path) -> None:
    """asmwebir only; every server of the user's config is disabled by name (no secrets copied)."""
    servers: dict = {"asmwebir": {"type": "stdio", "command": str(SERVER), "cwd": str(ROOT),
                                  "env": {"ASMWEBIR_LOG_DIR": str(run / "log")}, "timeout": 600000}}
    user = Path.home() / ".omp/agent/mcp.json"
    if user.exists():
        for name in json.loads(user.read_text()).get("mcpServers", {}):
            servers.setdefault(name, {"enabled": False})
    (run / ".omp").mkdir(parents=True, exist_ok=True)
    (run / ".omp/mcp.json").write_text(json.dumps({"mcpServers": servers}, indent=1))


def run_omp(binary: Path, run: Path, a: argparse.Namespace) -> tuple[int, float]:
    (run / "input").mkdir(parents=True, exist_ok=True)
    (run / "log").mkdir(exist_ok=True)
    target = run / "input" / binary.name
    shutil.copy2(binary, target)
    write_mcp_config(run)
    cmd = ["omp", "-p", "--mode", "json", "--model", a.model, "--thinking", a.thinking,
           # omp >= 19.8: --no-tools also drops MCP, so turn the built-ins off with an empty
           # --tools list and keep only the asmwebir server (omp still adds report_issue)
           "--tools", "", "--only-mcp", "asmwebir", "--no-lsp",
           "--no-skills", "--no-rules", "--no-context-files", "--no-extensions",
           "--auto-approve", "--max-time", a.max_time,
           "--system-prompt", PROMPT.read_text(),
           f'Recover the types of the binary at {target}. Start with open_binary("{target}").']
    if a.max_cost:
        cmd[cmd.index("--max-time"):cmd.index("--max-time")] = ["--max-cost", str(a.max_cost)]
    env = dict(os.environ, OMP_MCP_STARTUP_TIMEOUT_MS="0",  # wait for the server before the first turn
               OMP_MCP_REQUIRE_READY="1")                     # fail instead of running without tools
    t = time.monotonic()
    print(f"{binary.stem:<24} started", flush=True)
    with open(run / "events.jsonl", "w") as out, open(run / "omp.stderr.log", "w") as err:
        # stdin from /dev/null: print mode otherwise waits for piped input
        proc = subprocess.Popen(cmd, cwd=run, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err)
        tally = _Tally(run / "events.jsonl")
        while True:
            try:
                code = proc.wait(timeout=a.progress)
                break
            except subprocess.TimeoutExpired:
                tally.update()
                print(f"{binary.stem:<24} running {(time.monotonic() - t) / 60:4.1f} min, "
                      f"{tally.tools} tool calls ({tally.claims} claims), ${tally.cost:.4f}", flush=True)
    return code, time.monotonic() - t


class _Tally:
    """Incremental reader of a growing omp event stream: tool calls, claims, cost so far."""

    def __init__(self, path: Path):
        self.path, self.pos, self.rest = path, 0, b""
        self.tools = self.claims = 0
        self.cost = 0.0

    def update(self) -> None:
        with self.path.open("rb") as f:
            f.seek(self.pos)
            data = self.rest + f.read()
            self.pos = f.tell()
        *lines, self.rest = data.split(b"\n")
        for line in lines:
            if b'"tool_execution_end"' not in line and b'"message_end"' not in line:
                continue  # skip the streaming deltas without parsing them
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("type") == "tool_execution_end":
                self.tools += 1
                self.claims += ev.get("toolName", "").endswith("_claim") and not ev.get("isError")
            elif ev.get("type") == "message_end":
                self.cost += (((ev.get("message") or {}).get("usage") or {}).get("cost") or {}).get("total", 0.0)


def read_events(path: Path, row: Row) -> str:
    """Fill cost/tool counts and model/tool time into `row`; return the last non-empty
    assistant text. Model time is the sum of the responses' durations. Tool time is, for
    each response, the span from its end to its last tool result: tools of one response
    may run concurrently, so their own durations would overcount."""
    answer = ""
    calls_from = last_result = None  # end of the latest response, time of its latest tool result

    def close_batch() -> None:
        if calls_from is not None and last_result is not None:
            row.tools_s += max(0.0, last_result - calls_from) / 1000
    for line in path.open():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        kind = ev.get("type")
        if kind == "tool_execution_end":
            row.tool_calls += 1
            row.tool_errors += bool(ev.get("isError"))
        elif kind == "message_end":
            msg = ev.get("message") or {}
            row.cost_usd += ((msg.get("usage") or {}).get("cost") or {}).get("total", 0.0)
            if msg.get("role") == "assistant":
                close_batch()
                start, end = msg.get("timestamp"), msg.get("completedAt")
                ms = msg.get("duration") or (end - start if start and end else 0)
                row.model_s += ms / 1000
                calls_from, last_result = end, None
            elif msg.get("role") == "toolResult" and msg.get("timestamp"):
                last_result = max(last_result or 0, msg["timestamp"])
            if msg.get("role") == "assistant" and isinstance(msg.get("content"), list):
                text = "".join(p.get("text", "") for p in msg["content"] if isinstance(p, dict) and p.get("type") == "text")
                if text.strip():
                    answer = text
    close_batch()
    return answer


# -- replay: the re-typed IR -----------------------------------------------------------

def claim_log(run: Path, binary_name: str) -> Path | None:
    logs = sorted((run / "log").glob(f"{binary_name}-*.sqlite"))
    return logs[-1] if logs else None


def replay(binary: Path, db: Path | None, run: Path, row: Row) -> str:
    """Re-apply the logged claims/retractions in order on a fresh Session; return the final IR.

    Runs on the calling thread from start to finish (egglog e-graphs are thread-bound),
    and collects the e-graph here too, so it is never dropped on another thread.
    """
    from asmwebir.session import Session

    with open(run / "replay.log", "w") as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
        s = Session(str(binary))
        fns = sorted(s.ks.prog.functions.values(), key=lambda f: f.addr)
        row.functions = len(fns)
        pr = s.printer()
        row.holes_before = sum(len(pr.holes_section(f)) for f in fns)
        entries = [] if db is None else sqlite3.connect(db).execute(
            "SELECT kind, payload FROM log ORDER BY seq").fetchall()
        for kind, payload in entries:
            p = json.loads(payload)
            if kind == "claim":
                out = s.claim(p["text"], p.get("rationale", ""), p.get("agent", "agent"))
                if not out.startswith(f"{p['id']} recorded"):
                    row.replay_mismatches.append(f"{p['id']} {p['text']!r}: {out.splitlines()[0]}")
            elif kind == "retract":
                s.retract(p["id"], p.get("reason", ""))
        row.claims = len(s.ks.claims)
        row.retractions = len(s.ks.retracted)
        row.nogoods = len(s.ks.nogoods)
        pr = s.printer()
        row.holes_after = sum(len(pr.holes_section(f)) for f in fns)
        parts = [f"# {binary.name} re-typed by {db.name if db else 'no claims'}",
                 "", "## claims", s.list_claims(), "", "## nogoods", s.list_nogoods(active_only=False), ""]
        for f in fns:
            parts += [s.view(f.name), ""]
        del s, pr
        gc.collect()  # the store's cycles hold the e-graph: free it on this (its own) thread
    return "\n".join(parts)


# -- batch -----------------------------------------------------------------------------

def summary_md(rows: list[Row], a: argparse.Namespace, src: Path) -> str:
    head = ["binary", "exit", "time s", "model s", "tools s", "cost $", "tool calls (err)", "claims", "retracted", "nogoods",
            "fns", "holes before→after", "replay"]
    lines = [f"# Re-typing {src} with {a.model} (thinking {a.thinking})", "",
             "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        replay_state = r.error or ("ok" if not r.replay_mismatches else f"{len(r.replay_mismatches)} mismatch")
        lines.append(f"| {r.name} | {r.exit_code} | {r.seconds:.0f} | {r.model_s:.0f} | {r.tools_s:.0f} | {r.cost_usd:.4f} | {r.tool_calls} ({r.tool_errors}) | "
                     f"{r.claims} | {r.retractions} | {r.nogoods} | {r.functions} | {r.holes_before}→{r.holes_after} | {replay_state} |")
    total = sum(r.cost_usd for r in rows)
    secs, model, tools = (sum(getattr(r, k) for r in rows) for k in ("seconds", "model_s", "tools_s"))
    lines += ["", f"total cost ${total:.4f}, {secs:.0f} s of agent time: {model:.0f} s model, "
                  f"{tools:.0f} s tools and engine, {secs - model - tools:.0f} s other "
                  "(agent start-up, MCP start-up, streaming overhead)"]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("dir", nargs="?", type=Path, default=DEFAULT_DIR, help="directory of *.stripped binaries")
    ap.add_argument("--model", default=DEFAULT_MODEL, help="omp model, exact provider/id (default: %(default)s)")
    ap.add_argument("--thinking", default="medium", help="omp thinking level (default: %(default)s)")
    ap.add_argument("--max-time", default="30m", help="per-binary wall-clock limit (default: %(default)s)")
    ap.add_argument("--max-cost", type=float, help="per-binary spend limit in USD")
    ap.add_argument("--jobs", type=int, default=1, help="agents run in parallel (default: %(default)s)")
    ap.add_argument("--progress", type=float, default=60, help="seconds between progress lines per running agent (default: %(default)s)")
    ap.add_argument("--only", help="comma-separated binary names without .stripped, e.g. 05_anon_union")
    ap.add_argument("--out", type=Path, default=ROOT / "results/omp", help="parent of the batch directory")
    ap.add_argument("--resume", type=Path, help="existing batch directory: keep its finished binaries "
                    "(rows in summary.json), rerun the rest in place")
    a = ap.parse_args(argv)

    if not SERVER.exists():
        sys.exit(f"missing {SERVER}: uv pip install --python .venv/bin/python -e '.[dev]'")
    if shutil.which("omp") is None:
        sys.exit("omp is not on PATH")
    src = a.dir.resolve()
    binaries = sorted(src.glob("*.stripped"))
    if a.only:
        want = {n.strip() for n in a.only.split(",")}
        binaries = [b for b in binaries if b.stem in want]
        missing = want - {b.stem for b in binaries}
        if missing:
            sys.exit(f"not in {src}: {', '.join(sorted(missing))}")
    if not binaries:
        sys.exit(f"no *.stripped binaries in {src} (tools/build_samples.sh builds them)")

    rows: dict[str, Row] = {}
    if a.resume:
        batch = a.resume.resolve()
        done = batch / "summary.json"
        for r in json.loads(done.read_text()) if done.exists() else []:
            if r["name"] in {b.stem for b in binaries}:
                rows[r["name"]] = Row(**r)
        for b in binaries:  # an unfinished binary restarts from an empty run directory
            if b.stem not in rows and (batch / b.stem).exists():
                shutil.rmtree(batch / b.stem)
        print(f"resuming: {len(rows)} finished, {len(binaries) - len(rows)} to run", flush=True)
    else:
        batch = a.out.resolve() / f"{src.name}-{time.strftime('%Y%m%d-%H%M%S')}"
        batch.mkdir(parents=True)
    print(f"batch {batch}\nmodel {a.model}, {len(binaries)} binaries, {a.jobs} job(s)", flush=True)

    # omp runs are subprocesses, so they can run in worker threads; every replay
    # (egglog) stays on this main thread, one at a time.
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as pool:
        futs = {pool.submit(run_omp, b, batch / b.stem, a): b for b in binaries if b.stem not in rows}
        for fut in cf.as_completed(futs):
            b = futs[fut]
            run = batch / b.stem
            row = rows[b.stem] = Row(b.stem)
            try:
                row.exit_code, row.seconds = fut.result()
                (run / "answer.md").write_text(read_events(run / "events.jsonl", row) + "\n")
                db = claim_log(run, b.name)
                if db is None:
                    row.error = "no claim log (agent never opened the binary)"
                (run / "ir.retyped.txt").write_text(replay(run / "input" / b.name, db, run, row))
            except Exception as exc:  # noqa: BLE001 - one binary must not stop the batch
                row.error = f"{type(exc).__name__}: {exc}".splitlines()[0][:200]
            print(f"{b.stem:<24} exit={row.exit_code} {row.seconds:5.0f}s ${row.cost_usd:.4f} "
                  f"claims={row.claims} retracted={row.retractions} nogoods={row.nogoods} "
                  f"holes {row.holes_before}->{row.holes_after} {row.error}", flush=True)
            # rewrite the summary after every binary, so an interrupted batch keeps its results
            done = [rows[x.stem] for x in binaries if x.stem in rows]
            (batch / "summary.json").write_text(json.dumps([asdict(r) for r in done], indent=1))
            (batch / "summary.md").write_text(summary_md(done, a, src))

    ordered = [rows[b.stem] for b in binaries]
    (batch / "summary.json").write_text(json.dumps([asdict(r) for r in ordered], indent=1))
    (batch / "summary.md").write_text(summary_md(ordered, a, src))
    print(f"\nsummary: {batch / 'summary.md'}")
    return 0 if all(r.exit_code == 0 and not r.error and not r.replay_mismatches for r in ordered) else 1


if __name__ == "__main__":
    sys.exit(main())
