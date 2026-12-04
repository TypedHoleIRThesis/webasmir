"""Lifted AsmWebIR terms (Part C, section 19.1).

These are the *raw* terms produced by the lifter. Types are not stored here:
every variable's type lives in the knowledge store as `type_of(var.id)`.
Every statement carries provenance (`at`, the instruction address).
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Var:
    fn: str
    name: str  # "a0" for parameters, "v6" for SSA values
    bits: int = 64

    @property
    def id(self) -> str:
        return f"{self.fn}.{self.name}"


# ---- expressions -----------------------------------------------------------

@dataclass(frozen=True)
class Const:
    value: int
    bits: int


@dataclass(frozen=True)
class VarRef:
    var: Var


@dataclass(frozen=True)
class BinOp:
    op: str  # Add Sub Mul And Or Xor Shl Shr Sar CmpEQ CmpNE CmpLT CmpLE CmpGT CmpGE
    a: "Expr"
    b: "Expr"
    bits: int
    signed: bool = False


@dataclass(frozen=True)
class UnOp:
    op: str  # Neg Not
    a: "Expr"
    bits: int


@dataclass(frozen=True)
class Conv:
    a: "Expr"
    from_bits: int
    to_bits: int
    signed: bool = False


@dataclass(frozen=True)
class Load:
    addr: "Expr"
    size: int  # bytes
    at: int


@dataclass(frozen=True)
class Call:
    target: "Expr | str"  # function name for direct/external calls, expression for indirect
    args: tuple["Expr", ...]
    at: int
    targets: tuple[str, ...] = ()  # resolved targets of an indirect call (call table)


@dataclass(frozen=True)
class Phi:
    srcs: tuple[tuple[int, "Expr"], ...]  # (predecessor block, value)


@dataclass(frozen=True)
class StackAddr:
    """Address of the current frame's stack slot at `offset` (an escaping local)."""
    offset: int


@dataclass(frozen=True)
class Opaque:
    """An AIL expression the lifter does not model; kept with its text."""
    text: str
    bits: int


Expr = Const | VarRef | BinOp | UnOp | Conv | Load | Call | Phi | StackAddr | Opaque


# ---- statements ------------------------------------------------------------

@dataclass(frozen=True)
class Let:
    var: Var
    expr: Expr
    at: int


@dataclass(frozen=True)
class Store:
    addr: Expr
    data: Expr
    size: int
    at: int


@dataclass(frozen=True)
class CallStmt:
    call: Call
    ret: Var | None
    at: int


@dataclass(frozen=True)
class Branch:
    cond: Expr
    then: int
    els: int
    at: int


@dataclass(frozen=True)
class Jump:
    target: int
    at: int


@dataclass(frozen=True)
class Return:
    value: Expr | None
    at: int


@dataclass(frozen=True)
class Residual:
    lo: int
    hi: int
    reason: str


Stmt = Let | Store | CallStmt | Branch | Jump | Return | Residual


@dataclass
class Block:
    addr: int
    stmts: list[Stmt] = field(default_factory=list)


@dataclass
class Function:
    name: str  # stable id, e.g. "sub_401136"
    addr: int
    size: int
    params: list[Var]
    blocks: list[Block]
    returns_value: bool = True
    symbol: str | None = None  # symbol name if the binary has one (never shown as a claim)
    copy_chunks: frozenset[int] = frozenset()  # addresses of block-copy chunk loads/stores (lift.angr_frontend.block_copy_stores)

    @property
    def stmts(self):
        for b in self.blocks:
            yield from b.stmts


@dataclass
class Program:
    path: str
    functions: dict[str, Function]
    externals: dict[int, str]  # PLT address -> imported name
    call_tables: dict[int, tuple[str, ...]]  # table address -> function names

    def by_addr(self, addr: int) -> Function | None:
        for f in self.functions.values():
            if f.addr == addr:
                return f
        return None


def split_addr(e: Expr) -> tuple[Expr, int]:
    """Decompose `base + const` (possibly nested) into (base, offset)."""
    if isinstance(e, BinOp) and e.op == "Add":
        if isinstance(e.b, Const):
            base, off = split_addr(e.a)
            return base, off + _signed(e.b.value, e.b.bits)
        if isinstance(e.a, Const):
            base, off = split_addr(e.b)
            return base, off + _signed(e.a.value, e.a.bits)
    if isinstance(e, BinOp) and e.op == "Sub" and isinstance(e.b, Const):
        base, off = split_addr(e.a)
        return base, off - _signed(e.b.value, e.b.bits)
    return e, 0


def _signed(v: int, bits: int) -> int:
    v &= (1 << bits) - 1
    return v - (1 << bits) if v >> (bits - 1) else v


def stmt_addr(s) -> int:
    """The instruction address a statement carries (its provenance)."""
    return getattr(s, "at", 0) or getattr(s, "lo", 0)


def addressable(s) -> bool:
    """A statement `@addr#k` can name: anything but a φ (views never show φs once structured)."""
    return not (isinstance(s, Let) and isinstance(s.expr, Phi))


def stmt_at(fn: "Function", at: int, nth: int = 1):
    """The nth addressable statement of fn at instruction `at` (1-based), or None."""
    hits = [s for s in fn.stmts if stmt_addr(s) == at and addressable(s)]
    return hits[nth - 1] if 0 < nth <= len(hits) else None


def stmt_nth(fn: "Function", s) -> int:
    """k such that s is stmt_at(fn, its address, k)."""
    at = stmt_addr(s)
    hits = [x for x in fn.stmts if stmt_addr(x) == at and addressable(x)]
    return next((i + 1 for i, x in enumerate(hits) if x is s), 1)


def var_refs(node) -> set[str]:
    """Ids of every variable read by a statement or expression (not the ones it defines)."""
    out: set[str] = set()
    todo = [node]
    while todo:
        n = todo.pop()
        if isinstance(n, VarRef):
            out.add(n.var.id)
        elif isinstance(n, Let):
            todo.append(n.expr)
        elif isinstance(n, CallStmt):
            todo.append(n.call)
        elif isinstance(n, Phi):
            todo.extend(v for _, v in n.srcs)
        elif isinstance(n, Call):
            todo.extend(n.args)
            if not isinstance(n.target, str):
                todo.append(n.target)
        elif isinstance(n, (BinOp,)):
            todo += [n.a, n.b]
        elif isinstance(n, (UnOp, Conv)):
            todo.append(n.a)
        elif isinstance(n, Load):
            todo.append(n.addr)
        elif isinstance(n, Store):
            todo += [n.addr, n.data]
        elif isinstance(n, Branch):
            todo.append(n.cond)
        elif isinstance(n, Return) and n.value is not None:
            todo.append(n.value)
    return out
