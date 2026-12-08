"""Structured views (§23 S-Rewrite, §24 V-Extract): the lifted CFG as `if` / `while` / `do`.

A function's raw view is a flat CFG in SSA form. `structure(fn)` rewrites it
into a structured body with a fixed library of sound rewrites, each of which
preserves the meaning of every statement it touches:

  copy-propagation   `let x = y;` (SSA copy) is dropped and x is read as y
  load-CSE           a load repeated in the same block, with no store or call in
                     between, reads the variable the first load defined
  out-of-SSA         a φ becomes copies at the end of its predecessors; φ-related
                     variables that do not interfere are coalesced into one
  structuring        a reducible CFG becomes `if (c) {…} [else {…}]`, `while (c) {…}`
                     (test at the head) or `do {…} while (c);` (test at the latch)
  else-after-return  `if (c) { …; return …; } else { B }` is `if (c) { …; return …; } B`

When a rewrite's side condition does not hold (an irreducible CFG, a loop with
several exits, a break or continue, interfering φ variables on a critical
edge, residual code), `structure` reports why and the view stays flat: the raw
form is always available (V-Raw). The result's statements are IR statements;
`origin` maps each back to the lifted statement it came from (None for a copy
the out-of-SSA rewrite introduced).
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

from ..ir.syntax import (
    BinOp, Branch, Call, CallStmt, Conv, Jump, Let, Load, Phi, Residual, Return, Store, UnOp, Var, VarRef, var_refs,
)
from ..trace import rule
from .structure import CondRef, Ctx


class Unstructured(Exception):
    pass


@dataclass
class Structured:
    items: list  # Label-free: statements and Ctx
    stmts: list  # every statement of the structured body, in order
    origin: dict = field(default_factory=dict)  # id(statement) -> lifted statement (None: an out-of-SSA copy)
    rewrites: list = field(default_factory=list)


@rule("S-Rewrite")
def structure(fn) -> Structured:
    """The structured body of fn; raises Unstructured (with the reason) if a rewrite does not apply."""
    if any(isinstance(s, Residual) for s in fn.stmts):
        raise Unstructured("residual code")
    if not fn.blocks:
        raise Unstructured("no blocks")
    blocks = [(b.addr, list(b.stmts)) for b in fn.blocks]
    origin = {id(s): s for _, ss in blocks for s in ss}
    rewrites = []
    params = {p.id for p in fn.params}
    if _copy_propagate(blocks, params, origin):
        rewrites.append("copy-propagation")
    if _load_cse(blocks, origin):
        rewrites.append("load-CSE")
    succ = _succs(blocks)
    if _out_of_ssa(blocks, succ, params, fn, origin):
        rewrites.append("out-of-SSA")
    items = _Structurer(blocks, succ).run()
    items, elided = _else_after_return(items)
    rewrites.append("structuring")
    if elided:
        rewrites.append("else-after-return")
    stmts = list(_walk(items))
    return Structured(items, stmts, {id(s): origin.get(id(s)) for s in stmts}, rewrites)


# ---- rewrites on the SSA blocks --------------------------------------------------------

def _defs(s):
    if isinstance(s, Let):
        return [s.var]
    if isinstance(s, CallStmt) and s.ret is not None:
        return [s.ret]
    return []


def _copy_propagate(blocks, params, origin) -> bool:
    counts: dict[str, int] = {}
    for _, ss in blocks:
        for s in ss:
            for v in _defs(s):
                counts[v.id] = counts.get(v.id, 0) + 1
    copies = {}
    for _, ss in blocks:
        for s in ss:
            if (isinstance(s, Let) and isinstance(s.expr, VarRef) and s.var.id not in params
                    and counts.get(s.var.id) == 1 and s.var.bits == s.expr.var.bits
                    and (s.expr.var.id in params or counts.get(s.expr.var.id) == 1)):
                copies[s.var.id] = s.expr
    if not copies:
        return False
    for k in list(copies):  # resolve chains x = y = z
        seen = {k}
        while isinstance(copies[k], VarRef) and copies[k].var.id in copies and copies[k].var.id not in seen:
            seen.add(copies[k].var.id)
            copies[k] = copies[copies[k].var.id]
    for i, (a, ss) in enumerate(blocks):
        out = []
        for s in ss:
            if isinstance(s, Let) and s.var.id in copies:
                continue
            new = _subst(s, copies)
            origin[id(new)] = origin.get(id(s), s)
            out.append(new)
        blocks[i] = (a, out)
    return True


def _load_cse(blocks, origin) -> bool:
    changed = False
    for i, (a, ss) in enumerate(blocks):
        avail: dict[tuple, VarRef] = {}
        out = []
        for s in ss:
            if avail:
                new = _subst_loads(s, avail)
                if new is not s:
                    origin[id(new)] = origin.get(id(s), s)
                    changed = True
                s = new
            if isinstance(s, (Store, CallStmt)) or _has_call(s):
                avail.clear()
            if isinstance(s, Let) and isinstance(s.expr, Load):
                avail[(s.expr.addr, s.expr.size)] = VarRef(s.var)
            out.append(s)
        blocks[i] = (a, out)
    return changed


def _out_of_ssa(blocks, succ, params, fn, origin) -> bool:
    """φs become copies at the end of their predecessors; φ-related variables that do not
    interfere are coalesced (renamed to one variable)."""
    phis = [(a, s) for a, ss in blocks for s in ss if isinstance(s, Let) and isinstance(s.expr, Phi)]
    if not phis:
        return False
    index = {a: i for i, (a, _) in enumerate(blocks)}
    live_in, _ = _liveness(blocks, succ)
    copies: dict[int, list[Let]] = {}
    for b, phi in phis:
        for pred, e in phi.expr.srcs:
            if pred not in index:
                raise Unstructured(f"φ source from unknown block {pred:x}")
            for other in succ[pred]:  # the copy runs on every edge out of pred (no edge splitting)
                if other != b and phi.var.id in live_in.get(other, set()):
                    raise Unstructured(f"φ {phi.var.name} is live on another edge out of {pred:x}")
            copies.setdefault(pred, []).append(Let(phi.var, e, phi.at))
    for pred, cs in copies.items():  # parallel copies: no copy may read another's destination
        dests = {c.var.id for c in cs}
        if any(var_refs(c.expr) & (dests - {c.var.id}) for c in cs):
            raise Unstructured(f"φ copies into {pred:x} form a cycle")
    for i, (a, ss) in enumerate(blocks):
        ss = [s for s in ss if not (isinstance(s, Let) and isinstance(s.expr, Phi))]
        cs = copies.get(a, [])
        for c in cs:
            origin[id(c)] = None
        if ss and isinstance(ss[-1], (Branch, Jump)):
            ss = ss[:-1] + cs + [ss[-1]]
        else:
            ss = ss + cs
        blocks[i] = (a, ss)
    # coalesce
    pairs = [(phi.var, e.var) for _, phi in phis for _, e in phi.expr.srcs if isinstance(e, VarRef)]
    inter = _interference(blocks, succ)
    parent: dict[str, str] = {}
    var_of: dict[str, Var] = {p.id: p for p in fn.params}
    for _, ss in blocks:
        for s in ss:
            for v in _defs(s):
                var_of.setdefault(v.id, v)

    def find(x):
        while parent.get(x, x) != x:
            x = parent[x]
        return x

    members: dict[str, set[str]] = {}
    for x, y in pairs:
        var_of.setdefault(y.id, y)
        rx, ry = find(x.id), find(y.id)
        if rx == ry:
            continue
        mx, my = members.get(rx, {rx}), members.get(ry, {ry})
        if any((u, w) in inter for u in mx for w in my):
            continue
        if len({m for m in mx | my if m in params}) > 1:
            continue  # two parameters cannot become one variable
        keep, drop = (ry, rx) if ry in params else (rx, ry)  # a parameter keeps its name; else the φ's
        parent[drop] = keep
        members[keep] = mx | my
    rename = {v: var_of[find(v)] for v in var_of if find(v) != v}
    if rename:
        for i, (a, ss) in enumerate(blocks):
            out = []
            for s in ss:
                new = _subst(s, {k: VarRef(v) for k, v in rename.items()}, rename)
                if isinstance(new, Let) and isinstance(new.expr, VarRef) and new.expr.var.id == new.var.id:
                    continue  # x = x
                origin[id(new)] = origin.get(id(s), s)
                out.append(new)
            blocks[i] = (a, out)
    return True


def _liveness(blocks, succ):
    use, defs = {}, {}
    for a, ss in blocks:
        u, d = set(), set()
        for s in ss:
            u |= var_refs(s) - d
            d |= {v.id for v in _defs(s)}
        use[a], defs[a] = u, d
    live_in = {a: set() for a, _ in blocks}
    live_out = {a: set() for a, _ in blocks}
    changed = True
    while changed:
        changed = False
        for a, _ in reversed(blocks):
            out = set().union(*(live_in.get(s, set()) for s in succ[a]))
            new = use[a] | (out - defs[a])
            if new != live_in[a] or out != live_out[a]:
                live_in[a], live_out[a], changed = new, out, True
    return live_in, live_out


def _interference(blocks, succ) -> set[tuple[str, str]]:
    _, live_out = _liveness(blocks, succ)
    out = set()
    for a, ss in blocks:
        live = set(live_out[a])
        for s in reversed(ss):
            ds = {v.id for v in _defs(s)}
            copy_src = s.expr.var.id if isinstance(s, Let) and isinstance(s.expr, VarRef) else None
            for d in ds:
                for v in live:
                    if v != d and v != copy_src:
                        out |= {(d, v), (v, d)}
            live = (live - ds) | var_refs(s)
    return out


def _succs(blocks) -> dict[int, list[int]]:
    out = {}
    for i, (a, ss) in enumerate(blocks):
        t = ss[-1] if ss else None
        if isinstance(t, Branch):
            out[a] = [t.then, t.els]
        elif isinstance(t, Jump):
            out[a] = [t.target]
        elif isinstance(t, Return):
            out[a] = []
        else:
            out[a] = [blocks[i + 1][0]] if i + 1 < len(blocks) else []
    known = {a for a, _ in blocks}
    for a, ss in out.items():
        for s in ss:
            if s not in known:
                raise Unstructured(f"jump to {s:x} outside the function's blocks")
    return out


# ---- structuring ---------------------------------------------------------------------------

@dataclass
class _Loop:
    header: int
    exit: int | None
    latch: int | None = None


class _Structurer:
    def __init__(self, blocks, succ):
        self.B = dict(blocks)
        self.order = [a for a, _ in blocks]
        self.succ = succ
        self.entry = self.order[0]
        self.preds = {a: [] for a in self.order}
        for a in self.order:
            for s in succ[a]:
                self.preds[s].append(a)
        self.dom = _dominators(self.order, self.entry, self.preds)
        self.loops = self._loops()
        self.ipdom = self._ipdom()
        self.active: set[int] = set()  # blocks on the current emission path (a revisit is a goto)
        self.budget = 4 * len(self.order)  # emitted blocks; more means tails are being duplicated
        self.open_loops: set[int] = set()

    def _loops(self) -> dict[int, set[int]]:
        loops: dict[int, set[int]] = {}
        reach = _reachable(self.entry, self.succ)
        for u in reach:
            for h in self.succ[u]:
                if h in self.dom[u]:
                    body = {h, u}
                    todo = [u]
                    while todo:
                        x = todo.pop()
                        if x == h:
                            continue
                        for p in self.preds[x]:
                            if p not in body:
                                body.add(p)
                                todo.append(p)
                    loops.setdefault(h, set()).update(body)
        # reducible: every edge into a loop body from outside enters at the header
        for h, body in loops.items():
            for x in body - {h}:
                if any(p not in body for p in self.preds[x]):
                    raise Unstructured(f"irreducible loop at {h:x}")
        return loops

    def _ipdom(self) -> dict[int, int | None]:
        X = -1
        nodes = self.order + [X]
        succ = {a: (self.succ[a] or [X]) for a in self.order}
        succ[X] = []
        pdom = {a: set(nodes) for a in nodes}
        pdom[X] = {X}
        changed = True
        while changed:
            changed = False
            for a in reversed(self.order):
                new = {a} | set.intersection(*(pdom[s] for s in succ[a]))
                if new != pdom[a]:
                    pdom[a], changed = new, True
        out = {}
        for a in self.order:
            strict = pdom[a] - {a}
            ip = next((c for c in strict if all(c == d or c not in pdom[d] for d in strict)), None)
            out[a] = None if ip in (X, None) else ip
        return out

    def run(self) -> list:
        return self.emit(self.entry, None, None)

    def term(self, a):
        ss = self.B[a]
        return ss[-1] if ss else None

    def emit(self, n, stop, loop: _Loop | None, first: bool = False) -> list:
        items: list = []
        entered: list[int] = []
        try:
            while n is not None and n != stop:
                if n in self.loops and not (first and loop is not None and n == loop.header):
                    ctx, n = self.emit_loop(n)
                    items.append(ctx)
                    continue
                if n in self.active:
                    raise Unstructured(f"goto {n:x} (a cycle that is not the loop's back edge)")
                self.budget -= 1
                if self.budget < 0:
                    raise Unstructured("structuring would duplicate code")
                self.active.add(n)
                entered.append(n)
                more, n = self._step(n, stop, loop)
                items += more
                first = False
            return items
        finally:
            self.active.difference_update(entered)

    def _step(self, n, stop, loop: _Loop | None) -> tuple[list, int | None]:
        """The items of block n and the block that follows (None: the path ends here)."""
        ss = self.B[n]
        t = ss[-1] if ss else None
        items = list(ss[:-1] if isinstance(t, (Branch, Jump)) else ss)
        if isinstance(t, Return):
            return items, None
        if loop is not None and loop.latch == n and isinstance(t, Branch):
            return items, None  # the do-while condition
        if isinstance(t, Branch):
            a, c = t.then, t.els
            if loop is not None and ({loop.header, loop.exit} & {a, c}):
                raise Unstructured(f"break or continue at {t.at:x}")
            m = self.ipdom[n]
            then_items = self.emit(a, m, loop)
            else_items = self.emit(c, m, loop)
            if a == m:
                items.append(Ctx("if", CondRef(t, True), else_items, [], t.at))
            elif c == m:
                items.append(Ctx("if", CondRef(t, False), then_items, [], t.at))
            else:
                items.append(Ctx("if", CondRef(t, False), then_items, else_items, t.at))
            nxt = m
        elif isinstance(t, Jump):
            nxt = t.target
        else:
            nxt = self.succ[n][0] if self.succ[n] else None
        if loop is not None and nxt == loop.header:
            return items, None  # the back edge: end of the loop body
        if loop is not None and nxt == loop.exit and stop != loop.exit:
            raise Unstructured(f"break from {n:x}")
        return items, nxt

    def emit_loop(self, h) -> tuple[Ctx, int | None]:
        if h in self.open_loops:
            raise Unstructured(f"goto {h:x} (re-enters an enclosing loop)")
        self.open_loops.add(h)
        try:
            return self._emit_loop(h)
        finally:
            self.open_loops.discard(h)

    def _emit_loop(self, h) -> tuple[Ctx, int | None]:
        body = self.loops[h]
        exits = {s for x in body for s in self.succ[x] if s not in body}
        if len(exits) > 1:
            raise Unstructured(f"loop at {h:x} has {len(exits)} exits")
        ex = next(iter(exits), None)
        latches = [u for u in body if h in self.succ[u]]
        if len(latches) != 1:
            raise Unstructured(f"loop at {h:x} has {len(latches)} back edges")
        u = latches[0]
        ht, ut = self.term(h), self.term(u)
        if (isinstance(ht, Branch) and len(self.B[h]) == 1 and ex in (ht.then, ht.els) and u != h):
            inside = ht.els if ht.then == ex else ht.then
            cond = CondRef(ht, ht.then == ex)
            return Ctx("while", cond, self.emit(inside, h, _Loop(h, ex)), [], ht.at), ex
        if isinstance(ut, Branch) and set(self.succ[u]) == {h, ex}:
            cond = CondRef(ut, ut.then == ex)
            return Ctx("do", cond, self.emit(h, None, _Loop(h, ex, u), first=True), [], ut.at), ex
        raise Unstructured(f"loop at {h:x} is neither a while nor a do-while")


def _dominators(order, entry, preds) -> dict[int, set[int]]:
    dom = {a: set(order) for a in order}
    dom[entry] = {entry}
    changed = True
    while changed:
        changed = False
        for a in order:
            if a == entry:
                continue
            ps = [dom[p] for p in preds[a]]
            new = {a} | (set.intersection(*ps) if ps else set())
            if new != dom[a]:
                dom[a], changed = new, True
    return dom


def _reachable(entry, succ) -> set[int]:
    seen, todo = set(), [entry]
    while todo:
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        todo += succ[a]
    return seen


def _else_after_return(items: list) -> tuple[list, bool]:
    out, elided = [], False
    for it in items:
        if isinstance(it, Ctx):
            body, e1 = _else_after_return(it.body)
            orelse, e2 = _else_after_return(it.orelse)
            elided |= e1 or e2
            if it.kind == "if" and orelse and body and isinstance(body[-1], Return):
                out.append(Ctx("if", it.cond, body, [], it.at))
                out += orelse
                elided = True
                continue
            out.append(Ctx(it.kind, it.cond, body, orelse, it.at))
        else:
            out.append(it)
    return out, elided


def _walk(items):
    for it in items:
        if isinstance(it, Ctx):
            yield from _walk(it.body)
            yield from _walk(it.orelse)
        else:
            yield it


# ---- substitution --------------------------------------------------------------------------

def _subst(node, uses: dict, defs: dict | None = None):
    """node with every read of a variable in `uses` replaced (and definitions renamed by `defs`)."""
    defs = defs or {}

    def e(x):
        if isinstance(x, VarRef):
            return uses.get(x.var.id, x)
        if isinstance(x, BinOp):
            return replace(x, a=e(x.a), b=e(x.b))
        if isinstance(x, (UnOp, Conv)):
            return replace(x, a=e(x.a))
        if isinstance(x, Load):
            return replace(x, addr=e(x.addr))
        if isinstance(x, Call):
            return replace(x, args=tuple(e(a) for a in x.args), target=x.target if isinstance(x.target, str) else e(x.target))
        if isinstance(x, Phi):
            return replace(x, srcs=tuple((b, e(v)) for b, v in x.srcs))
        return x

    if isinstance(node, Let):
        return replace(node, var=defs.get(node.var.id, node.var), expr=e(node.expr))
    if isinstance(node, Store):
        return replace(node, addr=e(node.addr), data=e(node.data))
    if isinstance(node, CallStmt):
        return replace(node, call=e(node.call), ret=defs.get(node.ret.id, node.ret) if node.ret else None)
    if isinstance(node, Branch):
        return replace(node, cond=e(node.cond))
    if isinstance(node, Return):
        return replace(node, value=e(node.value)) if node.value is not None else node
    return node


def _subst_loads(node, avail: dict):
    def e(x):
        if isinstance(x, Load):
            hit = avail.get((x.addr, x.size))
            return hit if hit is not None else replace(x, addr=e(x.addr))
        if isinstance(x, BinOp):
            return replace(x, a=e(x.a), b=e(x.b))
        if isinstance(x, (UnOp, Conv)):
            return replace(x, a=e(x.a))
        if isinstance(x, Call):
            return replace(x, args=tuple(e(a) for a in x.args))
        return x

    if isinstance(node, Let):
        new = replace(node, expr=e(node.expr)) if not isinstance(node.expr, Load) else node
    elif isinstance(node, Store):
        new = replace(node, addr=e(node.addr), data=e(node.data))
    elif isinstance(node, Branch):
        new = replace(node, cond=e(node.cond))
    elif isinstance(node, Return) and node.value is not None:
        new = replace(node, value=e(node.value))
    elif isinstance(node, CallStmt):
        new = replace(node, call=e(node.call))
    else:
        return node
    return node if new == node else new


def _has_call(s) -> bool:
    todo = [s]
    while todo:
        n = todo.pop()
        if isinstance(n, Call):
            return True
        if isinstance(n, Let):
            todo.append(n.expr)
        elif isinstance(n, Store):
            todo += [n.addr, n.data]
        elif isinstance(n, Branch):
            todo.append(n.cond)
        elif isinstance(n, Return) and n.value is not None:
            todo.append(n.value)
        elif isinstance(n, BinOp):
            todo += [n.a, n.b]
        elif isinstance(n, (UnOp, Conv)):
            todo.append(n.a)
        elif isinstance(n, Load):
            todo.append(n.addr)
    return False
