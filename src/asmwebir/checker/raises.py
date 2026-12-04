"""Checking raises (E-Raise, §26) and statement removals (E-Dead): proved, tested or refuted.

An expression raise replaces the value of one statement by a C expression
(§8 Step 5). It is first checked with z3 over the lifted function (acyclic
code only): the C expression, with its undefined behaviour, must equal the
binary's value at that statement on every input that reaches it. If z3
cannot decide (a loop, an unmodelled expression, a timeout), the raise is
tested instead: the function and its raised version run on the same random
inputs and must agree.

A body raise is a draft's restructuring the rewrite library does not derive.
It is replayed from the draft's operations and tested against the lifted
function. A refuted raise becomes a nogood (S-Refute) with the counter-example.

A statement removal (`dead @addr`) with an effect needs a proof (E-Dead):
z3 shows that the function returns the same value and leaves memory the same
with and without the statement.
"""
from __future__ import annotations

from ..ir.syntax import Call, CallStmt, Let
from ..store.store import Obligation
from ..trace import rule
from . import statement
from .cexpr import CSyntaxError, UB, _resize, evaluate, parse_cexpr, to_z3, variables
from .concrete import Unsupported, World, run_function, run_items
from .smt import Encoder, statement_value, width

TESTS = 400
_EDGE = [0, 1, 2, 0x7F, 0x80, 0xFF, 0x7FFF, 0x8000, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, 0x7FFFFFFFFFFFFFFF,
         0x8000000000000000, 0xFFFFFFFFFFFFFFFF]


@rule("E-Raise", "S-Refute")
def check_raise(session, fact) -> Obligation:
    f = session.ks.prog.functions.get(fact.fn)
    if f is None:
        return Obligation("unknown", f"no function {fact.fn}")
    if fact.at == 0:
        return check_body(session, f, fact.text)
    stmt = statement(f, fact.at, fact.nth)
    if stmt is None:
        return Obligation("unknown", f"no statement @{fact.at:x}#{fact.nth} in {f.name}")
    try:
        parse_cexpr(fact.text)
    except (CSyntaxError, KeyError) as exc:
        return Obligation("unknown", f"cannot read the C expression: {exc}")
    try:
        return _z3_expr(session, f, stmt, fact.text)
    except Unsupported as exc:
        why = str(exc)
    return _test_expr(session, f, stmt, fact.text, f"z3 could not decide ({why})")


# ---- names: what the agent's C expression may mention ---------------------------------------------
def _names(session, f, stmts) -> dict:
    """Display name -> IR variable: raw names (a0, v12) and the names claimed for them."""
    pr = session.printer()
    out = {}
    for v in list(f.params) + [v for s in stmts for v in _defs(s)]:
        out.setdefault(v.name, v)
        out.setdefault(pr.var(v), v)
    return out


def _ctypes(session, names: dict) -> dict:
    """The C type of each variable: its believed integer type, else a signed integer of its width."""
    S = session.ks.snapshot()
    out = {}
    for n, v in names.items():
        try:
            node = S.node(("tv", v.id))
        except KeyError:
            node = None
        if node is not None and node.tag == "int":
            out[n] = (node.bits, node.sign == "s")
        elif node is not None and node.tag == "ptr":
            out[n] = (64, False)
        else:
            out[n] = (v.bits if v.bits in (8, 16, 32, 64) else 64, True)
    return out


def _defs(s):
    if isinstance(s, Let):
        return [s.var]
    if isinstance(s, CallStmt) and s.ret is not None:
        return [s.ret]
    return []


# ---- z3 ------------------------------------------------------------------------------------------
def _z3_expr(session, f, stmt, text: str) -> Obligation:
    import z3

    names = _names(session, f, list(f.stmts))
    ce = parse_cexpr(text, _ctypes(session, names))
    missing = variables(ce) - set(names)
    if missing:
        raise Unsupported(f"unknown variable(s) {', '.join(sorted(missing))}")
    enc = Encoder(f)
    _, at = enc.run(stop=stmt, value_of=lambda s, env, mem: enc.expr(statement_value(s), env, mem))
    if at is None:
        raise Unsupported("the statement is not reached")
    pc, binary, env, _ = at
    w = _bits(session, stmt)
    binary = z3.Extract(w - 1, 0, binary) if binary.size() > w else binary
    zenv = {}
    for n in variables(ce):
        if names[n].id not in env:
            raise Unsupported(f"{n} has no value at @{stmt.at:x}")
        zenv[n] = env[names[n].id]
    ub: list = []
    prop = _resize(to_z3(ce, zenv, ub), binary.size(), ce.type[1])
    s = z3.Solver()
    s.set(timeout=10_000)
    s.add(pc, z3.Or(*ub, prop != binary))
    r = s.check()
    if r == z3.unsat:
        return Obligation("proved", "z3: equal to the binary on every input, without undefined behaviour")
    if r != z3.sat:
        raise Unsupported(f"z3 returned {r}")
    m = s.model()
    inputs = {p.name: m.eval(enc.params[p.id], model_completion=True).as_long() for p in f.params}
    vals = {n: m.eval(zenv[n], model_completion=True).as_long() for n in zenv}
    shown = ", ".join(f"{n} = {_show(v, _ctypes(session, names)[n])}" for n, v in sorted(vals.items())) or \
        ", ".join(f"{k} = {v:#x}" for k, v in inputs.items())
    b = m.eval(binary, model_completion=True).as_long()
    try:
        p = evaluate(ce, vals) & ((1 << binary.size()) - 1)
        why = f"the C expression gives {p:#x}, the binary {b:#x}"
    except UB as exc:
        why = f"undefined behaviour in C ({exc}); the binary gives {b:#x}"
    return Obligation("refuted", f"counter-example {shown}: {why}", (stmt.at,))


def _bits(session, s, original=None) -> int:
    """The width a raise is compared at: the statement's value width, narrowed to the bits the
    binary actually uses (a 32-bit int held in a 64-bit register compares at 32)."""
    v = statement_value(s)
    n = width(v)
    eff = session.ks.premises.eff_bits
    o = original if original is not None else s
    try:
        used = getattr(statement_value(o), "var", None)
    except Unsupported:
        used = None
    for var in [getattr(o, "var", None), used]:
        if var is not None and var.id in eff:
            n = min(n, eff[var.id])
    return n


def _show(v: int, t) -> str:
    bits, signed = t
    if signed and v >> (bits - 1):
        v -= 1 << bits
    named = {(32, True): {-(1 << 31): "INT_MIN", (1 << 31) - 1: "INT_MAX"},
             (64, True): {-(1 << 63): "LONG_MIN", (1 << 63) - 1: "LONG_MAX"}}.get(t, {})
    return named.get(v, str(v))


# ---- differential testing ----------------------------------------------------------------------
def _inputs(f, seed: int) -> list[int]:
    w = World(seed)
    if seed < 2 * len(_EDGE):
        return [_EDGE[(seed + 3 * i) % len(_EDGE)] for i in range(len(f.params))]
    return [w.rand("arg", i) for i in range(len(f.params))]


def _test_expr(session, f, stmt, text: str, why: str) -> Obligation:
    st = session.structured(f)
    if st is not None:
        target = next((s for s in st.stmts if st.origin.get(id(s)) is stmt), None)
        stmts = st.stmts
    else:
        target, stmts = stmt, list(f.stmts)
    if target is None:
        return Obligation("unknown", f"{why}; the statement is not in the view")
    names = _names(session, f, stmts)
    try:
        ce = parse_cexpr(text, _ctypes(session, names))
    except (CSyntaxError, KeyError) as exc:
        return Obligation("unknown", f"cannot read the C expression: {exc}")
    missing = variables(ce) - set(names)
    if missing:
        return Obligation("unknown", f"unknown variable(s) {', '.join(sorted(missing))}")
    bits = _bits(session, target, st.origin.get(id(target)) if st is not None else target)

    def compute(env, world):
        return evaluate(ce, {n: env[names[n].id] for n in variables(ce)}) & ((1 << bits) - 1)

    return _differential(session, f, lambda args, w: run_items(f, st.items, args, w, {id(target): compute})
                         if st is not None else run_function(f, args, w, {id(target): compute}), why)


@rule("E-Raise")
def check_body(session, f, ops: str) -> Obligation:
    """A draft's restructured body, replayed from its operations and tested against f."""
    d = session.new_draft(f, "replay")
    for op in [o.strip() for o in ops.split(";") if o.strip()]:
        out = d.edit(op)
        if out.startswith("error"):
            return Obligation("unknown", f"cannot replay `{op}`: {out[7:]}")
    from ..drafts.submit import _all_stmts as _all_items_stmts

    replaced = {}
    for s in _all_items_stmts(d.body):
        if id(s) in d.replaced:
            text = d.replaced[id(s)]
            names = _names(session, f, d.stmts)
            ce = parse_cexpr(text, _ctypes(session, names))
            bits = _bits(session, s, d.origin.get(id(s), s))
            replaced[id(s)] = (lambda ce, bits: lambda env, world: evaluate(
                ce, {n: env[names[n].id] for n in variables(ce)}) & ((1 << bits) - 1))(ce, bits)
    return _differential(session, f, lambda args, w: run_items(f, d.body, args, w, replaced),
                         "a restructuring outside the rewrite library")


def _differential(session, f, raised, why: str) -> Obligation:
    ran = 0
    for seed in range(TESTS):
        args = _inputs(f, seed)
        try:
            want = run_function(f, args, World(seed))
        except Unsupported as exc:
            return Obligation("unknown", f"{why}; the lifted function cannot be run: {exc}")
        try:
            got = raised(args, World(seed))
        except UB as exc:
            return Obligation("refuted", f"counter-example {_args(f, args)}: undefined behaviour in C ({exc})",
                              (f.addr,))
        except Unsupported as exc:
            return Obligation("unknown", f"{why}; the raised version cannot be run: {exc}")
        if got != want:
            diff = "the return value" if got.ret != want.ret else "memory" if got.writes != want.writes else "the calls"
            return Obligation("refuted", f"counter-example {_args(f, args)}: {diff} differs "
                                         f"(binary {_ret(want)}, raised {_ret(got)})", (f.addr,))
        ran += 1
    return Obligation(f"tested({ran})", f"{why}; agrees with the binary on {ran} inputs (edge values and random)")


def _args(f, args) -> str:
    return ", ".join(f"{p.name} = {a:#x}" for p, a in zip(f.params, args)) or "no arguments"


def _ret(o) -> str:
    return "trap" if o.trap else ("void" if o.ret is None else f"{o.ret:#x}")


# ---- E-Dead: removing a statement changes nothing ---------------------------------------------------
@rule("E-Dead")
def prove_removal(session, f, s) -> Obligation:
    import z3

    if isinstance(s, CallStmt) or _calls(s):
        return Obligation("none", "the statement makes a call, which is an effect", (getattr(s, "at", f.addr),))
    try:
        rets_a, _ = Encoder(f).run()
        rets_b, _ = Encoder(f).run(skip=s)
    except Unsupported as exc:
        return Obligation("none", f"no proof ({exc}); E-Dead needs premise-level or proved evidence",
                          (getattr(s, "at", f.addr),))
    ret_a, mem_a = _merged(z3, rets_a)
    ret_b, mem_b = _merged(z3, rets_b)
    solver = z3.Solver()
    solver.set(timeout=10_000)
    solver.add(z3.Or(*(([ret_a != ret_b] if ret_a is not None and ret_b is not None else []) + [mem_a != mem_b])))
    r = solver.check()
    if r == z3.unsat:
        return Obligation("proved", "z3: the function returns the same value and writes the same memory without it")
    return Obligation("none", "removing it changes the result or memory" if r == z3.sat else f"no proof (z3: {r})",
                      (getattr(s, "at", f.addr),))


def _merged(z3, rets):
    ret, mem = None, None
    for pc, v, m in reversed(rets):
        ret = v if ret is None or v is None else z3.If(pc, v, _fit_like(ret, v))
        mem = m if mem is None else z3.If(pc, m, mem)
    return ret, mem


def _fit_like(a, b):
    import z3

    if a.size() == b.size():
        return a
    return z3.Extract(b.size() - 1, 0, a) if a.size() > b.size() else z3.ZeroExt(b.size() - a.size(), a)


def _calls(s) -> bool:
    from . import _effects

    return _effects(getattr(s, "expr", None) or getattr(s, "data", None) or getattr(s, "value", None) or s) or any(
        isinstance(x, Call) for x in [getattr(s, "call", None)])
