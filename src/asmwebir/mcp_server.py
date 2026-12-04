"""MCP server exposing the AsmWebIR tool interface (section 16) to any agent.

    claude mcp add asmwebir -- /path/to/.venv/bin/asmwebir-mcp
    omp: see .omp/mcp.json (project-level config) and tools/omp_retype.sh

Tools are thin wrappers over `asmwebir.session.Session`.

Every tool runs on one dedicated worker thread, one call at a time:
  * egglog e-graphs are bound to the thread that created them ("EGraph is
    unsendable"), and the SDK would otherwise run sync tools on any worker thread;
  * clients such as omp send tool calls in parallel, and a Session (push /
    saturate / pop on one e-graph) is not reentrant;
  * stdout is the JSON-RPC channel of a stdio server, so `print` is redirected
    to stderr: debug prints in the lifter and the store cannot corrupt the protocol.

Environment:
    ASMWEBIR_LOG_DIR   if set, each opened binary gets an append-only claim log
                       <dir>/<binary>-<timestamp>.sqlite (claims, retractions, nogoods)
"""
from __future__ import annotations

import asyncio
import contextlib
import functools
from concurrent.futures import ThreadPoolExecutor
import os
import sys
import time

try:  # mcp >= 2
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server

from .session import Session

INSTRUCTIONS = """AsmWebIR decompilation engine for ELF x86-64 (SysV) binaries.
Workflow: open_binary(path) -> list_functions -> view(fn) -> claim(...) -> view again.
The view shows holes (?Tn) with kinds [size, align, class] and open layouts { offset: kind },
webs (#c code, #d data, #w value) that must agree, and provenance (@addr).
Claims (one per call): `declare struct Node { 0: next: ptr Node; 8: val: i32 } size 16`,
`?T6 = Node`, `type(param 3 of c1) = u64`, `type(ret of c2) = i32`, `type(v15 of sub_401136) = i32`,
`name c2 "list_sum"`, `name w10 "total"`, `name(param 3 of c1) = "len"`, `arity c1 = 3`,
`dead @40114a of sub_401136` (hide a statement: needs evidence that removing it changes nothing),
`raise @4011bd of sub_4011b6 = (int)(x < 0 ? -(unsigned)x : x)` (a C expression for a statement's
value: proved by z3, or tested; undefined behaviour in C refutes it).
A claim that contradicts the binary returns a NOGOOD with the witness instruction: retract a claim
in its label. Nothing is ever deleted; retraction records why. Only claim what the binary supports
or what source conventions make likely; names and signedness are not checkable.
Drafts: draft_open(fn) gives a private copy of the view to edit like code (draft_edit, one operation
per call: types, structs, renames, parameters, delete, cut/paste, wrap/unwrap in loops and ifs,
replace a value by a C expression). The draft shows where the binary disagrees as boundaries
({e}![...]) instead of refusing; draft_submit turns the edits into claims, derives restructurings
the rewrite library proves equal, and checks the rest."""

mcp = _Server("asmwebir", instructions=INSTRUCTIONS, log_level="WARNING")
_sessions: dict[str, Session] = {}
_current: list[str] = []


_worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="asmwebir")  # owns every e-graph


def _quiet(fn, *args, **kwargs):
    with contextlib.redirect_stdout(sys.stderr):
        return fn(*args, **kwargs)


def _tool(fn):
    """Register an MCP tool that runs on the worker thread, with prints sent to stderr."""
    @functools.wraps(fn)
    async def wrapper(*args, **kwargs):
        return await asyncio.wrap_future(_worker.submit(_quiet, fn, *args, **kwargs))
    return mcp.tool(structured_output=False)(wrapper)  # text only: no duplicate JSON copy of each result


def _log_path(path: str) -> str | None:
    d = os.environ.get("ASMWEBIR_LOG_DIR")
    if not d:
        return None
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"{os.path.basename(path)}-{time.strftime('%Y%m%d-%H%M%S')}.sqlite")


def _s() -> Session:
    if not _current:
        raise RuntimeError("call open_binary(path) first")
    return _sessions[_current[-1]]


@_tool
def open_binary(path: str) -> str:
    """Lift an ELF x86-64 binary and open a session on it (premises only, no claims)."""
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(path):
        raise FileNotFoundError(f"no such file: {path}")
    if path not in _sessions:
        _sessions[path] = Session(path, _log_path(path))
    _current.append(path)
    return _sessions[path].list_functions()


@_tool
def list_functions() -> str:
    """Functions with their code web, address, parameter count and open holes."""
    return _s().list_functions()


@_tool
def view(function: str) -> str:
    """Current view of a function (name, sub_xxx, #cN or hex address) with holes, marks and types."""
    return _s().view(function)


@_tool
def claim(fact: str, rationale: str = "") -> str:
    """Record one claim. Returns the claim id, new nogoods (with witnesses) and the views that changed."""
    return _s().claim(fact, rationale)


@_tool
def retract(claim_id: str, reason: str) -> str:
    """Retract a claim (recorded, never deleted). Returns the views that changed."""
    return _s().retract(claim_id, reason)


@_tool
def blast(claim_id: str) -> str:
    """Dry run: which functions' views depend on a claim."""
    return _s().blast(claim_id)


@_tool
def why(function: str, value: str) -> str:
    """Premises (instructions) and claims behind the displayed type of a value (a0, v15, ...)."""
    return _s().why(function, value)


@_tool
def list_holes(function: str = "") -> str:
    """Open holes, for one function or the whole binary."""
    return _s().list_holes(function or None)


@_tool
def list_nogoods(active_only: bool = True) -> str:
    """Recorded contradictions (labels, rules, witnesses)."""
    return _s().list_nogoods(active_only)


@_tool
def list_claims() -> str:
    """All claims, including retracted ones."""
    return _s().list_claims()


@_tool
def complete(function: str) -> str:
    """Check the completion criteria of a function (no marks, no open holes)."""
    return _s().complete(function)


@_tool
def draft_open(function: str) -> str:
    """Open a draft of a function: a private, editable copy of its view (not knowledge until submitted)."""
    return _s().draft_open(function)


@_tool
def draft_view(draft: str) -> str:
    """The draft as it renders now, with boundaries where the binary or the store disagrees."""
    return _s().draft_view(draft)


@_tool
def draft_edit(draft: str, operation: str) -> str:
    """Apply one draft operation (an unknown one returns the list), e.g. `type a0 = ptr Node`,
    `rename v5 total`, `add param of c1`, `delete @40114a`, `cut @401140 .. @401143`,
    `paste after @40113b`, `wrap @401140 .. @401143 while @401149`, `unwrap @401139`,
    `replace @4011bd (int)(x < 0 ? -(unsigned)x : x)`, `accept`."""
    return _s().draft_edit(draft, operation)


@_tool
def draft_submit(draft: str, rationale: str = "") -> str:
    """Submit a draft: its edits become claims (checked as usual), restructurings are derived or
    checked, and the draft closes. Returns what was recorded and the new view."""
    return _s().draft_submit(draft, rationale)


@_tool
def draft_close(draft: str) -> str:
    """Discard a draft without recording anything."""
    return _s().draft_close(draft)


def main() -> None:
    import logging

    for name in ("egglog", "angr", "cle", "pyvex", "claripy"):
        logging.getLogger(name).setLevel(logging.WARNING)
    try:
        mcp.run()
    finally:
        # Interpreter teardown would drop the e-graphs on the main thread, which egglog
        # reports as "EGraph is unsendable". The claim logs are already committed (SQLite).
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(0)


if __name__ == "__main__":
    main()
