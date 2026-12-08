"""A function's view as a tree (§24): the structure drafts edit (§25).

`ViewPrinter.tree(fn)` builds a `FnView`; `FnView.text()` is the view text
agents read. Every node keeps the IR term it renders (`term`), the store term
of its type (`ty`, e.g. ``("tv", "sub_401136.v6")``) and, for statements, its
provenance (`at`). A node's text is the concatenation of its parts, which are
literal strings and child nodes, so a draft can decorate or replace any node
and re-render the rest unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(eq=False)
class VNode:
    kind: str  # var const load access addr bin un cast call phi stack opaque type binder | let store callstmt branch jump return resid
    parts: list = field(default_factory=list)  # str | VNode
    term: object = None  # the IR expression or statement rendered
    ty: tuple | None = None  # store term of this node's type (a type class)
    at: int = 0  # provenance of a statement (instruction address)

    def text(self) -> str:
        return "".join(p if isinstance(p, str) else p.text() for p in self.parts)

    def children(self) -> list["VNode"]:
        return [p for p in self.parts if isinstance(p, VNode)]

    def walk(self):
        """This node and every node below it, pre-order."""
        yield self
        for c in self.children():
            yield from c.walk()


@dataclass(eq=False)
class Label:
    addr: int

    def text(self) -> str:
        return f" L_{self.addr:x}:"


@dataclass(eq=False)
class Param:
    index: int
    name: str
    value: str  # value-web id shown after the name (#w3), "" for a parameter the code web adds (A-AddParam)
    type: VNode  # kind "type"
    var_id: str | None  # IR variable id; None for an added parameter

    def text(self) -> str:
        return f"{self.name}{self.value}: {self.type.text()}"


@dataclass(eq=False)
class FnView:
    fn: object  # ir.syntax.Function
    code: str  # #c1
    name: str
    params: list[Param]
    ret: VNode | None  # kind "type"; None for void
    locals: list[tuple[int, str, str]]  # (frame offset, name, shown type)
    items: list  # Label | VNode (statements, kind let/store/...) | structured blocks (view.structure)
    holes: list[str]
    types: list[str] = field(default_factory=list)

    def header(self) -> str:
        rt = self.ret.text() if self.ret is not None else "void"
        return f"fn{self.code} {self.name}({', '.join(p.text() for p in self.params)}) -> {rt}"

    def body_lines(self) -> list[str]:
        out = [f"  {f'local {name}: {shown};':<58} @stack[{start}]" for start, name, shown in self.locals]
        for it in self.items:
            out += item_lines(it, 1)
        return out

    def text(self) -> str:
        lines = [self.header(), "{", *self.body_lines(), "}"]
        if self.holes:
            lines.append("holes: " + "\n       ".join(self.holes))
        if self.types:
            lines.append("types: " + "\n       ".join(self.types))
        return "\n".join(lines)

    def statements(self):
        """Every statement node, in order, including those inside structured blocks."""
        for it in self.items:
            yield from _stmts(it)


def stmt_line(node: VNode, depth: int) -> str:
    pad = "  " * depth
    text = node.text()
    return f"{pad}{text:<{60 - 2 * depth}} @{node.at:x}" if node.at else f"{pad}{text}"


def item_lines(it, depth: int) -> list[str]:
    if isinstance(it, Label):
        return [it.text()]
    if isinstance(it, VNode):
        return [stmt_line(it, depth)]
    return it.lines(depth)  # a structured block (view.structure)


def _stmts(it):
    if isinstance(it, VNode):
        yield it
    elif not isinstance(it, Label):
        yield from it.statements()
