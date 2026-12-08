"""The MCP server over real stdio, as omp or Claude Code launch it.

Debug prints in the lifter and the store go to stdout; the server must keep
them off the JSON-RPC stream. omp sends tool calls in parallel, and egglog
e-graphs are bound to one thread, so parallel calls must all succeed too.
"""
from __future__ import annotations

import sys
from pathlib import Path

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .conftest import FIX

SERVER = Path(sys.executable).with_name("asmwebir-mcp")


def _text(result) -> str:
    return "".join(c.text for c in result.content if getattr(c, "type", "") == "text")


async def _run(tmp_path: Path) -> dict[str, str]:
    params = StdioServerParameters(command=str(SERVER), env={"ASMWEBIR_LOG_DIR": str(tmp_path)})
    out: dict[str, str] = {}
    async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        names = {t.name for t in (await s.list_tools()).tools}
        out["tools"] = " ".join(sorted(names))
        out["open"] = _text(await s.call_tool("open_binary", {"path": str(FIX / "running_example.O1.stripped")}))
        fn = out["open"].splitlines()[0].split()[1]  # "#c1   sub_401126   @401126 ..."
        out["fn"] = fn
        out["view"] = _text(await s.call_tool("view", {"function": fn}))
        fns = [line.split()[1] for line in out["open"].splitlines()[:4]]
        errors: list[str] = []

        async def view(f: str) -> None:
            r = await s.call_tool("view", {"function": f})
            if r.is_error or len(r.content) != 1:
                errors.append(f"{f}: {_text(r)[:200]}")

        async with anyio.create_task_group() as tg:  # parallel, as omp sends them
            for f in fns:
                tg.start_soon(view, f)
        out["parallel_errors"] = "\n".join(errors)
        out["claim"] = _text(await s.call_tool("claim", {"fact": "type(ret of c1) = i32", "rationale": "test"}))
        out["claims"] = _text(await s.call_tool("list_claims", {}))
        # Step 4 through draft tools: the while form is derived (no claim)
        did = _text(await s.call_tool("draft_open", {"function": "sub_401136"})).split()[1]
        for op in ["delete @401151", "unwrap @401139", "unwrap @401149", "wrap @401140 .. @401143 while @401149"]:
            await s.call_tool("draft_edit", {"draft": did, "operation": op})
        out["submit"] = _text(await s.call_tool("draft_submit", {"draft": did}))
        # Step 5: the naive abs is refuted at INT_MIN
        out["raise"] = _text(await s.call_tool("claim", {"fact": "raise @4011bd of sub_4011b6 = (a0 < 0) ? -a0 : a0"}))
    return out


def test_mcp_stdio(tmp_path):
    out = anyio.run(_run, tmp_path)
    for t in ("open_binary", "list_functions", "view", "claim", "retract", "why", "complete",
              "draft_open", "draft_edit", "draft_view", "draft_submit", "draft_close"):
        assert t in out["tools"]
    assert "sub_" in out["open"]
    assert "fn" in out["view"]
    assert out["parallel_errors"] == ""
    assert "a1" in out["claims"]
    assert "derived, certain (E-Derived)" in out["submit"] and "while (a0 != null)" in out["submit"]
    assert "S-Refute" in out["raise"] and "INT_MIN" in out["raise"]
    assert list(tmp_path.glob("running_example.O1.stripped-*.sqlite")), "claim log not written"
