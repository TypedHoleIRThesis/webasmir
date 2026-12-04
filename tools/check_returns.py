#!/usr/bin/env python3
"""Compare void / non-void functions of the lifted IR with the DWARF reference.

    .venv/bin/python tools/check_returns.py [dir]     # default tests/fixtures/samples/bin/O0

For each *.stripped binary with a *.dbg twin, every lifted function found in DWARF
is counted as correct, "void in source, IR returns", "returns in source, IR void",
or "returns a float/struct by value, IR void" (not representable before SSE support).
"""
from __future__ import annotations

import contextlib
import io
import sys
from pathlib import Path

from asmwebir.eval.dwarf_ref import load_reference
from asmwebir.lift.angr_frontend import lift_binary

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tests/fixtures/samples/bin/O0"
    tot = {"correct": 0, "void in source, IR returns": 0, "returns in source, IR void": 0,
           "float/struct by value, IR void": 0}
    bad = []
    for b in sorted(src.glob("*.stripped")):
        dbg = b.with_suffix(".dbg")
        if not dbg.exists():
            continue
        ref = load_reference(str(dbg))
        with contextlib.redirect_stderr(io.StringIO()):
            prog = lift_binary(str(b))
        for f in prog.functions.values():
            r = ref.get(f.addr)
            if r is None:
                continue
            returns = r.ret[0] != "void"
            if returns == f.returns_value:
                tot["correct"] += 1
            elif f.returns_value:
                tot["void in source, IR returns"] += 1
                bad.append((b.stem, r.name, "void in source, IR returns"))
            elif r.ret[0] in ("flt", "struct", "union", "ref"):
                tot["float/struct by value, IR void"] += 1
            else:
                tot["returns in source, IR void"] += 1
                bad.append((b.stem, r.name, f"returns {r.ret[0]} in source, IR void"))
    for k, v in tot.items():
        print(f"{v:4}  {k}")
    for row in bad:
        print("  ", *row)
    return 0


if __name__ == "__main__":
    sys.exit(main())
