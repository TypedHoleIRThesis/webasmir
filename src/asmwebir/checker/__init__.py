"""The checker (§13, §17): evidence for `dead` claims (E-Dead) and checks of raises (E-Raise).

`obligation(session, fact)` is the store's oracle: it is called once when a
`dead` or `raise` claim is recorded, and its result is kept with the claim.
"""
from __future__ import annotations

from ..claims.dsl import Dead, Raise
from ..ir.syntax import BinOp, Call, Conv, Let, Load, Phi, UnOp, var_refs
from ..store.store import Obligation
from ..trace import rule


def obligation(session, fact) -> Obligation:
    if isinstance(fact, Dead):
        return dead_evidence(session, fact)
    if isinstance(fact, Raise):
        from .raises import check_raise

        return check_raise(session, fact)
    return Obligation("unchecked", "not an obligation")


def statement(fn, at: int, nth: int):
    """The nth addressable statement of fn at address `at` (1-based), or None."""
    from ..ir.syntax import stmt_at

    return stmt_at(fn, at, nth)


@rule("E-Dead")
def dead_evidence(session, fact: Dead) -> Obligation:
    """Premise-level evidence that something can be hidden: nothing reads it, and it
    has no effect. Anything with an effect needs a proof (the raise checker)."""
    ks = session.ks
    prog, S = ks.prog, ks.snapshot()
    t = fact.target
    if t[0] == "param":
        code, i = S.code(t[1]), t[2]
        for f in prog.functions.values():
            if S.code(f.name) != code or i >= len(f.params):
                continue
            readers = [s for s in f.stmts if f.params[i].id in var_refs(s)]
            if readers:
                at = getattr(readers[0], "at", f.addr)
                return Obligation("none", f"parameter {i + 1} is read in {f.name}", (at,))
        return Obligation("premise", "no function of the code web reads it")
    if t[0] == "stmt":
        f = prog.functions.get(t[1])
        s = statement(f, t[2], t[3]) if f else None
        if s is None:
            return Obligation("none", f"no statement @{t[2]:x}#{t[3]} in {t[1]}")
        if isinstance(s, Let) and not _used(f, s.var.id, s) and not _effects(s.expr):
            return Obligation("premise", "its value is never read and it has no effect")
        if isinstance(s, Let) and _used(f, s.var.id, s):
            reader = next(x for x in f.stmts if x is not s and s.var.id in var_refs(x))
            at = getattr(reader, "at", 0) or getattr(reader, "lo", 0) or f.addr
            return Obligation("none", f"its value is read at @{at:x}", (at,))
        from .raises import prove_removal

        return prove_removal(session, f, s)
    if t[0] == "value":
        fn, _ = t[1].split(".", 1)
        f = prog.functions.get(fn)
        if f and not any(t[1] in var_refs(s) for s in f.stmts):
            return Obligation("premise", "the value is never read")
        return Obligation("none", "the value is read", (f.addr,) if f else ())
    return Obligation("none", "unknown target")


def _used(f, vid: str, skip) -> bool:
    return any(vid in var_refs(s) for s in f.stmts if s is not skip)


def _effects(e) -> bool:
    """A call is an effect; loads are reads (the view treats them as pure)."""
    todo = [e]
    while todo:
        n = todo.pop()
        if isinstance(n, Call):
            return True
        if isinstance(n, BinOp):
            todo += [n.a, n.b]
        elif isinstance(n, (UnOp, Conv)):
            todo.append(n.a)
        elif isinstance(n, Load):
            todo.append(n.addr)
        elif isinstance(n, Phi):
            todo += [v for _, v in n.srcs]
    return False
