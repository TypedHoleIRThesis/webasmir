"""Concrete execution of lifted IR (the checker's differential testing, §17).

A run is determined by a seed: parameters, every memory byte not yet written,
and the result of every call are drawn from it, so two bodies run on the same
seed see the same world. A run's outcome is its return value, the bytes it
wrote, and the calls it made (callee and arguments, in order).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from ..ir.syntax import (
    BinOp, Branch, Call, CallStmt, Const, Conv, Jump, Let, Load, Opaque, Phi, Residual, Return, StackAddr, Store,
    UnOp, VarRef,
)

STACK = 0x7FFF_0000_0000


class Unsupported(Exception):
    """The run reached something the interpreter does not model."""


class Trap(Exception):
    """The program itself faults (division by zero)."""


class _Return(Exception):
    def __init__(self, value):
        self.value = value


def _m(bits: int) -> int:
    return (1 << bits) - 1


def _sx(v: int, bits: int) -> int:
    v &= _m(bits)
    return v - (1 << bits) if v >> (bits - 1) else v


@dataclass
class World:
    seed: int
    mem: dict = field(default_factory=dict)  # address -> byte written
    calls: list = field(default_factory=list)  # (callee, args)
    steps: int = 0
    limit: int = 200_000

    def rand(self, *key) -> int:
        h = hashlib.blake2b(repr((self.seed, key)).encode(), digest_size=8).digest()
        return int.from_bytes(h, "little")

    def load(self, addr: int, size: int) -> int:
        v = 0
        for i in range(size):
            a = (addr + i) & _m(64)
            b = self.mem[a] if a in self.mem else self.rand("mem", a) & 0xFF
            v |= b << (8 * i)
        return v

    def store(self, addr: int, size: int, value: int) -> None:
        for i in range(size):
            self.mem[(addr + i) & _m(64)] = (value >> (8 * i)) & 0xFF

    def call(self, callee: str, args: list[int]) -> int:
        self.calls.append((callee, tuple(args)))
        return self.rand("call", len(self.calls), callee)

    def tick(self) -> None:
        self.steps += 1
        if self.steps > self.limit:
            raise Unsupported(f"more than {self.limit} steps")


_CMP = {"CmpEQ", "CmpNE", "CmpLT", "CmpLE", "CmpGT", "CmpGE", "LogicalAnd", "LogicalOr"}


def width(e) -> int:
    """Bits of an IR expression's value (a comparison is 1 bit)."""
    if isinstance(e, VarRef):
        return e.var.bits
    if isinstance(e, Conv):
        return e.to_bits
    if isinstance(e, Load):
        return e.size * 8
    if isinstance(e, StackAddr):
        return 64
    return getattr(e, "bits", 64) or 64


def operand_bits(e: BinOp) -> int:
    """A comparison's operands have their own width (its `bits` is the 1-bit result's)."""
    return max(width(e.a), width(e.b)) if e.op in _CMP else e.bits


def eval_expr(e, env: dict, world: World | None = None) -> int:
    """The value of an IR expression; env maps variable ids to values."""
    if isinstance(e, Const):
        return e.value & _m(e.bits)
    if isinstance(e, VarRef):
        if e.var.id not in env:
            raise Unsupported(f"{e.var.name} has no value here")
        return env[e.var.id] & _m(e.var.bits)
    if isinstance(e, BinOp):
        a, b = eval_expr(e.a, env, world), eval_expr(e.b, env, world)
        n = operand_bits(e)
        m = _m(n)
        a, b = a & m, b & m
        op = e.op
        if op == "Add":
            return (a + b) & m
        if op == "Sub":
            return (a - b) & m
        if op == "Mul":
            return (a * b) & m
        if op == "And":
            return a & b
        if op == "Or":
            return a | b
        if op == "Xor":
            return a ^ b
        if op == "Shl":
            return (a << (b % n)) & m
        if op == "Shr":
            return a >> (b % n)
        if op == "Sar":
            return (_sx(a, n) >> (b % n)) & m
        if op in ("Div", "Mod"):
            if b == 0:
                raise Trap("division by zero")
            if e.signed:
                q = int(_sx(a, n) / _sx(b, n))
                return (q if op == "Div" else _sx(a, n) - q * _sx(b, n)) & m
            return (a // b if op == "Div" else a % b) & m
        if op in ("CmpEQ", "CmpNE"):
            return int((a == b) == (op == "CmpEQ"))
        if op in ("CmpLT", "CmpLE", "CmpGT", "CmpGE"):
            x, y = (_sx(a, n), _sx(b, n)) if e.signed else (a, b)
            return int({"CmpLT": x < y, "CmpLE": x <= y, "CmpGT": x > y, "CmpGE": x >= y}[op])
        if op == "LogicalAnd":
            return int(bool(a) and bool(b))
        if op == "LogicalOr":
            return int(bool(a) or bool(b))
        raise Unsupported(f"operator {op}")
    if isinstance(e, UnOp):
        a = eval_expr(e.a, env, world) & _m(e.bits)
        return (-a if e.op == "Neg" else ~a) & _m(e.bits)
    if isinstance(e, Conv):
        a = eval_expr(e.a, env, world) & _m(e.from_bits)
        if e.to_bits > e.from_bits and e.signed:
            a = _sx(a, e.from_bits)
        return a & _m(e.to_bits)
    if isinstance(e, Load):
        if world is None:
            raise Unsupported("a load")
        return world.load(eval_expr(e.addr, env, world), e.size)
    if isinstance(e, StackAddr):
        return (STACK + e.offset) & _m(64)
    if isinstance(e, Call):
        if world is None:
            raise Unsupported("a call")
        args = [eval_expr(a, env, world) for a in e.args]
        callee = e.target if isinstance(e.target, str) else f"*{eval_expr(e.target, env, world):x}"
        return world.call(callee, args)
    if isinstance(e, (Opaque, Phi)):
        raise Unsupported(f"{type(e).__name__.lower()} expression")
    raise Unsupported(f"expression {type(e).__name__}")


def _exec(s, env: dict, world: World) -> None:
    world.tick()
    if isinstance(s, Let):
        env[s.var.id] = eval_expr(s.expr, env, world) & _m(s.var.bits)
    elif isinstance(s, Store):
        world.store(eval_expr(s.addr, env, world), s.size, eval_expr(s.data, env, world))
    elif isinstance(s, CallStmt):
        v = eval_expr(s.call, env, world)
        if s.ret is not None:
            env[s.ret.id] = v & _m(s.ret.bits)
    elif isinstance(s, Return):
        raise _Return(None if s.value is None else eval_expr(s.value, env, world))
    elif isinstance(s, Residual):
        raise Unsupported("residual code")
    else:
        raise Unsupported(f"statement {type(s).__name__}")


@dataclass(frozen=True)
class Outcome:
    ret: int | None
    writes: tuple
    calls: tuple
    trap: str = ""


def run_function(fn, args: list[int], world: World, replaced: dict | None = None) -> Outcome:
    """Run a lifted function (flat blocks in SSA form) on `args`."""
    env = {p.id: a & _m(p.bits) for p, a in zip(fn.params, args)}
    blocks = {b.addr: b for b in fn.blocks}
    order = [b.addr for b in fn.blocks]
    cur, prev = order[0], None
    try:
        while True:
            b = blocks[cur]
            phis = {s.var.id: s for s in b.stmts if isinstance(s, Let) and isinstance(s.expr, Phi)}
            vals = {}
            for vid, s in phis.items():  # φs read their sources in parallel, on the edge taken
                src = next((v for p, v in s.expr.srcs if p == prev), None)
                if src is None:
                    raise Unsupported(f"φ {s.var.name} has no source from {prev}")
                vals[vid] = eval_expr(src, env, world) & _m(s.var.bits)
            env.update(vals)
            nxt = None
            for s in b.stmts:
                if isinstance(s, Let) and s.var.id in phis:
                    continue
                if isinstance(s, Branch):
                    world.tick()
                    nxt = s.then if eval_expr(s.cond, env, world) else s.els
                    break
                if isinstance(s, Jump):
                    nxt = s.target
                    break
                if replaced and id(s) in replaced:
                    _replace(s, replaced[id(s)], env, world)
                else:
                    _exec(s, env, world)
            if nxt is None:
                i = order.index(cur)
                if i + 1 >= len(order):
                    return Outcome(None, _writes(world), tuple(world.calls))
                nxt = order[i + 1]
            if nxt not in blocks:
                raise Unsupported(f"jump to {nxt:x}")
            prev, cur = cur, nxt
    except _Return as r:
        return Outcome(r.value, _writes(world), tuple(world.calls))
    except Trap as t:
        return Outcome(None, _writes(world), tuple(world.calls), str(t))


def run_items(fn, items: list, args: list[int], world: World, replaced: dict | None = None) -> Outcome:
    """Run a structured body (statements and contexts, no gotos) of fn on `args`.
    `replaced` maps id(statement) to an expression evaluator replacing its value."""
    from ..view.structure import Ctx
    from ..view.tree import Label

    env = {p.id: a & _m(p.bits) for p, a in zip(fn.params, args)}

    def cond(c) -> bool:
        world.tick()
        return bool(eval_expr(c.branch.cond, env, world)) != c.neg

    def run(lst):
        for it in lst:
            if isinstance(it, Label):
                continue
            if isinstance(it, Ctx):
                if it.kind == "if":
                    run(it.body if cond(it.cond) else it.orelse)
                elif it.kind == "while":
                    while cond(it.cond):
                        run(it.body)
                else:
                    run(it.body)
                    while cond(it.cond):
                        run(it.body)
            elif isinstance(it, (Branch, Jump)) or isinstance(getattr(it, "expr", None), Phi):
                raise Unsupported("a goto or φ in a structured body")
            elif replaced and id(it) in replaced:
                _replace(it, replaced[id(it)], env, world)
            else:
                _exec(it, env, world)

    try:
        run(items)
        return Outcome(None, _writes(world), tuple(world.calls))
    except _Return as r:
        return Outcome(r.value, _writes(world), tuple(world.calls))
    except Trap as t:
        return Outcome(None, _writes(world), tuple(world.calls), str(t))


def _replace(s, compute, env: dict, world: World) -> None:
    """Execute s with its value computed by `compute(env, world)` (a raise under test)."""
    world.tick()
    v = compute(env, world)
    if isinstance(s, Let):
        env[s.var.id] = v & _m(s.var.bits)
    elif isinstance(s, Return):
        raise _Return(v)
    elif isinstance(s, Store):
        world.store(eval_expr(s.addr, env, world), s.size, v)
    else:
        raise Unsupported(f"cannot replace the value of a {type(s).__name__}")


def _writes(world: World) -> tuple:
    return tuple(sorted((a, b) for a, b in world.mem.items() if a < STACK - 0x10000 or a > STACK + 0x10000))
