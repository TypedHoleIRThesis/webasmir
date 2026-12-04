"""C expressions in raises (E-Raise, §8 Step 5): parse, type, evaluate, encode for z3.

The subset agents write when they replace machine code by source: integer
constants and variables, unary - ~ ! +, casts, * / % + - << >> < <= > >= == !=
& ^ | && ||, and the conditional `c ? a : b`. Types follow C on LP64 (int 32,
long 64, …) with the integer promotions and the usual arithmetic conversions.

Undefined behaviour is part of the meaning (§8: `(x < 0) ? -x : x` is refuted
at x = INT_MIN, where `-x` overflows): every operation records the condition
under which it is undefined, both when evaluated concretely (raising `UB`) and
when encoded for z3 (a list of conditions the checker asks to be impossible).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

CTYPES = {
    "char": (8, True), "signed char": (8, True), "unsigned char": (8, False), "short": (16, True),
    "unsigned short": (16, False), "int": (32, True), "signed": (32, True), "signed int": (32, True),
    "unsigned": (32, False), "unsigned int": (32, False), "long": (64, True), "long int": (64, True),
    "unsigned long": (64, False), "long long": (64, True), "unsigned long long": (64, False),
    "size_t": (64, False), "ssize_t": (64, True), "intptr_t": (64, True), "uintptr_t": (64, False),
    **{f"int{n}_t": (n, True) for n in (8, 16, 32, 64)}, **{f"uint{n}_t": (n, False) for n in (8, 16, 32, 64)},
    **{f"i{n}": (n, True) for n in (8, 16, 32, 64)}, **{f"u{n}": (n, False) for n in (8, 16, 32, 64)},
}
_INT = (32, True)


class CSyntaxError(ValueError):
    pass


class UB(Exception):
    """The expression has undefined behaviour on these inputs."""


@dataclass(frozen=True)
class CNode:
    kind: str  # num var un bin cast cond
    op: str = ""
    args: tuple = ()
    value: int = 0
    name: str = ""
    type: tuple = _INT  # (bits, signed) after conversions


# ---- parsing ---------------------------------------------------------------------------------
_TOK = re.compile(r"\s*(0[xX][0-9a-fA-F]+[uUlL]*|\d+[uUlL]*|[A-Za-z_][A-Za-z0-9_]*|<<|>>|<=|>=|==|!=|&&|\|\||[-+*/%<>&^|!~?:()])")
_BIN = [["||"], ["&&"], ["|"], ["^"], ["&"], ["==", "!="], ["<", "<=", ">", ">="], ["<<", ">>"], ["+", "-"], ["*", "/", "%"]]


def parse_cexpr(text: str, types: dict[str, tuple] | None = None) -> CNode:
    """Parse and type a C expression; `types` gives the C type (bits, signed) of each variable
    (unknown variables are `int`; parsing alone only checks the syntax)."""
    toks = _tokens(text)
    p = _Parser(toks, types or {})
    e = p.conditional()
    if p.i != len(toks):
        raise CSyntaxError(f"unexpected {toks[p.i]!r} in {text!r}")
    return e


def _tokens(text: str) -> list[str]:
    out, i = [], 0
    text = text.strip()
    while i < len(text):
        m = _TOK.match(text, i)
        if not m or m.end() == i:
            raise CSyntaxError(f"cannot read {text[i:]!r}")
        out.append(m.group(1))
        i = m.end()
    return out


class _Parser:
    def __init__(self, toks, types):
        self.t, self.i, self.types = toks, 0, types

    def peek(self, k=0):
        return self.t[self.i + k] if self.i + k < len(self.t) else None

    def take(self, want=None):
        tok = self.peek()
        if tok is None or (want is not None and tok != want):
            raise CSyntaxError(f"expected {want or 'more'}, got {tok!r}")
        self.i += 1
        return tok

    def conditional(self):
        c = self.binary(0)
        if self.peek() == "?":
            self.take("?")
            a = self.conditional()
            self.take(":")
            b = self.conditional()
            t = _common(a.type, b.type)
            return CNode("cond", args=(c, _conv(a, t), _conv(b, t)), type=t)
        return c

    def binary(self, level):
        if level == len(_BIN):
            return self.unary()
        e = self.binary(level + 1)
        while self.peek() in _BIN[level]:
            op = self.take()
            r = self.binary(level + 1)
            e = _bin(op, e, r)
        return e

    def unary(self):
        tok = self.peek()
        if tok in ("-", "~", "+"):
            self.take()
            a = self.unary()
            t = _promote(a.type)
            return CNode("un", tok, (_conv(a, t),), type=t)
        if tok == "!":
            self.take()
            return CNode("un", "!", (self.unary(),), type=_INT)
        if tok == "(" and self._cast_ahead():
            self.take("(")
            name = []
            while self.peek() != ")":
                name.append(self.take())
            self.take(")")
            t = CTYPES[" ".join(name)]
            return CNode("cast", args=(self.unary(),), type=t)
        return self.primary()

    def _cast_ahead(self) -> bool:
        j, name = self.i + 1, []
        while j < len(self.t) and self.t[j] != ")":
            name.append(self.t[j])
            j += 1
        return " ".join(name) in CTYPES

    def primary(self):
        tok = self.take()
        if tok == "(":
            e = self.conditional()
            self.take(")")
            return e
        m = re.fullmatch(r"(0[xX][0-9a-fA-F]+|\d+)([uUlL]*)", tok)
        if m:
            v, suf = int(m.group(1), 0), m.group(2).lower()
            uns, lng = "u" in suf, "l" in suf
            if not lng and v <= (0xFFFFFFFF if uns else 0x7FFFFFFF):
                t = (32, not uns)
            elif not lng and m.group(1).lower().startswith("0x") and v <= 0xFFFFFFFF:
                t = (32, False)
            else:
                t = (64, not uns and v <= 0x7FFFFFFFFFFFFFFF)
            return CNode("num", value=v, type=t)
        if re.fullmatch(r"[A-Za-z_]\w*", tok):
            return CNode("var", name=tok, type=self.types.get(tok, _INT))
        raise CSyntaxError(f"unexpected {tok!r}")


def _promote(t):
    return _INT if t[0] < 32 else t


def _common(a, b):
    a, b = _promote(a), _promote(b)
    if a == b:
        return a
    if a[1] == b[1]:
        return a if a[0] >= b[0] else b
    s, u = (a, b) if a[1] else (b, a)
    if u[0] >= s[0]:
        return u
    return s  # the signed type is wider and represents every value of the unsigned one


def _conv(e: CNode, t) -> CNode:
    return e if e.type == t else CNode("cast", args=(e,), type=t)


def _bin(op, a, b):
    if op in ("&&", "||"):
        return CNode("bin", op, (a, b), type=_INT)
    if op in ("<<", ">>"):
        t = _promote(a.type)
        return CNode("bin", op, (_conv(a, t), _conv(b, _promote(b.type))), type=t)
    t = _common(a.type, b.type)
    a, b = _conv(a, t), _conv(b, t)
    if op in ("<", "<=", ">", ">=", "==", "!="):
        return CNode("bin", op, (a, b), type=_INT)
    return CNode("bin", op, (a, b), type=t)


def variables(e: CNode) -> set[str]:
    if e.kind == "var":
        return {e.name}
    return set().union(*(variables(a) for a in e.args)) if e.args else set()


# ---- concrete evaluation -----------------------------------------------------------------------
def _wrap(v, t):
    bits, signed = t
    v &= (1 << bits) - 1
    return v - (1 << bits) if signed and v >> (bits - 1) else v


def evaluate(e: CNode, env: dict[str, int]) -> int:
    """The value of e (as an integer of e.type); raises UB where C leaves it undefined."""
    k = e.kind
    if k == "num":
        return _wrap(e.value, e.type)
    if k == "var":
        return _wrap(env[e.name], e.type)
    if k == "cast":
        return _wrap(evaluate(e.args[0], env), e.type)  # GCC: out-of-range to signed wraps
    if k == "cond":
        return evaluate(e.args[1], env) if evaluate(e.args[0], env) else evaluate(e.args[2], env)
    bits, signed = e.type
    lo, hi = (-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if signed else (0, (1 << bits) - 1)
    if k == "un":
        a = evaluate(e.args[0], env)
        if e.op == "!":
            return int(not a)
        if e.op == "~":
            return _wrap(~a, e.type)
        if e.op == "+":
            return a
        r = -a
        if signed and not lo <= r <= hi:
            raise UB(f"-({a}) overflows {_name(e.type)}")
        return _wrap(r, e.type)
    if e.op == "&&":
        return int(bool(evaluate(e.args[0], env)) and bool(evaluate(e.args[1], env)))
    if e.op == "||":
        return int(bool(evaluate(e.args[0], env)) or bool(evaluate(e.args[1], env)))
    a, b = evaluate(e.args[0], env), evaluate(e.args[1], env)
    op = e.op
    if op in ("<", "<=", ">", ">=", "==", "!="):
        return int({"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b, "==": a == b, "!=": a != b}[op])
    if op in ("<<", ">>"):
        if b < 0 or b >= bits:
            raise UB(f"shift by {b}")
        if op == "<<":
            if signed and (a < 0 or a << b > hi):
                raise UB(f"{a} << {b} overflows {_name(e.type)}")
            return _wrap(a << b, e.type)
        return a >> b  # arithmetic on signed (implementation-defined: GCC shifts arithmetically)
    if op in ("/", "%"):
        if b == 0:
            raise UB("division by zero")
        q = int(a / b) if signed else a // b
        if signed and not lo <= q <= hi:
            raise UB(f"{a} / {b} overflows {_name(e.type)}")
        return _wrap(q if op == "/" else a - q * b, e.type)
    r = {"+": a + b, "-": a - b, "*": a * b, "&": a & b, "|": a | b, "^": a ^ b}[op]
    if signed and op in "+-*" and not lo <= r <= hi:
        raise UB(f"{a} {op} {b} overflows {_name(e.type)}")
    return _wrap(r, e.type)


def _name(t):
    return next((n for n, tt in CTYPES.items() if tt == t and " " not in n.replace("unsigned ", "")), str(t))


# ---- z3 ---------------------------------------------------------------------------------------
def to_z3(e: CNode, env: dict, ub: list):
    """e as a z3 bit-vector of e.type's width; appends to `ub` the conditions under which it is undefined."""
    import z3

    bits, signed = e.type
    k = e.kind
    if k == "num":
        return z3.BitVecVal(e.value & ((1 << bits) - 1), bits)
    if k == "var":
        return _resize(env[e.name], bits, signed)
    if k == "cast":
        a = to_z3(e.args[0], env, ub)
        return _resize(a, bits, e.args[0].type[1])
    if k == "cond":
        c = to_z3(e.args[0], env, ub)
        return z3.If(c != 0, to_z3(e.args[1], env, ub), to_z3(e.args[2], env, ub))
    one, zero = z3.BitVecVal(1, 32), z3.BitVecVal(0, 32)
    if k == "un":
        a = to_z3(e.args[0], env, ub)
        if e.op == "!":
            return z3.If(a == 0, one, zero)
        if e.op == "~":
            return ~a
        if e.op == "+":
            return a
        if signed:
            ub.append(a == z3.BitVecVal(1 << (bits - 1), bits))
        return -a
    if e.op in ("&&", "||"):
        a, b = to_z3(e.args[0], env, ub), to_z3(e.args[1], env, ub)
        f = z3.And if e.op == "&&" else z3.Or
        return z3.If(f(a != 0, b != 0), one, zero)
    a, b = to_z3(e.args[0], env, ub), to_z3(e.args[1], env, ub)
    op, asg = e.op, e.args[0].type[1]
    cmp = {"==": a == b, "!=": a != b}
    if op in cmp:
        return z3.If(cmp[op], one, zero)
    if op in ("<", "<=", ">", ">="):
        f = {"<": (a < b) if asg else z3.ULT(a, b), "<=": (a <= b) if asg else z3.ULE(a, b),
             ">": (a > b) if asg else z3.UGT(a, b), ">=": (a >= b) if asg else z3.UGE(a, b)}[op]
        return z3.If(f, one, zero)
    if op in ("<<", ">>"):
        bb = _resize(b, bits, e.args[1].type[1])
        ub.append(z3.Or(z3.UGE(bb, bits), bb < 0) if e.args[1].type[1] else z3.UGE(bb, bits))
        if op == "<<":
            if signed:
                ub.append(z3.Or(a < 0, z3.SignExt(bits, a) << z3.ZeroExt(bits, bb) > (1 << (bits - 1)) - 1))
            return a << bb
        return a >> bb if signed else z3.LShR(a, bb)
    if op in ("/", "%"):
        ub.append(b == 0)
        if signed:
            ub.append(z3.And(a == z3.BitVecVal(1 << (bits - 1), bits), b == -1))
            return a / b if op == "/" else z3.SRem(a, b)
        return z3.UDiv(a, b) if op == "/" else z3.URem(a, b)
    if op in ("+", "-", "*") and signed:
        wa, wb = z3.SignExt(bits, a), z3.SignExt(bits, b)
        w = {"+": wa + wb, "-": wa - wb, "*": wa * wb}[op]
        ub.append(z3.Or(w > (1 << (bits - 1)) - 1, w < -(1 << (bits - 1))))
    return {"+": a + b, "-": a - b, "*": a * b, "&": a & b, "|": a | b, "^": a ^ b}[op]


def _resize(v, bits, signed):
    import z3

    n = v.size()
    if n == bits:
        return v
    if n > bits:
        return z3.Extract(bits - 1, 0, v)
    return z3.SignExt(bits - n, v) if signed else z3.ZeroExt(bits - n, v)
