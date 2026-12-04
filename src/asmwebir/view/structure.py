"""Structured contexts in views and drafts: `if`, `while`, `do … while` (§24, §25.4).

A `Ctx` is one context of a structured body. In a rendered view its condition
is a `VNode` and its items are view items; in a draft the condition is a
`CondRef` (the branch whose condition it tests) and its items are IR statements,
rendered on demand. Both render with the same layout: the line that opens
(or, for `do`, closes) a context carries the branch's provenance.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..ir.syntax import Branch
from .tree import VNode, item_lines, stmt_line

_FLIP = {" == ": " != ", " != ": " == ", " < ": " >= ", " >= ": " < ", " > ": " <= ", " <= ": " > "}


@dataclass(frozen=True)
class CondRef:
    """The condition of a context: the condition of `branch`, negated if `neg`."""
    branch: Branch
    neg: bool = False

    def flipped(self) -> "CondRef":
        return CondRef(self.branch, not self.neg)


@dataclass(eq=False)
class Ctx:
    kind: str  # "if" | "while" | "do"
    cond: object  # VNode (view) | CondRef (draft)
    body: list = field(default_factory=list)
    orelse: list = field(default_factory=list)  # "if" only
    at: int = 0  # provenance of the branch that tests the condition

    def lines(self, depth: int) -> list[str]:
        c = self.cond.text() if isinstance(self.cond, VNode) else str(self.cond)
        pad = "  " * depth
        inner = [ln for it in self.body for ln in item_lines(it, depth + 1)]
        if self.kind == "do":
            return [f"{pad}do {{", *inner, stmt_line(VNode("ctx", [f"}} while ({c});"], at=self.at), depth)]
        head = stmt_line(VNode("ctx", [f"{self.kind} ({c}) {{"], at=self.at), depth)
        out = [head, *inner]
        if self.kind == "if" and self.orelse:
            out += [f"{pad}}} else {{", *(ln for it in self.orelse for ln in item_lines(it, depth + 1))]
        return out + [f"{pad}}}"]

    def statements(self):
        from .tree import _stmts

        for it in [*self.body, *self.orelse]:
            yield from _stmts(it)


def negate(node: VNode) -> VNode:
    """The negation of a rendered condition, flipping a comparison when there is one."""
    parts = list(node.parts)
    for i, p in enumerate(parts):
        if isinstance(p, str):
            for a, b in _FLIP.items():
                if p == a or (p.startswith(a) and p[len(a):] == "null"):
                    parts[i] = b + p[len(a):]
                    return VNode(node.kind, parts, node.term, node.ty, node.at)
    text = node.text()
    return VNode("not", ["!", node] if text.startswith("(") else ["!(", node, ")"], node.term)



def flat_body(fn) -> list:
    """A function's body as the flat view shows it: block labels and statements."""
    from ..ir.syntax import Branch, Jump
    from .tree import Label

    out: list = []
    labelled = any(isinstance(s, Jump | Branch) for s in fn.stmts)
    for i, b in enumerate(fn.blocks):
        if i > 0 or labelled:
            out.append(Label(b.addr))
        out += b.stmts
    return out


def render_items(pr, items: list, defined: set[str], hidden=None, replaced: dict | None = None) -> list:
    """A body of IR items (labels, statements, contexts with CondRef) as view items.

    `hidden(stmt)` drops a statement (believed dead, E-Dead); `replaced` maps id(stmt) to a
    C expression shown in place of the statement's value (a draft's raise)."""
    from .tree import Label

    out = []
    for it in items:
        if isinstance(it, Label):
            out.append(it)
        elif isinstance(it, Ctx):
            cond = pr.expr(it.cond.branch.cond)
            cond = negate(cond) if it.cond.neg else cond
            out.append(Ctx(it.kind, cond, render_items(pr, it.body, defined, hidden, replaced),
                           render_items(pr, it.orelse, defined, hidden, replaced), it.at))
        elif hidden is None or not hidden(it):
            node = pr.stmt(it, defined)
            if replaced and id(it) in replaced:
                kids = [i for i, p in enumerate(node.parts) if isinstance(p, VNode) and p.kind not in ("binder", "type")]
                if kids:
                    node.parts[kids[-1]] = VNode("raised", [f"«{replaced[id(it)]}»"])
            out.append(node)
    return out