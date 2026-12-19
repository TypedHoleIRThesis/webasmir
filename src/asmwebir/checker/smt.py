"""Bit-precise symbolic execution of lifted IR into z3 (the checker, §17).

Only acyclic functions are encoded: a loop makes the encoder raise
`Unsupported`, and the checker falls back to differential testing. Every block
gets a path condition; a φ is an if-then-else over the edges into its block;
memory is an array of bytes, merged at joins; a call returns a fresh value and
leaves memory unknown afterwards.
"""
from __future__ import annotations

from ..ir.syntax import (
    BinOp, Branch, Call, CallStmt, Const, Conv, Jump, Let, Load, Opaque, Phi, Residual, Return, StackAddr, Store,
    UnOp, VarRef,
)
from .concrete import STACK, Unsupported, operand_bits, width


class Encoder:
    def __init__(self, fn):
        """fn None: encode loose expressions, every variable without a value being unconstrained."""
        import z3

        self.z3, self.fn = z3, fn
        self.params = {p.id: z3.BitVec(p.name, p.bits) for p in fn.params} if fn is not None else {}
        self.fresh = 0

    def var(self, prefix: str, bits: int):
        self.fresh += 1
        return self.z3.BitVec(f"{prefix}{self.fresh}", bits)

    def expr(self, e, env: dict, mem):
        z3 = self.z3
        if isinstance(e, Const):
            return z3.BitVecVal(e.value & ((1 << e.bits) - 1), e.bits)
        if isinstance(e, VarRef):
            if e.var.id not in env:
                if self.fn is not None:
                    raise Unsupported(f"{e.var.name} has no value here")
                env[e.var.id] = z3.BitVec(e.var.id, e.var.bits)
            v = env[e.var.id]
            return _fit(v, e.var.bits)
        if isinstance(e, BinOp):
            n = operand_bits(e)
            a, b = _fit(self.expr(e.a, env, mem), n), _fit(self.expr(e.b, env, mem), n)
            op = e.op
            one, zero = z3.BitVecVal(1, e.bits), z3.BitVecVal(0, e.bits)
            simple = {"Add": lambda: a + b, "Sub": lambda: a - b, "Mul": lambda: a * b, "And": lambda: a & b,
                      "Or": lambda: a | b, "Xor": lambda: a ^ b, "Shl": lambda: a << z3.URem(b, n),
                      "Shr": lambda: z3.LShR(a, z3.URem(b, n)), "Sar": lambda: a >> z3.URem(b, n)}
            if op in simple:
                return simple[op]()
            if op in ("Div", "Mod"):
                return (a / b if op == "Div" else z3.SRem(a, b)) if e.signed else (z3.UDiv(a, b) if op == "Div" else z3.URem(a, b))
            cmp = {"CmpEQ": a == b, "CmpNE": a != b,
                   "CmpLT": (a < b) if e.signed else z3.ULT(a, b), "CmpLE": (a <= b) if e.signed else z3.ULE(a, b),
                   "CmpGT": (a > b) if e.signed else z3.UGT(a, b), "CmpGE": (a >= b) if e.signed else z3.UGE(a, b),
                   "LogicalAnd": z3.And(a != 0, b != 0), "LogicalOr": z3.Or(a != 0, b != 0)}
            if op in cmp:
                return z3.If(cmp[op], one, zero)
            raise Unsupported(f"operator {op}")
        if isinstance(e, UnOp):
            a = _fit(self.expr(e.a, env, mem), e.bits)
            return -a if e.op == "Neg" else ~a
        if isinstance(e, Conv):
            a = _fit(self.expr(e.a, env, mem), e.from_bits)
            if e.to_bits <= e.from_bits:
                return z3.Extract(e.to_bits - 1, 0, a)
            return (z3.SignExt if e.signed else z3.ZeroExt)(e.to_bits - e.from_bits, a)
        if isinstance(e, Load):
            addr = _fit(self.expr(e.addr, env, mem), 64)
            parts = [z3.Select(mem[0], addr + i) for i in reversed(range(e.size))]
            return parts[0] if len(parts) == 1 else z3.Concat(*parts)  # Concat needs >= 2 bytes
        if isinstance(e, StackAddr):
            return z3.BitVecVal((STACK + e.offset) & ((1 << 64) - 1), 64)
        if isinstance(e, Call):
            for a in e.args:
                self.expr(a, env, mem)
            mem[0] = self.z3.Array(f"mem_after_call{self.fresh}", z3.BitVecSort(64), z3.BitVecSort(8))
            return self.var("call", 64)
        if isinstance(e, (Phi, Opaque)):
            raise Unsupported(f"{type(e).__name__.lower()}")
        raise Unsupported(f"expression {type(e).__name__}")

    def run(self, stop=None, skip=None, value_of=None):
        """Execute the function symbolically. Returns (ret, memory, value) where ret is the
        merged return value (or None for void), memory the final byte array, and value the
        symbolic value of `value_of(stmt)` at statement `stop` with its path condition."""
        z3 = self.z3
        blocks = {b.addr: b for b in self.fn.blocks}
        order = [b.addr for b in self.fn.blocks]
        succ = {}
        for i, a in enumerate(order):
            t = blocks[a].stmts[-1] if blocks[a].stmts else None
            succ[a] = [t.then, t.els] if isinstance(t, Branch) else [t.target] if isinstance(t, Jump) else (
                [] if isinstance(t, Return) else ([order[i + 1]] if i + 1 < len(order) else []))
        topo = _topo(order, succ)
        mem0 = z3.Array("mem", z3.BitVecSort(64), z3.BitVecSort(8))
        incoming: dict[int, list] = {a: [] for a in order}  # (pc, env, mem, pred)
        incoming[order[0]].append((z3.BoolVal(True), dict(self.params), mem0, None))
        rets, at_stop = [], None
        for a in topo:
            ins = incoming[a]
            if not ins:
                continue
            pc = z3.Or(*[i[0] for i in ins]) if len(ins) > 1 else ins[0][0]
            env = dict(ins[0][1])
            for _, e2, _, _ in ins[1:]:
                for k, v in e2.items():
                    env.setdefault(k, v)
            mem = [_merge(z3, [(i[0], i[2]) for i in ins])]
            for s in blocks[a].stmts:
                if isinstance(s, Let) and isinstance(s.expr, Phi):
                    val = None
                    for p, src in s.expr.srcs:
                        hit = next((i for i in ins if i[3] == p), None)
                        if hit is None:
                            continue
                        v = _fit(self.expr(src, hit[1], [hit[2]]), s.var.bits)
                        val = v if val is None else z3.If(hit[0], v, val)
                    if val is None:
                        raise Unsupported(f"φ {s.var.name} without a reachable source")
                    env[s.var.id] = val
                    continue
                if s is stop:
                    at_stop = (pc, _fit(value_of(s, env, mem), value_bits(s)) if value_of else None, env, mem[0])
                if s is skip:
                    continue
                if isinstance(s, Let):
                    env[s.var.id] = _fit(self.expr(s.expr, env, mem), s.var.bits)
                elif isinstance(s, Store):
                    addr = _fit(self.expr(s.addr, env, mem), 64)
                    data = _fit(self.expr(s.data, env, mem), s.size * 8)
                    m = mem[0]
                    for i in range(s.size):
                        m = z3.Store(m, addr + i, z3.Extract(8 * i + 7, 8 * i, data))
                    mem[0] = m
                elif isinstance(s, CallStmt):
                    v = self.expr(s.call, env, mem)
                    if s.ret is not None:
                        env[s.ret.id] = _fit(v, s.ret.bits)
                elif isinstance(s, Return):
                    rets.append((pc, None if s.value is None else self.expr(s.value, env, mem), mem[0]))
                elif isinstance(s, Branch):
                    c = self.expr(s.cond, env, mem) != 0
                    incoming[s.then].append((z3.And(pc, c), env, mem[0], a))
                    incoming[s.els].append((z3.And(pc, z3.Not(c)), env, mem[0], a))
                elif isinstance(s, Jump):
                    incoming[s.target].append((pc, env, mem[0], a))
                elif isinstance(s, Residual):
                    raise Unsupported("residual code")
                else:
                    raise Unsupported(f"statement {type(s).__name__}")
            t = blocks[a].stmts[-1] if blocks[a].stmts else None
            if not isinstance(t, (Branch, Jump, Return)):
                for nxt in succ[a]:
                    incoming[nxt].append((pc, env, mem[0], a))
        return rets, at_stop


def value_bits(s) -> int:
    if isinstance(s, Let):
        return s.var.bits
    if isinstance(s, Store):
        return s.size * 8
    if isinstance(s, Return) and s.value is not None:
        return width(s.value)
    raise Unsupported("this statement has no value")


def statement_value(s):
    """The IR expression a statement computes (the one a raise replaces)."""
    if isinstance(s, Let):
        return s.expr
    if isinstance(s, Store):
        return s.data
    if isinstance(s, Return) and s.value is not None:
        return s.value
    raise Unsupported("only a let, a store or a return has a value to replace")


def _fit(v, bits):
    import z3

    n = v.size()
    if n == bits:
        return v
    return z3.Extract(bits - 1, 0, v) if n > bits else z3.ZeroExt(bits - n, v)


def _merge(z3, ins):
    m = ins[-1][1]
    for pc, mem in reversed(ins[:-1]):
        m = mem if mem is m else z3.If(pc, mem, m)
    return m


def _topo(order, succ) -> list[int]:
    state, out = {}, []

    def visit(a):
        if state.get(a) == 1:
            raise Unsupported("a loop (only acyclic code is encoded)")
        if state.get(a) == 2:
            return
        state[a] = 1
        for s in succ[a]:
            visit(s)
        state[a] = 2
        out.append(a)

    visit(order[0])
    return list(reversed(out))
