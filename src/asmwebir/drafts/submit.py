"""Submitting a draft (E-Submit, §26): its diff becomes claims and proposals.

| change in the draft                  | what is recorded                                        |
|--------------------------------------|---------------------------------------------------------|
| declare struct (used by an edit)     | claim `declare struct …`                                |
| type diff on a class                 | claim `τ_u = δ.2`                                       |
| rename                               | claim `name(u, s)`                                      |
| parameter inserted / dropped         | claim `arity(c) = n` (+ its type / `dead param i`)      |
| restructuring (cut, paste, wrap, …)  | E-Derived if the rewrite library derives it, else a     |
|                                      | body raise `raise body of f = draft [ops]` (E-Raise)    |
| code deleted, nothing in its place   | claim `dead @addr of f` (E-Dead), unless derived        |
| value replaced by a C expression     | raise `raise @addr of f = expr` (E-Raise)               |

The draft itself never enters the store. Every claim goes through the store's
normal path, so contradictions come back as nogoods with witnesses.
"""
from __future__ import annotations

from ..claims.dsl import _rt, render_fact
from ..trace import rule
from ..view.structure import Ctx
from ..view.tree import Label
from .draft import Draft, _at


@rule("E-Submit")
def submit(d: Draft, rationale: str = "") -> str:
    s = d.session
    pr = d.printer()
    believed = {render_fact(s.ks.claims[a].fact) for a in s.ks.beliefs()}
    changes: list[tuple[str, str]] = []  # (what changed, claim text)
    notes: list[str] = []

    for name, decl in d.structs.items():
        text = render_fact(decl)
        if text not in believed:
            changes.append((f"declare {name}", text))
    for e in d.types.values():
        changes.append((f"type {e.shown}", f"{e.target} = {_rt(e.new)}"))
    for name, text in d.names.values():
        changes.append((f"rename → {name}", text))
    base_arity = s.printer().arity
    for c, n in d.arity.items():
        disp = pr.n.code(c).lstrip("#")
        before = base_arity.get(c, len(s.ks.prog.functions[c].params) if c in s.ks.prog.functions else 0)
        changes.append((f"arity of {disp}", f"arity {disp} = {n}"))
        for (c2, i), t in sorted(d.param_types.items()):
            if c2 == c and i < n:
                changes.append((f"parameter {i + 1} of {disp}", f"type(param {i + 1} of {disp}) = {_rt(t)}"))
        for j in range(n, before):
            changes.append((f"dropped parameter {j + 1} of {disp}", f"dead param {j + 1} of {disp}"))

    if _shape(d.body) != _shape(d.base):
        from .rewrite import derived

        how = derived(d)
        if how is not None:
            notes.append(f"restructuring: derived, certain (E-Derived) — {how}; the view now shows this form")
            s.presented[d.fn.name] = d.body
        elif _shape(d.body) == _shape(_without(d.base, {id(x) for x in d.deleted})):
            for st in d.deleted:
                at, nth = _at(st), _nth(d.fn, st)
                changes.append((f"delete @{at:x}", f"dead @{at:x}#{nth} of {d.fn.name}"))
        else:
            ops = "; ".join(op for op in d.ops if not op.startswith(("type ", "declare ", "rename ", "add param",
                                                                      "drop param", "accept")))
            changes.append(("restructured body", f"raise body of {d.fn.name} = draft [{ops}]"))
    for st in _all_stmts(d.body):
        if id(st) in d.replaced:
            at, nth = _at(st), _nth(d.fn, st)
            changes.append((f"replace @{at:x}", f"raise @{at:x}#{nth} of {d.fn.name} = {d.replaced[id(st)]}"))

    lines = [f"submitted {d.id} of {pr.fn_name(d.fn.name)}:"]
    lines += [f"  {n}" for n in notes]
    if not changes and not notes:
        lines.append("  no changes")
    for what, text in changes:
        out = s.claim(text, rationale or f"submitted with draft {d.id}").splitlines()
        cid = out[0].split(" ", 1)[0] if out and out[0].startswith("a") else None
        head = f"  {what}: {out[0]}" if out else f"  {what}: (no reply)"
        ob = s.ks.obligations.get(cid) if cid else None
        if ob is not None:
            head += f"  [{ob.status}{': ' + ob.detail if ob.detail else ''}]"
        lines.append(head)
        lines += [f"    {ln}" for ln in out[1:] if ln.startswith(("NOGOOD", "known nogood", "name conflict", "  retract"))]
    lines.append("  staged: none (one agent; overlays are M5)")
    s.drafts.pop(d.id, None)
    lines.append("")
    lines.append(s.view(d.fn.name))
    return "\n".join(lines)


def _shape(items: list) -> tuple:
    """A body's structure up to statement identity."""
    out = []
    for it in items:
        if isinstance(it, Label):
            out.append(("L", it.addr))
        elif isinstance(it, Ctx):
            out.append(("C", it.kind, id(it.cond.branch), it.cond.neg, _shape(it.body), _shape(it.orelse)))
        else:
            out.append(("S", id(it)))
    return tuple(out)


def _without(items: list, drop: set[int]) -> list:
    out = []
    for it in items:
        if isinstance(it, Ctx):
            out.append(Ctx(it.kind, it.cond, _without(it.body, drop), _without(it.orelse, drop), it.at))
        elif isinstance(it, Label) or id(it) not in drop:
            out.append(it)
    return out


def _all_stmts(items: list):
    for it in items:
        if isinstance(it, Ctx):
            yield from _all_stmts(it.body)
            yield from _all_stmts(it.orelse)
        elif not isinstance(it, Label):
            yield it


def _nth(fn, st) -> int:
    from ..ir.syntax import stmt_nth

    return stmt_nth(fn, st)
