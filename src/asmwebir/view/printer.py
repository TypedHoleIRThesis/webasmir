"""Render a function's view as AsmWebIR text (the listings of Part A).

Names shown to the LLM are stable across the whole program: holes ?T1.., data
webs #d1.., code webs #c1.., value webs #w1.. are numbered by first
appearance in address order.
"""
from __future__ import annotations

import re

from ..ir.syntax import (
    BinOp, Branch, Call, CallStmt, Const, Conv, Expr, Function, Jump, Let, Load,
    Opaque, Phi, Program, Residual, Return, StackAddr, Store, UnOp, VarRef, _signed, addressable, split_addr,
    stmt_addr,
)
from ..lift.premises import Premises
from ..store.canon import Snapshot, TyNode
from ..store.checks import field_kind
from ..trace import rule
from .tree import FnView, Label, Param, VNode

OPS = {
    "Add": "+", "Sub": "-", "Mul": "*", "And": "&", "Or": "|", "Xor": "^", "Shl": "<<",
    "Shr": ">>", "Sar": ">>s", "Div": "/", "Mod": "%", "CmpEQ": "==", "CmpNE": "!=",
    "CmpLT": "<", "CmpLE": "<=", "CmpGT": ">", "CmpGE": ">=", "LogicalAnd": "&&", "LogicalOr": "||",
}


class Namer:
    def __init__(self, prog: Program, S: Snapshot, P: Premises):
        self.S, self.P = S, P
        self.holes: dict[str, str] = {}
        self.webs: dict[str, str] = {}
        self.codes: dict[str, str] = {}
        self.values: dict[str, str] = {}
        for fn in sorted(prog.functions.values(), key=lambda f: f.addr):
            self.code(fn.name)
        for t in P.terms:  # program order
            self.type_key(S.key(("tv", t)))
            self.value(t)

    def code(self, fn: str) -> str:
        c = self.S.code(fn)
        if c not in self.codes:
            self.codes[c] = f"#c{len(self.codes) + 1}"
        return self.codes[c]

    def web(self, w: str) -> str:
        if w not in self.webs:
            self.webs[w] = f"#d{len(self.webs) + 1}"
        return self.webs[w]

    def hole(self, k: str) -> str:
        if k not in self.holes:
            self.holes[k] = f"?T{len(self.holes) + 1}"
        return self.holes[k]

    def value(self, term: str) -> str:
        rep = self.P.value_webs.get(term, term)
        if rep not in self.values:
            self.values[rep] = f"#w{len(self.values) + 1}"
        return self.values[rep]

    def type_key(self, k: str, seen: set | None = None) -> None:
        seen = set() if seen is None else seen
        if k in seen:
            return  # recursive types (node->next)
        seen.add(k)
        node = self.S.node_by_key(k)
        if node.tag == "ptr":
            self.web(node.web)
            if node.to is not None:
                self.type_key(node.to.key(), seen)
        elif node.tag == "hole":
            self.hole(k)


class ViewPrinter:
    def __init__(self, prog: Program, S: Snapshot, P: Premises, namer: Namer | None = None,
                 names: dict[str, str] | None = None):
        self.prog, self.S, self.P = prog, S, P
        self.n = namer or Namer(prog, S, P)
        self.names = names or {}  # canonical name target (see store.checks.name_targets) -> name
        self.structs = S.structs  # declared structs (a draft adds its own)
        self.overrides: dict[str, tuple] = {}  # type-class key -> draft type (a draft's annotation edits)
        self.arity = S.arity  # code web -> parameter count (a draft adds or drops parameters)
        self._fn: str | None = None  # function being printed (its frame resolves &stack[o])
        self._params: dict[str, str] = {}  # parameter value id -> its param:<code>:<i> name
        self._frames: dict[str, list[tuple[int, int, tuple, str, str]]] = {}
        self.dead: set[tuple[str, int, int]] = set()  # (fn, at, nth) believed dead with evidence (E-Dead)

    @classmethod
    def for_store(cls, ks, namer: "Namer | None" = None) -> "ViewPrinter":
        """Printer of the store's current beliefs; the namer of the premise-only
        view keeps display numbers stable while claims arrive."""
        from ..claims.dsl import Dead, Name
        from ..store.checks import name_targets

        S = ks.snapshot()
        names: dict[str, str] = {}
        dead: set[tuple[str, int, int]] = set()
        obligations = getattr(ks, "obligations", None) or getattr(getattr(ks, "_ks", None), "obligations", {})
        for a in sorted(ks.beliefs(), key=lambda c: int(c[1:])):
            f = ks.claims[a].fact
            if isinstance(f, Name):
                names.setdefault(name_targets(S, f, ks.premises), f.name)
            elif isinstance(f, Dead) and f.target[0] == "stmt" and getattr(obligations.get(a), "status", "") in ("premise", "proved"):
                dead.add(f.target[1:])
        namer = namer or Namer(ks.prog, ks.snapshot(frozenset()), ks.premises)
        pr = cls(ks.prog, S, ks.premises, _Renamer(namer, S), names)
        pr.dead = dead
        return pr

    # -- types
    def ty(self, t: tuple) -> str:
        return self.node(self.S.node(t))

    def node(self, node: TyNode, depth: int = 0) -> str:
        if self.overrides and (t := self.overrides.get(node.key())) is not None:
            if t[0] == "ptr" and node.tag == "ptr":
                return f"ptr{self.n.web(node.web)} {self.decl_text(t[2])}"
            return self.decl_text(t)
        if node.tag == "hole":
            return self.n.hole(node.key())
        if node.tag == "ptr":
            inner = self.node(node.to, depth + 1) if node.to is not None and depth < 4 else "…"
            return f"ptr{self.n.web(node.web)} {inner}"
        if node.tag == "int":
            return f"{'i' if node.sign == 's' else 'u'}{node.bits}"
        if node.tag == "named":
            return node.name
        if node.tag == "flt":
            return f"f{node.bits}"
        if node.tag == "arr":
            inner = self.node(node.to, depth + 1) if node.to is not None and depth < 4 else "…"
            return f"{inner}[{node.bits}]"
        return "void"

    def decl_text(self, t: tuple) -> str:
        """A declaration type (claims.dsl form) as the view writes it."""
        tag = t[0]
        if tag == "int":
            return f"{'i' if t[2] == 's' else 'u'}{t[1]}"
        if tag == "flt":
            return f"f{t[1]}"
        if tag == "named":
            return t[1]
        if tag == "arr":
            return f"{self.decl_text(t[1])}[{t[2]}]"
        if tag == "ptr":
            return f"ptr {self.decl_text(t[2])}" if t[2] is not None else "ptr"
        if tag == "hole":
            return f"?{t[1]}"
        if tag in ("tv", "param", "ret"):
            try:
                return self.ty(t)
            except KeyError:
                return "□"
        return tag

    def decl(self, node) -> tuple | None:
        """A class's declaration type: the draft's override, else what the store believes."""
        if self.overrides and (t := self.overrides.get(node.key())) is not None and t[0] in ("named", "arr", "int", "flt", "ptr"):
            return t
        return _decl(node)

    def kind(self, k: str) -> str:
        n, m, c = self.S.kind_of(k)
        return f"[{n}, {m}, {c}]" if n.startswith(">") else f"[{n},{m},{c}]"

    # -- expressions
    def var(self, v) -> str:
        rep = self.P.value_webs.get(v.id, v.id)
        # a parameter named by its position (param:<code>:<i>) keeps that name in the body too
        return self.names.get(f"value:{rep}") or self._params.get(v.id, v.name)

    def fn_name(self, fn: str) -> str:
        return self.names.get(f"code:{self.S.code(fn)}", fn)

    # -- typed accesses: S-Field (structify), S-Index / T-Index (arrayify)
    @rule("S-Field", "S-Index", "T-Index")
    def access(self, addr: Expr, size: int | None) -> VNode | None:
        """The typed lvalue an address denotes, or None when the beliefs do not fit it exactly.

        `size` is the width of a load or store; None for an address used as a value (the
        caller prints `&lvalue`). The base is a pointer whose pointee is believed typed
        (`a0->f`, `a0[i].f`, `(*a0)[i]`, `*a0`) or a stack slot inside a typed frame object
        (`local_88.f`). Index terms `x * s` select elements of size s. An access that does
        not land exactly on a field or element of its width stays raw (None).
        """
        parts = self._decompose(addr)
        if parts is None:
            return None
        base, off, idx = parts
        if isinstance(base, StackAddr):
            obj = self._frame_object(base.offset + off)
            if obj is None:
                return None
            start, _size, t, name, _shown = obj
            path = self._walk(t, base.offset + off - start, idx, size)
            return None if path is None else VNode("access", [name, *_flat(path)])
        t = self._pointee(base)
        if t is None:
            return None
        v = self.expr(base)
        es = self._size(t)
        j = next((i for i, (_, s) in enumerate(idx) if s == es), None) if es else None
        if j is not None:  # strided access through a pointer to elements: a0[i]
            q, r = divmod(off, es)
            path = self._walk(t, r, idx[:j] + idx[j + 1:], size)
            return None if path is None else VNode("access", [v, "[", *self._index(idx[j][0], q), "]", *_flat(path)])
        path = self._walk(t, off, idx, size)
        if path is None or (not path and size is None):
            return None  # the pointer itself: printed as is
        if not path:
            return VNode("access", ["*", v])
        if path[0][0].startswith("."):
            return VNode("access", [v, "->", path[0][0][1:], *path[0][1:], *_flat(path[1:])])
        return VNode("access", ["(*", v, ")", *_flat(path)])

    def _walk(self, t: tuple, off: int, idx: list, size: int | None) -> list[list] | None:
        """Path segments (`.f`, `[i]`) from an object of declared type t to the accessed part;
        each segment is a list of parts (strings and index nodes)."""
        if size is None and off == 0 and not idx:
            return []  # the address of t itself
        structs = self.structs
        if t[0] == "named" and t[1] in structs:
            for o, name, ft in structs[t[1]].fields:
                k = field_kind(ft, structs)
                if off == o or (k and o < off < o + k[0]):
                    rest = self._walk(ft, off - o, idx, size)
                    if rest is not None:  # overlapping fields: the first one that fits
                        return [[f".{name}"]] + rest
            return None
        if t[0] == "arr":
            es = self._size(t[1])
            if not es:
                return None
            q, r = divmod(off, es)
            j = next((i for i, (_, s) in enumerate(idx) if s == es), None)
            if j is None:
                if not 0 <= q < t[2]:
                    return None
                ix, rest_idx = [str(q)], idx
            else:
                ix, rest_idx = self._index(idx[j][0], q), idx[:j] + idx[j + 1:]
            rest = self._walk(t[1], r, rest_idx, size)
            return None if rest is None else [["[", *ix, "]"]] + rest
        if idx or off != 0:
            return None
        return [] if self._size(t) == size else None

    def _size(self, t: tuple) -> int | None:
        k = field_kind(t, self.structs)
        return k[0] if k else None

    def _index(self, e: Expr, q: int) -> list:
        i = self.expr(e)
        return [i] if q == 0 else [i, f" + {q}"] if q > 0 else [i, f" - {-q}"]

    def _decompose(self, e: Expr) -> tuple[VarRef | StackAddr, int, list[tuple[Expr, int]]] | None:
        """`base + Σ xᵢ·sᵢ + c` for a pointer variable or stack slot base; None otherwise."""
        terms: list[Expr] = []
        off = 0

        def flat(x: Expr) -> bool:
            nonlocal off
            if isinstance(x, BinOp) and x.op == "Add":
                return flat(x.a) and flat(x.b)
            if isinstance(x, BinOp) and x.op == "Sub" and isinstance(x.b, Const):
                off -= _signed(x.b.value, x.b.bits)
                return flat(x.a)
            if isinstance(x, Const):
                off += _signed(x.value, x.bits)
            else:
                terms.append(x)
            return True

        if not flat(e):
            return None
        base = next((x for x in terms if isinstance(x, StackAddr) or self._is_ptr_var(x)), None)
        if base is None:
            return None
        idx = []
        for x in terms:
            if x is base:
                continue
            if isinstance(x, BinOp) and x.op == "Mul" and isinstance(x.b, Const):
                idx.append((x.a, _signed(x.b.value, x.b.bits)))
            elif isinstance(x, BinOp) and x.op == "Mul" and isinstance(x.a, Const):
                idx.append((x.b, _signed(x.a.value, x.a.bits)))
            elif isinstance(x, BinOp) and x.op == "Shl" and isinstance(x.b, Const):
                idx.append((x.a, 1 << x.b.value))
            elif isinstance(x, StackAddr) or self._is_ptr_var(x):
                return None  # two pointer bases: not an object access
            else:
                idx.append((x, 1))
        return base, off, idx

    def _is_ptr_var(self, x: Expr) -> bool:
        return isinstance(x, VarRef) and (x.var.id in self.P.pointers
                                          or self.S.node(("tv", x.var.id)).tag == "ptr")

    def _pointee(self, base: VarRef) -> tuple | None:
        """Declared type of what `base` points at: its displayed `ptr T`, else its access hole."""
        node = self.S.node(("tv", base.var.id))
        if node.tag == "ptr" and node.to is not None:
            t = self.decl(node.to)
            if t is not None:
                return t
        h = self.P.pointers.get(base.var.id)
        return self.decl(self.S.node(("hole", h))) if h is not None else None

    def _frame_object(self, off: int) -> tuple[int, int, tuple, str, str] | None:
        """The typed stack object of the current function containing frame offset `off`."""
        return next((o for o in self._frame() if o[0] <= off < o[0] + o[1]), None)

    def _frame(self) -> list[tuple[int, int, tuple, str, str]]:
        """Typed stack objects (start, size, type, name, shown type): escaping slots
        `&stack[o]` whose pointee is believed typed, e.g. by S-Arg into a typed parameter.

        Objects that overlap another one are dropped (ambiguous: no typed form for them).
        """
        fn = self._fn
        if fn is None:
            return []
        if fn not in self._frames:
            objs = []
            prefix = f"{fn}.&stack"
            for term in self.P.terms:
                if not term.startswith(prefix):
                    continue
                node = self.S.node(("tv", term))
                t = self.decl(node.to) if node.tag == "ptr" and node.to is not None else None
                size = self._size(t) if t is not None else None
                if size:
                    start = int(term[len(prefix):])
                    name = f"local_{-start}" if start < 0 else f"stack_{start}"
                    objs.append((start, size, t, name, self.node(node.to)))
            self._frames[fn] = sorted((o for o in objs if not any(
                p is not o and p[0] < o[0] + o[1] and o[0] < p[0] + p[1] for p in objs)), key=lambda o: o[0])
        return self._frames[fn]

    def expr(self, e: Expr) -> VNode:
        if isinstance(e, VarRef):
            return VNode("var", [self.var(e.var)], e, ("tv", e.var.id))
        if isinstance(e, Const):
            v = e.value
            return VNode("const", [str(v) if v < 4096 else hex(v)], e)
        if isinstance(e, Load):
            lv = self.access(e.addr, e.size)
            if lv is not None:
                lv.term = e
                return lv
            base, off = split_addr(e.addr)
            slot_cls = self._slot_class(e)
            return VNode("load", [f"load[{e.size},{slot_cls}](", self.expr(base), f" + {off})"], e)
        if isinstance(e, StackAddr) or (isinstance(e, BinOp) and e.op in ("Add", "Sub")):
            lv = self.access(e, None)
            if lv is not None:
                return VNode("addr", ["&", lv], e)
        if isinstance(e, BinOp):
            if e.op == "CmpEQ" and isinstance(e.b, Const) and e.b.value == 0 and self._is_ptr(e.a):
                return VNode("bin", [self.expr(e.a), " == null"], e)
            if e.op == "CmpNE" and isinstance(e.b, Const) and e.b.value == 0 and self._is_ptr(e.a):
                return VNode("bin", [self.expr(e.a), " != null"], e)
            return VNode("bin", ["(", self.expr(e.a), f" {OPS.get(e.op, e.op)} ", self.expr(e.b), ")"], e)
        if isinstance(e, UnOp):
            return VNode("un", ["-" if e.op == "Neg" else "~", self.expr(e.a)], e)
        if isinstance(e, Conv):
            if e.from_bits == 32 and e.to_bits == 64 and not e.signed:
                return self.expr(e.a)  # register zero-extension: not a source-level cast
            if e.from_bits == 64 and e.to_bits == 32 and isinstance(e.a, VarRef) and self.P.eff_bits.get(e.a.var.id) == 32:
                return self.expr(e.a)
            return VNode("cast", [f"({'s' if e.signed else 'u'}{e.to_bits})", self.expr(e.a)], e)
        if isinstance(e, Call):
            return self.call(e)
        if isinstance(e, Phi):
            parts: list = ["φ("]
            for i, (b, v) in enumerate(e.srcs):
                parts += ([", "] if i else []) + [f"L_{b:x}: ", self.expr(v)]
            return VNode("phi", parts + [")"], e)
        if isinstance(e, StackAddr):
            return VNode("stack", [f"&stack[{e.offset}]"], e)
        if isinstance(e, Opaque):
            return VNode("opaque", [f"⟨{e.text}⟩"], e)
        return VNode("other", [str(e)], e)

    def call(self, c: Call) -> VNode:
        args: list = []
        for i, a in enumerate(c.args):
            args += ([", "] if i else []) + [self.expr(a)]
        if isinstance(c.target, str):
            if c.target in self.prog.functions:
                return VNode("call", [self.fn_name(c.target), "(", *args, ")"], c, ("ret", c.target))
            return VNode("call", [c.target, "(", *args, ")"], c)
        cw = self.n.code(c.targets[0]) if c.targets else "#c?"
        return VNode("call", [f"call{cw} *", self.expr(c.target), "(", *args, ")"], c,
                     ("ret", c.targets[0]) if c.targets else None)

    def _is_ptr(self, e: Expr) -> bool:
        if isinstance(e, VarRef):
            return self.S.node(("tv", e.var.id)).tag == "ptr"
        if isinstance(e, Load):
            return self._slot_class(e) == "ptr"
        return False

    def _slot_class(self, load: Load) -> str:
        base, off = split_addr(load.addr)
        if isinstance(base, VarRef):
            h = self.P.pointers.get(base.var.id)
            if h is None:  # a variable the structured view coalesced: any pointer of its value web
                if not hasattr(self, "_web_pointers"):
                    self._web_pointers = {}
                    for v, hh in self.P.pointers.items():
                        self._web_pointers.setdefault(self.P.value_webs.get(v, v), hh)
                h = self._web_pointers.get(self.P.value_webs.get(base.var.id, base.var.id))
            if h is not None:
                try:
                    k = self.S.key(("at", ("hole", h), off))
                except KeyError:  # an access the premises modelled differently (indexed / global)
                    return "?"
                return self.S.kind_of(k)[2]
        return "?"

    # -- statements
    def function(self, fn: Function) -> str:
        return self.tree(fn).text()

    def type_node(self, t: tuple) -> VNode:
        try:
            return VNode("type", [self.ty(t)], None, t)
        except KeyError:  # a parameter a draft adds (A-AddParam) has no class in the store yet
            return VNode("type", ["□"], None, t)

    def tree(self, fn: Function) -> FnView:
        S, n = self.S, self.n
        code = S.code(fn.name)
        self._params = {p.id: nm for i, p in enumerate(fn.params)
                        if (nm := self.names.get(f"param:{code}:{i}"))}
        params = []
        for i, p in enumerate(fn.params):
            pn, nm = self.var(p), self.names.get(f"param:{code}:{i}")
            if nm and pn.startswith(p.name):
                pn = nm + pn[len(p.name):]
            params.append(Param(i, pn, n.value(p.id), self.type_node(("tv", p.id)), p.id))
        arity = self.arity.get(code, len(fn.params))
        for i in range(len(fn.params), arity):  # A-AddParam: the code web requires more parameters
            params.append(Param(i, self.names.get(f"param:{code}:{i}", f"a{i}"), "",
                                self.type_node(("param", fn.name, i)), None))
        ret = self.type_node(("ret", fn.name)) if fn.returns_value else None
        self._fn = fn.name
        locals_ = [(start, name, shown) for start, _size, _t, name, shown in self._frame()]
        items: list = []
        defined: set[str] = {p.id for p in fn.params}
        seen: dict[int, int] = {}
        for i, b in enumerate(fn.blocks):
            if i > 0 or any(isinstance(s, Jump | Branch) for s in fn.stmts):
                items.append(Label(b.addr))
            for s in b.stmts:
                if addressable(s):
                    at = stmt_addr(s)
                    seen[at] = seen.get(at, 0) + 1
                    if (fn.name, at, seen[at]) in self.dead:
                        continue
                items.append(self.stmt(s, defined))
        view = FnView(fn, n.code(fn.name), self.fn_name(fn.name), params, ret, locals_, items, self.holes_section(fn))
        body = "\n".join([view.header(), "{", *view.body_lines(), "}", *view.holes])
        view.types = [d for d in self.structs_section(fn) if re.search(rf"\b{d.split()[1]}\b", body)]
        return view

    def structs_section(self, fn: Function) -> list[str]:
        from ..claims.dsl import _rt

        out = []
        for name, d in sorted(self.structs.items()):
            body = "; ".join(f"{o}: {n}: {_rt(t)}" for o, n, t in d.fields)
            out.append(f"struct {name} {{ {body} }}" + (f" size {d.size}" if d.size else ""))
        return out

    def stmt(self, s, defined: set[str]) -> VNode:
        if isinstance(s, Let):
            vid = s.var.id
            binder = VNode("binder", [self.var(s.var)], s.var, ("tv", vid))
            if vid not in defined:
                defined.add(vid)
                head = ["let ", binder, self.n.value(vid), ": ", self.type_node(("tv", vid))]
            else:
                head = [binder]
            return VNode("let", [*head, " = ", self.expr(s.expr), ";"], s, ("tv", vid), s.at)
        if isinstance(s, Store):
            lv = self.access(s.addr, s.size)
            if lv is not None:
                return VNode("store", [lv, " = ", self.expr(s.data), ";"], s, None, s.at)
            base, off = split_addr(s.addr)
            return VNode("store", [f"store[{s.size}](", self.expr(base), f" + {off}) = ", self.expr(s.data), ";"], s, None, s.at)
        if isinstance(s, CallStmt):
            if s.ret is not None:
                defined.add(s.ret.id)
                binder = VNode("binder", [self.var(s.ret)], s.ret, ("tv", s.ret.id))
                return VNode("callstmt", ["let ", binder, self.n.value(s.ret.id), ": ", self.type_node(("tv", s.ret.id)),
                                          " = ", self.call(s.call), ";"], s, ("tv", s.ret.id), s.at)
            return VNode("callstmt", [self.call(s.call), ";"], s, None, s.at)
        if isinstance(s, Branch):
            return VNode("branch", ["if (", self.expr(s.cond), f") goto L_{s.then:x} else goto L_{s.els:x};"], s, None, s.at)
        if isinstance(s, Jump):
            return VNode("jump", [f"goto L_{s.target:x};"], s, None, s.at)
        if isinstance(s, Return):
            parts = ["return;"] if s.value is None else ["return ", self.expr(s.value), ";"]
            return VNode("return", parts, s, None, s.at)
        if isinstance(s, Residual):
            return VNode("resid", [f"asm{{{s.lo:x}..{s.hi:x}}}  // {s.reason}"], s, None, s.lo)
        return VNode("other", [str(s)], s)

    def holes_section(self, fn: Function) -> list[str]:
        """Every hole visible in this function, with its kind and open layout."""
        keys: list[str] = []

        def visit(node: TyNode | None, depth=0):
            if node is None or depth > 6:
                return
            if node.tag == "hole" and node.key() not in self.S.ptr_shape:
                k = node.key()
                if k not in keys:
                    keys.append(k)
                    info = self.S.kinds.get(k)
                    if info:
                        for o in sorted(info.layout):
                            slot = self.S.node(info.layout[o].slot)
                            if slot.tag != "hole" or self._interesting(slot):
                                visit(slot, depth + 1)
            elif node.tag == "ptr":
                visit(node.to, depth + 1)

        terms = [p.id for p in fn.params] + [
            t for t in self.P.terms if t.startswith(fn.name + ".") and "@" not in t
        ]
        for t in terms:
            visit(self.S.node(("tv", t)))
        if fn.returns_value:
            visit(self.S.node(("ret", fn.name)))
        out = []
        for k in sorted(keys, key=lambda k: int(self.n.hole(k)[2:])):
            info = self.S.kinds.get(k)
            line = f"{self.n.hole(k)} :: {self.kind(k)}"
            if info and info.layout:
                fields = []
                for o in sorted(info.layout):
                    slot = self.S.node(info.layout[o].slot)
                    shown = self.kind(slot.key()) if slot.tag == "hole" and not self._interesting(slot) else self.node(slot)
                    fields.append(f"{o}: {shown}")
                line += "  :> { " + ", ".join(fields) + " }"
            if info and info.strides:
                line += f"  stride {','.join(map(str, sorted(info.strides)))}"
            if info and info.bounds:
                line += f", ?n >= {max(info.bounds)} elements"
            out.append(line)
        return out

    def _interesting(self, slot: TyNode) -> bool:
        info = self.S.kinds.get(slot.key())
        return bool(info and info.layout)


def _flat(segments: list[list]) -> list:
    return [p for seg in segments for p in seg]


class _Renamer(Namer):
    """Display numbering of an earlier snapshot, re-keyed onto a newer one."""

    def __init__(self, base: Namer, S: Snapshot):
        self.S, self.P = S, base.P
        self.holes, self.webs, self.codes, self.values = {}, {}, {}, dict(base.values)
        bS = base.S
        for k, name in base.holes.items():
            rep = _rep_for(bS, base.P, k)
            if rep is not None:
                nk = S.key(rep)
                self.holes.setdefault(nk, name)
        for w, name in base.webs.items():
            self.webs.setdefault(S.web(w), name)
        for c, name in base.codes.items():
            self.codes.setdefault(S.code(c), name)
        self._next = (len(base.holes), len(base.webs), len(base.codes))

    def hole(self, k):
        if k not in self.holes:
            self.holes[k] = f"?T{self._next[0] + 1 + sum(1 for v in self.holes.values() if int(v[2:]) > self._next[0])}"
        return self.holes[k]


def _decl(n) -> tuple | None:
    """A decoded type as a declaration type (claims.dsl form), or None when not believed."""
    tag = n.tag
    if tag == "named":
        return ("named", n.name)
    if tag == "int":
        return ("int", n.bits, n.sign)
    if tag == "flt":
        return ("flt", n.bits)
    if tag == "ptr":
        return ("ptr", None, None)
    if tag == "arr" and n.to is not None:
        inner = _decl(n.to)
        return None if inner is None else ("arr", inner, n.bits)
    return None


def _rep_for(S: Snapshot, P: Premises, k: str):
    for t, kk in S._key.items():
        if kk == k:
            return t
    return None
