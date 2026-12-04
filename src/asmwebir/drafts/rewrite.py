"""E-Derived (§26) over the S-Rewrite library (§23): is a draft's body the view's, rewritten?

Both bodies are brought to a normal form by the library's presentation rewrites,
applied to a fixpoint; the draft's restructuring is derived (certain, nothing
is recorded) when the normal forms are equal. Statements are compared by
identity (a draft only rearranges the view's statements) and conditions by the
text they render to.

  branch-inversion   `if (!c) A else B`  ≡  `if (c) B else A`
  else-after-return  `if (c) { …; return e; } else B`  ≡  `if (c) { …; return e; } B`
  loop-rotation      `if (c) X;  S0;  do B while (d);  T`  ≡  `S0;  while (d) B;  T`
                     when c is the negation of d, S0 leaves d's variables alone,
                     and X (taken when the loop would not run) equals T after S0
  do-to-while        `S0; do B while (d)` ≡ `S0; while (d) B` when S0 makes d true
                     (d's variables are set by S0 to values that satisfy it)
"""
from __future__ import annotations

from ..ir.syntax import Const, Let, Return, var_refs
from ..trace import rule
from ..view.structure import CondRef, Ctx, negate
from ..view.structurize import _subst
from ..view.tree import Label


@rule("E-Derived", "S-Rewrite")
def derived(d) -> str | None:
    """The rewrites deriving d's body from its base view, or None if they do not."""
    pr = d.printer()
    used: set[str] = set()
    a = _normal(pr, d.base, used)
    b = _normal(pr, d.body, used)
    if _key(pr, a) == _key(pr, b):
        return ", ".join(sorted(used)) if used else "the same structure"
    return None


def _cond_text(pr, c: CondRef) -> str:
    node = pr.expr(c.branch.cond)
    return (negate(node) if c.neg else node).text()


def _normal(pr, items: list, used: set[str]) -> list:
    out = []
    for it in items:
        if isinstance(it, Label):
            continue
        if isinstance(it, Ctx):
            body, orelse = _normal(pr, it.body, used), _normal(pr, it.orelse, used)
            cond = it.cond
            if it.kind == "if" and cond.neg and orelse:
                body, orelse, cond = orelse, body, cond.flipped()
                used.add("branch-inversion")
            if it.kind == "if" and orelse and body and isinstance(body[-1], Return):
                out.append(Ctx("if", cond, body, [], it.at))
                out += orelse
                used.add("else-after-return")
                continue
            out.append(Ctx(it.kind, cond, body, orelse, it.at))
        else:
            out.append(it)
    return _rotate(pr, out, used)


def _rotate(pr, items: list, used: set[str]) -> list:
    changed = True
    while changed:
        changed = False
        for k, it in enumerate(items):
            if not (isinstance(it, Ctx) and it.kind == "do"):
                continue
            d_vars = var_refs(it.cond.branch.cond)
            j = k
            while j > 0 and not isinstance(items[j - 1], Ctx):  # S0: straight-line statements before the loop
                j -= 1
            s0 = items[j:k]
            g = items[j - 1] if j > 0 else None
            tail = items[k + 1:]
            if (not any(_defs(s) & d_vars for s in s0)
                    and isinstance(g, Ctx) and g.kind == "if" and not g.orelse
                    and _cond_text(pr, g.cond) == _cond_text(pr, it.cond.flipped())
                    and _same_after(pr, g.body, s0, tail)):
                items = items[:j - 1] + s0 + [Ctx("while", it.cond, it.body, [], it.at)] + tail
                used.add("loop-rotation")
                changed = True
                break
            if _holds_initially(pr, it.cond, s0):
                items = items[:k] + [Ctx("while", it.cond, it.body, [], it.at)] + tail
                used.add("do-to-while")
                changed = True
                break
    return items


def _defs(s) -> set[str]:
    return {s.var.id} if isinstance(s, Let) else ({s.ret.id} if getattr(s, "ret", None) is not None else set())


def _same_after(pr, early: list, s0: list, tail: list) -> bool:
    """The guard's early exit does what the code after the loop does when the loop body
    never runs: `tail` with S0's simple assignments (x = constant or variable) substituted."""
    sub = {}
    for s in s0:
        if not (isinstance(s, Let) and (isinstance(s.expr, Const) or hasattr(s.expr, "var"))):
            return False
        sub[s.var.id] = s.expr
    if len(early) != len(tail) or any(isinstance(x, Ctx) for x in early + tail):
        return False
    for a, b in zip(early, tail):
        if pr.stmt(a, set()).text() != pr.stmt(_subst(b, sub), set()).text():
            return False
    return True


def _holds_initially(pr, cond: CondRef, s0: list) -> bool:
    """d is true at the loop's entry: with S0's assignments, d is valid (z3; everything S0 does
    not set is unconstrained)."""
    import z3

    from ..checker.concrete import Unsupported
    from ..checker.smt import Encoder

    enc = Encoder(None)
    env, mem = {}, [z3.Array("mem", z3.BitVecSort(64), z3.BitVecSort(8))]
    try:
        for s in s0:
            if not isinstance(s, Let):
                return False
            env[s.var.id] = enc.expr(s.expr, env, mem)
        c = enc.expr(cond.branch.cond, env, mem) != 0
    except Unsupported:
        return False
    solver = z3.Solver()
    solver.set(timeout=2000)
    solver.add(c if cond.neg else z3.Not(c))
    return solver.check() == z3.unsat


def _key(pr, items: list) -> tuple:
    out = []
    for it in items:
        if isinstance(it, Ctx):
            out.append((it.kind, _cond_text(pr, it.cond), _key(pr, it.body), _key(pr, it.orelse)))
        else:
            out.append(("S", id(it)))
    return tuple(out)
