"""A draft (§7, §25): a private, editable copy of one function's view.

The agent edits a draft with Pantograph operations (`edit`), reads it back with
its boundaries (`render`) and submits it (`drafts.submit`, §26). A draft is not
knowledge: it may be ill-typed and unfaithful to the binary while it is being
edited, and nothing in it reaches the store until it is submitted.

Types in a view are the store's type classes: every node shows the type of its
class. An annotation edit therefore changes a class, and every node of that
class shows the new type at once: P-Var and P-Call-* propagation through the
classes the store has already unified. What remains are the places where an
edit cannot be absorbed; the draft shows them as boundaries (§21, §25):

  {e}![τ/κ]   error boundary (T-Err, A-Error): the draft type contradicts what the
              binary reads (a kind, or a struct without a field where the binary
              accesses one)
  {e}↓[τ→σ]   down boundary (T-Down, P-Call-Fn): the callee's parameter type
              changed and this argument (another class) still has the old type
  {e}↑[τ→σ]   up boundary (T-Up, P-Call-Arg, V-Update): this argument's type
              changed under an unchanged parameter, or the store changed a type
              since the draft was opened
  ⫽x          free-variable mark (Seg-Cut): the binder of x was cut
  /* ⫽ e */   an argument dropped with a parameter (A-DropArg)
  +ℋ(…)       an argument added with a parameter (A-AddArg): the value the binary
              passes in that register at this call (S-Arg), or □ if unknown

Healing (H-Err, H-Var, H-Arg) is re-rendering: a boundary disappears as soon as
its cause does.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..claims.dsl import ClaimSyntaxError, StructDecl, parse_claim, parse_type
from ..ir.syntax import Branch, Call, CallStmt, Let, Load, Phi, Return, Store, VarRef, split_addr, var_refs
from ..lift.premises import SYSV_ARG_REGS
from ..store.checks import check_struct_decl, field_kind, struct_size
from ..trace import rule
from ..view.structure import CondRef, Ctx, render_items
from ..view.tree import FnView, Label, VNode

HELP = """draft operations (one per draft_edit call; @addr selects a statement, @addr#2 the second one there):
  type <target> = <type>              annotation edit. target: ?T6 | a0 | v15 | w10 | param 2 [of c4] | ret [of c2]
  declare struct S { 0: f: T; ... } size N
  rename <target> <name>              target: c1 | a0 | v15 | w10 | param 2 [of c4] | ?T6
  add param [of cN] [: <type>]        the code web gains a parameter (A-AddParam, A-AddArg)
  drop param <i> [of cN]              the code web loses parameter i (A-DropArg)
  delete @addr                        delete a statement
  cut @a [.. @b]                      move statements to the clipboard (Seg-Cut)
  paste before @addr | paste after @addr | paste at end      (Seg-Paste)
  wrap @a .. @b while|if|do [!]@br    put statements in a context testing the condition shown at @br in the
                                      view the draft started from (`!` negates it)
  unwrap @addr                        remove the context whose condition is tested at @addr
  replace @addr <C expression>        replace a statement's value (a raise, checked on submit)
  accept                              take in store changes shown as ↑ boundaries (V-Update)"""


@dataclass
class TypeEdit:
    key: str  # snapshot key of the edited type class
    target: str  # claim target (claims DSL)
    shown: str  # target as the agent wrote it
    old: str  # type shown before the edit
    new: tuple  # draft type (claims DSL form)


@dataclass
class Draft:
    session: object
    fn: object  # ir.syntax.Function
    id: str
    body: list = field(default_factory=list)  # Label | statement | Ctx
    base: list = field(default_factory=list)  # the view's body when opened
    types: dict = field(default_factory=dict)  # class key -> TypeEdit
    structs: dict = field(default_factory=dict)  # name -> StructDecl declared in the draft
    names: dict = field(default_factory=dict)  # printer name key -> (name, claim text)
    arity: dict = field(default_factory=dict)  # code web -> parameter count
    param_types: dict = field(default_factory=dict)  # (code, i) -> draft type of an added parameter
    deleted: list = field(default_factory=list)  # statements deleted
    clipboard: list = field(default_factory=list)
    replaced: dict = field(default_factory=dict)  # id(statement) -> C expression replacing its value
    pending: dict = field(default_factory=dict)  # class key -> (old, new): store changes not yet accepted
    epoch: frozenset = frozenset()  # beliefs when opened / last rebased
    log: list = field(default_factory=list)  # operations applied, abbreviated for display
    ops: list = field(default_factory=list)  # operations applied, verbatim (a body raise replays them)
    errors: list = field(default_factory=list)  # boundary explanations of the last render
    stmts: list = field(default_factory=list)  # every statement of the view's body (structured: display statements)
    origin: dict = field(default_factory=dict)  # id(display statement) -> lifted statement (None: out-of-SSA copy)
    branches: dict = field(default_factory=dict)  # address -> the branch a context may test

    # -- the printer of this draft: the store's view under the draft's edits
    def printer(self):
        pr = self.session.printer()
        pr.structs = {**pr.structs, **self.structs}
        # an edit is keyed by its class (S.key); the printer meets the class as its resolved node,
        # whose key differs when the class is a hole resolved to a pointer: register both, for
        # the class and the component classes the type sets (P-Field: accesses re-point)
        pr.overrides = {}
        for e in self.types.values():
            for k, t in _implied(pr.S, e.key, e.new):
                pr.overrides[k] = t
                pr.overrides[_node_key(pr.S, k)] = t
        pr.names = {**pr.names, **{k: v[0] for k, v in self.names.items()}}
        if self.arity:
            pr.arity = {**pr.arity, **self.arity}
        return pr

    @property
    def code(self) -> str:
        return self.session.ks.snapshot().code(self.fn.name)

    # -- rendering
    @rule("T-Err", "T-Up", "T-Down")
    def tree(self) -> FnView:
        pr = self.printer()
        view = pr.tree(self.fn)
        defined = {p.id for p in self.fn.params}
        view.items = render_items(pr, self.body, defined, None, self.replaced)
        hidden = {pr.n.holes.get(k) for k in self.types}
        view.holes = [h for h in view.holes if h.split(" ::")[0] not in hidden]
        for (code, i), t in self.param_types.items():
            if code == self.code and i < len(view.params):
                view.params[i].type.parts = [pr.decl_text(t)]
        self.errors = []
        self._boundaries(pr, view)
        return view

    def render(self) -> str:
        view = self.tree()
        lines = [f"draft {self.id} of {view.name} (not knowledge: submit to record it)", view.text()]
        if self.errors:
            lines.append("boundaries: " + "\n            ".join(self.errors))
        if self.clipboard:
            lines.append(f"clipboard: {len(self.clipboard)} item(s): " + "; ".join(_brief(i) for i in self.clipboard))
        if self.log:
            lines.append("edits: " + "; ".join(self.log))
        return "\n".join(lines)


    def _boundaries(self, pr, view: FnView) -> None:
        S = pr.S
        stmts = list(view.statements())
        ctxs = list(_ctxs(view.items))

        def key(t):
            try:
                return S.key(t)
            except KeyError:
                return None

        def wrap_all(pred, make, header: bool = True) -> None:
            """Apply a boundary everywhere in the view, header roots included."""
            if header:
                for p in view.params:
                    p.type = make(p.type) if pred(p.type) else (_wrap(p.type, pred, make) or p.type)
                if view.ret is not None:
                    view.ret = make(view.ret) if pred(view.ret) else (_wrap(view.ret, pred, make) or view.ret)
            for st in stmts:
                _wrap(st, pred, make)
            for c in ctxs:
                c.cond = make(c.cond) if pred(c.cond) else (_wrap(c.cond, pred, make) or c.cond)

        def of_class(k):
            keys = {k, _node_key(S, k)}

            def mentions(n):
                if n.kind != "type" or n.ty is None:
                    return False
                try:
                    node = S.node(n.ty)
                except KeyError:
                    return False
                return node.key() in keys or (node.tag == "ptr" and node.to is not None and node.to.key() in keys)
            return mentions

        # T-Err / A-Error: a draft type the binary contradicts (on its class or a component class)
        implied = [(k, t, e) for e in self.types.values() for k, t in _implied(S, e.key, e.new)]
        for k, t, e in implied:
            msgs = kind_conflicts(S, k, t, pr.structs)
            if not msgs:
                continue
            kind = pr.kind(k) if k in S.kinds else "?"
            new = pr.decl_text(t)
            wrap_all(of_class(k), lambda n, new=new, kind=kind: VNode("err", ["{", n, f"}}![{new}/{kind}]"], n.term, n.ty))
            for m, wit in msgs:
                self.errors.append(f"![T-Err] {e.shown} = {pr.decl_text(e.new)}: {m}" + self._witness(wit))
        # A-Error (P-Field could not re-point): an access through a draft struct with no field there
        drafted = {k: t for k, t, _ in implied if t[0] == "named"}
        if drafted:
            for st in stmts:
                self._raw_accesses(pr, st, drafted)
        # P-Call-Fn / P-Call-Arg, A-AddArg, A-DropArg at calls in this function
        for st in stmts:
            for n in list(st.walk()):
                if n.kind == "call" and isinstance(n.term, Call):
                    self._call(pr, n, key)
        # Seg-Cut: uses not bound on every path to them (their binder is cut, deleted or moved
        # below them); H-Var heals them when a paste puts a binder back in front
        free: dict = {}
        binders = {v for s in self.stmts for v in _defs(s)}
        _free_uses(self.body, {p.id for p in self.fn.params}, binders, free)
        if free:
            def mark(ids):
                return (lambda n: n.kind == "var" and isinstance(n.term, VarRef) and n.term.var.id in ids,
                        lambda n: VNode("free", ["⫽", n], n.term, n.ty))
            for st in stmts:
                if (ids := free.get(id(st.term))):
                    _wrap(st, *mark(ids))
            for c in ctxs:
                if (ids := free.get(("cond", c.at))):
                    pred, make = mark(ids)
                    c.cond = make(c.cond) if pred(c.cond) else (_wrap(c.cond, pred, make) or c.cond)
            ids = set().union(*free.values())
            names = sorted({pr.var(v) for s in self.stmts for v in _def_vars(s) if v.id in ids})
            self.errors.append("⫽[Seg-Cut] free variables (not bound on every path to their use): " + ", ".join(names))
        # V-Update: types the store changed since the draft was opened
        for k, (old, new) in self.pending.items():
            wrap_all(of_class(k), lambda n, old=old, new=new: VNode("up", ["{", n, f"}}↑[{old}→{new}]"], n.term, n.ty))
        if self.pending:
            self.errors.append("↑[V-Update] the store changed these types since the draft was opened: "
                               + "; ".join(f"{o} → {n}" for o, n in self.pending.values()) + " (`accept` to take them in)")

    @rule("A-Error", "P-Field")
    def _raw_accesses(self, pr, st: VNode, drafted: dict[str, tuple]) -> None:
        S, P = pr.S, pr.P

        def through_draft_struct(n: VNode) -> str | None:
            t = n.term
            addr = t.addr if isinstance(t, (Load, Store)) else None
            if addr is None:
                return None
            base, off = split_addr(addr)
            if not isinstance(base, VarRef):
                return None
            for t2 in (("tv", base.var.id),):
                try:
                    node = S.node(t2)
                except KeyError:
                    continue
                pk = node.to.key() if node.tag == "ptr" and node.to is not None else None
                if pk is None and base.var.id in P.pointers:
                    pk = S.key(("hole", P.pointers[base.var.id]))
                if pk in drafted:
                    return f"{pr.decl_text(drafted[pk])} has no field of this width at +{off}"
            return None

        def raw(n: VNode) -> bool:
            if n.kind == "load":
                return True
            return n.kind == "store" and isinstance(n.parts[0], str) and n.parts[0].startswith("store[")

        for n in list(st.walk()):
            if raw(n) and (why := through_draft_struct(n)):
                if n is st:  # the statement itself (a raw store): wrap its parts
                    st.parts = ["{", VNode("store", list(st.parts[:-1]), st.term), f"}}![A-Error: {why}];"]
                else:
                    _wrap(st, lambda m: m is n, lambda m: VNode("err", ["{", m, f"}}![{why}]"], m.term, m.ty))
                self.errors.append(f"![A-Error] @{st.at:x}: {why}")

    @rule("P-Call-Fn", "P-Call-Arg", "A-AddArg", "A-DropArg", "H-Arg")
    def _call(self, pr, n: VNode, key) -> None:
        call: Call = n.term
        callee = call.target if isinstance(call.target, str) and call.target in pr.prog.functions else (
            call.targets[0] if call.targets else None)
        if callee is None:
            return
        args = [p for p in n.parts if isinstance(p, VNode)]
        if not isinstance(call.target, str):
            args = args[1:]  # the call target expression
        for i, a in enumerate(args):
            kp = key(("param", callee, i))
            ka = key(a.ty) if a.ty is not None else None
            if kp is None or ka is None or kp == ka:
                continue
            tp, ta = pr.ty(("param", callee, i)), pr.ty(a.ty)
            if tp == ta:
                continue
            if kp in self.types:
                _wrap(n, lambda m: m is a, lambda m: VNode("down", ["{", m, f"}}↓[{ta}→{tp}]"], m.term, m.ty))
                self.errors.append(f"↓[P-Call-Fn] @{call.at:x} argument {i + 1}: parameter is now {tp}, argument is {ta}")
            elif ka in self.types:
                _wrap(n, lambda m: m is a, lambda m: VNode("up", ["{", m, f"}}↑[{self.types[ka].old}→{ta}]"], m.term, m.ty))
                self.errors.append(f"↑[P-Call-Arg] @{call.at:x} argument {i + 1} is now {ta}; parameter {i + 1} of "
                                   f"{pr.fn_name(callee)} is {tp}")
        code = pr.S.code(callee)
        if code not in self.arity:
            return
        want = self.arity[code]
        close = max(i for i, p in enumerate(n.parts) if p == ")")
        if want > len(args):  # A-AddArg: the argument the binary passes (S-Arg hint oracle)
            extra = []
            for j in range(len(args), want):
                extra += [", " if (args or extra) else "", VNode("addarg", [f"+{self.hint(call, j)}"])]
            n.parts[close:close] = extra
        elif want < len(args):  # A-DropArg: kept as a visible comment
            for a in args[want:]:
                _wrap(n, lambda m: m is a, lambda m: VNode("dropped", ["/* ⫽ ", m, " */"], m.term, m.ty))

    @rule("A-AddArg", "S-Arg")
    def hint(self, call: Call, i: int) -> str:
        """ℋ(ρ, i): what the binary puts in argument register i before this call: a constant,
        this function's own parameter (the register is untouched since entry), the source
        operand of the instruction that set it, or □ when control flow intervenes."""
        if i < len(call.args):
            return self.printer().expr(call.args[i]).text()
        if i >= len(SYSV_ARG_REGS):
            return "□"
        reg = SYSV_ARG_REGS[i]
        sub = {"rdi": "edi", "rsi": "esi", "rdx": "edx", "rcx": "ecx", "r8": "r8d", "r9": "r9d"}[reg]
        asm = self.session.disassembly()
        before = sorted((a for a in asm if self.fn.addr <= a <= call.at), reverse=True)
        site = next((k for k, a in enumerate(before) if asm[a].startswith("call")), None)
        if site is None:
            return "□"
        for a in before[site + 1:]:
            text = asm[a]
            mnem = text.split(" ", 1)[0]
            if mnem in ("call", "jmp", "ret") or mnem.startswith("j"):
                return "□"
            m = re.fullmatch(r"(?:mov|lea|movsxd|movzx)\s+(\w+),\s*(.+)", text)
            if m and m.group(1) in (reg, sub):
                src = m.group(2).strip()
                if re.fullmatch(r"-?(0x[0-9a-f]+|\d+)", src):
                    return str(int(src, 0))
                return f"ℋ({reg}={src} @{a:x})"
            dst = text.split(" ", 1)[1].split(",")[0].strip() if " " in text else ""
            if dst in (reg, sub, sub[1:] if sub.startswith("e") else sub):
                return "□"  # written by computation: not a value the view can name
        if i < len(self.fn.params):  # untouched since entry: this function's own parameter
            return self.printer().var(self.fn.params[i])
        return "□"

    @staticmethod
    def _witness(wit) -> str:
        return (" — witness " + ", ".join(f"{w:x}" for w in sorted(set(wit))[:3])) if wit else ""

    # -- operations
    def edit(self, op: str) -> str:
        """Apply one Pantograph operation; returns the draft as it now renders."""
        op = op.strip()
        try:
            for pat, fn in self._ops():
                m = re.fullmatch(pat, op, re.S)
                if m:
                    msg = fn(*m.groups())
                    self.log.append(op if len(op) < 60 else op[:57] + "…")
                    self.ops.append(op)
                    return (msg + "\n" if msg else "") + self.render()
        except (DraftError, ClaimSyntaxError, KeyError) as exc:
            return f"error: {exc}"
        return f"error: unknown operation {op!r}\n{HELP}"

    def _ops(self):
        return [
            (r"type\s+(.+?)\s*=\s*(.+)", self.op_type),
            (r"(declare\s+struct\s+.+)", self.op_struct),
            (r"rename\s+(.+?)\s+\"?([A-Za-z_][A-Za-z0-9_]*)\"?", self.op_rename),
            (r"add\s+param(?:\s+of\s+(#?c\d+))?(?:\s*:\s*(.+))?", self.op_add_param),
            (r"drop\s+param\s+(\d+)(?:\s+of\s+(#?c\d+))?", self.op_drop_param),
            (r"delete\s+(@\S+)", self.op_delete),
            (r"cut\s+(@\S+)(?:\s*\.\.\s*(@\S+))?", self.op_cut),
            (r"paste\s+(before|after)\s+(@\S+)", self.op_paste),
            (r"paste\s+at\s+end()()", lambda *_: self.op_paste("end", None)),
            (r"wrap\s+(@\S+)\s*\.\.\s*(@\S+)\s+(while|if|do)\s+(!?)(@\S+)", self.op_wrap),
            (r"unwrap\s+(@\S+)", self.op_unwrap),
            (r"replace\s+(@\S+)\s+(.+)", self.op_replace),
            (r"accept()", lambda _: self.op_accept()),
        ]

    @rule("P-Var", "P-Field")
    def op_type(self, target: str, ty: str) -> str:
        pr = self.printer()
        claim_target, store_term, shown = self.resolve(target, pr)
        R = self.session.resolver()
        t = parse_type(ty, R, set(pr.structs))
        if t[0] in ("tv", "param", "ret"):
            raise DraftError("a draft edit names a type, not another value; claim the equality directly")
        k = pr.S.key(store_term)
        old = pr.ty(store_term)
        self.types[k] = TypeEdit(k, claim_target, shown, old, t)
        return None

    def op_struct(self, text: str) -> str:
        d = parse_claim(text, self.session.resolver(), set(self.printer().structs) | {re.search(r"struct\s+(\w+)", text).group(1)})
        if not isinstance(d, StructDecl):
            raise DraftError("not a struct declaration")
        self.structs[d.name] = d
        clashes = check_struct_decl(d, {**self.printer().structs, d.name: d})
        return "\n".join(f"![K-Struct] {c.message}" for c in clashes) or None

    def op_rename(self, target: str, name: str) -> str:
        pr = self.printer()
        t = target.strip()
        if re.fullmatch(r"#?c\d+", t):
            code = self.session.resolver().code(t)
            self.names[f"code:{pr.S.code(code)}"] = (name, f'name {t.lstrip("#")} "{name}"')
            return None
        m = re.fullmatch(r"param\s+(\d+)(?:\s+of\s+(#?c\d+))?", t)
        if m:
            code = self.session.resolver().code(m.group(2)) if m.group(2) else self.fn.name
            ref = m.group(2) or pr.n.code(self.fn.name)
            self.names[f"param:{pr.S.code(code)}:{int(m.group(1)) - 1}"] = (name, f'name(param {m.group(1)} of {ref.lstrip("#")}) = "{name}"')
            return None
        if t.startswith("?T"):
            k = pr.S.key(self.session.resolver().hole_rep[t])
            self.names[f"type:{k}"] = (name, f'name {t} "{name}"')
            return None
        claim_target, store_term, _ = self.resolve(t, pr)
        if store_term[0] != "tv":
            raise DraftError(f"cannot rename {t}")
        rep = pr.P.value_webs.get(store_term[1], store_term[1])
        v = store_term[1].split(".", 1)[1]
        self.names[f"value:{rep}"] = (name, f'name {v} of {self.fn.name} "{name}"')
        return None

    @rule("A-AddParam", "A-AddArg")
    def op_add_param(self, code_ref: str | None, ty: str | None) -> str:
        R = self.session.resolver()
        code = R.code(code_ref) if code_ref else self.fn.name
        c = self.session.ks.snapshot().code(code)
        n = self.arity.get(c, self.printer().arity.get(c, len(self.session.ks.prog.functions[code].params)))
        self.arity[c] = n + 1
        if ty:
            self.param_types[(c, n)] = parse_type(ty, R, set(self.printer().structs))
        return None

    @rule("A-DropArg", "H-Arg")
    def op_drop_param(self, i: str, code_ref: str | None) -> str:
        code = self.session.resolver().code(code_ref) if code_ref else self.fn.name
        c = self.session.ks.snapshot().code(code)
        n = self.arity.get(c, self.printer().arity.get(c, len(self.session.ks.prog.functions[code].params)))
        if int(i) != n:
            raise DraftError(f"only the last parameter ({n}) can be dropped: SysV parameters are positional")
        self.arity[c] = n - 1
        self.param_types.pop((c, n - 1), None)
        return None

    def op_delete(self, ref: str) -> str:
        lst, idx = self.locate(ref)
        self.deleted.append(lst.pop(idx))
        return None

    @rule("Seg-Cut")
    def op_cut(self, a: str, b: str | None) -> str:
        lst, i = self.locate(a)
        j = i if b is None else self.locate(b, within=lst)[1]
        if j < i:
            raise DraftError("the range ends before it starts")
        self.clipboard = lst[i:j + 1]
        del lst[i:j + 1]
        return None

    @rule("Seg-Paste", "H-Var")
    def op_paste(self, where: str, ref: str | None) -> str:
        if not self.clipboard:
            raise DraftError("the clipboard is empty")
        if where == "end":
            lst, at = self.body, len(self.body)
        else:
            lst, i = self.locate(ref)
            at = i if where == "before" else i + 1
        lst[at:at] = self.clipboard
        self.clipboard = []
        return None

    def op_wrap(self, a: str, b: str, kind: str, neg: str, br: str) -> str:
        lst, i = self.locate(a)
        j = self.locate(b, within=lst)[1]
        branch = self.find_branch(br)
        items = lst[i:j + 1]
        shown = _shown_neg(self.base, branch.at)
        lst[i:j + 1] = [Ctx(kind, CondRef(branch, bool(shown) ^ bool(neg)), items, [], branch.at)]
        return None

    def op_unwrap(self, ref: str) -> str:
        lst, idx = self.locate(ref, contexts=True)
        ctx = lst[idx]
        lst[idx:idx + 1] = ctx.body
        if ctx.orelse:
            self.clipboard = ctx.orelse
            return f"the else branch ({len(ctx.orelse)} item(s)) went to the clipboard"
        return None

    def op_replace(self, ref: str, expr: str) -> str:
        lst, idx = self.locate(ref)
        s = lst[idx]
        if not isinstance(s, (Let, Return, Store)) or (isinstance(s, Return) and s.value is None):
            raise DraftError("only the value of a let, a store or a return can be replaced")
        from ..checker.cexpr import CSyntaxError, parse_cexpr

        try:
            parse_cexpr(expr)  # syntax check now; meaning is checked on submit
        except CSyntaxError as exc:
            raise DraftError(f"not a C expression: {exc}") from None
        self.replaced[id(s)] = expr.strip()
        return None

    @rule("V-Update", "H-Err")
    def op_accept(self) -> str:
        n = len(self.pending)
        self.pending.clear()
        return f"accepted {n} store change(s)"

    # -- V-Update: the store changed under an open draft
    def rebase(self) -> None:
        """Mark (↑) every type the store changed since the draft was opened, unless the
        draft edits that class itself (the draft's own type wins until submit)."""
        ks = self.session.ks
        now = ks.beliefs()
        if now == self.epoch:
            return
        from ..view.printer import ViewPrinter
        from ..session import _AtBeliefs

        old_pr = ViewPrinter.for_store(_AtBeliefs(ks, self.epoch), self.session.base_namer)
        new_pr = self.session.printer()
        terms = [("tv", p.id) for p in self.fn.params] + [("tv", v.id) for s in self.stmts for v in _def_vars(s)]
        terms += [("ret", self.fn.name)] if self.fn.returns_value else []
        for t in terms:
            try:
                o, n_ = old_pr.ty(t), new_pr.ty(t)
                k = new_pr.S.key(t)
            except KeyError:
                continue
            if o != n_ and k not in self.types:
                self.pending[k] = (self.pending.get(k, (o, n_))[0], n_)
        self.epoch = now

    # -- selection
    def locate(self, ref: str, within: list | None = None, contexts: bool = False) -> tuple[list, int]:
        m = re.fullmatch(r"@([0-9a-fA-F]+)(?:#(\d+))?", ref.strip())
        if not m:
            raise DraftError(f"bad address {ref!r} (want @401140 or @401140#2)")
        addr, nth = int(m.group(1), 16), int(m.group(2) or 1)
        hits = []

        def visit(lst: list):
            for i, it in enumerate(lst):
                if isinstance(it, Ctx):
                    if contexts and it.at == addr:
                        hits.append((lst, i))
                    visit(it.body)
                    visit(it.orelse)
                elif not isinstance(it, Label) and not contexts and _at(it) == addr:
                    hits.append((lst, i))

        visit(within if within is not None else self.body)
        if within is not None:
            hits = [h for h in hits if h[0] is within]
        if not hits:
            raise DraftError(f"no {'context' if contexts else 'statement'} at {ref} in the draft")
        if nth > len(hits):
            raise DraftError(f"only {len(hits)} statement(s) at @{addr:x}")
        if len(hits) > 1 and m.group(2) is None:
            raise DraftError(f"{len(hits)} statements at @{addr:x}: say @{addr:x}#1 … #{len(hits)}")
        return hits[nth - 1]

    def find_branch(self, ref: str) -> Branch:
        addr = int(ref.lstrip("@").split("#")[0], 16)
        if addr in self.branches:
            return self.branches[addr]
        raise DraftError(f"no branch at {ref}")

    def resolve(self, target: str, pr) -> tuple[str, tuple, str]:
        """A type target -> (claim target text, store term, as written)."""
        t = target.strip()
        R = self.session.resolver()
        code_disp = pr.n.code(self.fn.name).lstrip("#")
        if t.startswith("?T"):
            if t not in R.hole_rep:
                raise DraftError(f"unknown hole {t}")
            return t, R.hole_rep[t], t
        m = re.fullmatch(r"param\s+(\d+)(?:\s+of\s+(#?c\d+))?", t)
        if m:
            code = R.code(m.group(2)) if m.group(2) else self.fn.name
            ref = (m.group(2) or code_disp).lstrip("#")
            return f"type(param {m.group(1)} of {ref})", ("param", code, int(m.group(1)) - 1), t
        m = re.fullmatch(r"ret(?:\s+of\s+(#?c\d+))?", t)
        if m:
            code = R.code(m.group(1)) if m.group(1) else self.fn.name
            ref = (m.group(1) or code_disp).lstrip("#")
            return f"type(ret of {ref})", ("ret", code), t
        m = re.fullmatch(r"#?w(\d+)", t)
        if m:
            rep = R.value_rep.get(f"#w{m.group(1)}")
            if rep is None:
                raise DraftError(f"unknown value web {t}")
            fn_, v = rep.split(".", 1)
            return f"type({v} of {fn_})", ("tv", rep), t
        var = self._var_named(t, pr)
        if var is not None:
            v = var.split(".", 1)[1]
            return f"type({v} of {self.fn.name})", ("tv", var), t
        raise DraftError(f"cannot resolve {t!r}: use ?Tn, a variable, wN, `param i [of cN]` or `ret [of cN]`")

    def _var_named(self, name: str, pr) -> str | None:
        ids = [p.id for p in self.fn.params] + [v.id for s in self.stmts for v in _def_vars(s)]
        for vid in ids:
            if vid.split(".", 1)[1] == name:
                return vid
        for i, p in enumerate(self.fn.params):
            if pr.names.get(f"param:{pr.S.code(self.fn.name)}:{i}") == name:
                return p.id
        for vid in ids:
            rep = pr.P.value_webs.get(vid, vid)
            if pr.names.get(f"value:{rep}") == name:
                return vid
        return None


class DraftError(ValueError):
    pass


# ---- kinds: does a draft type fit what the binary reads? (S-Clash, ahead of submit)
_CLS = {"int": "int", "flt": "flt", "ptr": "ptr", "named": "agg", "arr": "agg"}


def kind_conflicts(S, key: str, t: tuple, structs: dict) -> list[tuple[str, list[int]]]:
    info = S.kinds.get(key)
    if info is None:
        return []
    fk = field_kind(t, structs)
    size, cls = (fk[0] if fk else None), _CLS.get(t[0])
    out = []
    if t[0] in ("int", "flt", "ptr"):
        for n, wit in sorted(info.sizes.items()):
            if size is not None and n != size:
                out.append((f"{size} bytes, but the binary accesses {n} bytes", list(wit)))
    for c, wit in sorted(info.classes.items(), key=lambda x: str(x[0])):
        if cls is not None and c is not None and c != cls:
            out.append((f"class {cls}, but the binary uses it as {c}", list(wit)))
    if t[0] == "named" and t[1] in structs:
        d = structs[t[1]]
        total = struct_size(d, structs)
        fields = {o: (n, ft) for o, n, ft in d.fields}
        for o, slot in sorted(info.layout.items()):
            if o in fields:
                fn_, ft = fields[o]
                k = field_kind(ft, structs)
                for n in sorted(slot.sizes):
                    if k and ft[0] != "named" and ft[0] != "arr" and n != k[0]:
                        out.append((f"{t[1]}.{fn_} is {k[0]} bytes, but the binary accesses {n} at +{o}", list(slot.witnesses)))
                continue
            inside = [(fo, n, ft) for fo, n, ft in d.fields if (k := field_kind(ft, structs)) and fo < o < fo + k[0]]
            if inside:
                continue
            if o + max(slot.sizes or {0}) > total:
                out.append((f"{t[1]} has size {total}, but the binary accesses +{o}", list(slot.witnesses)))
            else:
                out.append((f"{t[1]} has no field at +{o}, which the binary accesses", list(slot.witnesses)))
        for a in info.alloc:
            if a < total:
                out.append((f"{t[1]} has size {total}, but only {a} bytes are allocated", []))
    return out


# ---- helpers
def _at(s) -> int:
    return getattr(s, "at", 0) or getattr(s, "lo", 0)


def _defs(s) -> set[str]:
    return {v.id for v in _def_vars(s)}


def _def_vars(s):
    if isinstance(s, Let):
        return [s.var]
    if isinstance(s, CallStmt) and s.ret is not None:
        return [s.ret]
    return []


def _free_uses(items: list, defined: set[str], binders: set[str], out: dict) -> set[str]:
    """Record in `out` the variables each statement (by id) or condition (by ("cond", branch
    address)) reads before they are defined on every path; returns the variables defined after
    `items`. Only variables with a binder in the function count (`binders`)."""
    defined = set(defined)
    for it in items:
        if isinstance(it, Label):
            continue
        if isinstance(it, Ctx):
            reads = (var_refs(it.cond.branch.cond) & binders) if it.cond is not None else set()
            if it.kind == "do":
                after = _free_uses(it.body, defined, binders, out)
                if reads - after:
                    out[("cond", it.at)] = reads - after
                defined = after
                continue
            if reads - defined:
                out[("cond", it.at)] = reads - defined
            body = _free_uses(it.body, defined, binders, out)
            if it.kind == "if":
                ends = bool(it.body) and isinstance(it.body[-1], Return)
                orelse = _free_uses(it.orelse, defined, binders, out)
                defined = orelse if ends else (body & orelse)
            continue
        reads = set() if isinstance(getattr(it, "expr", None), Phi) else var_refs(it) & binders  # φ: read on edges
        if reads - defined:
            out[id(it)] = reads - defined
        defined |= _defs(it)
    return defined


def _ctxs(items: list):
    for it in items:
        if isinstance(it, Ctx):
            yield it
            yield from _ctxs(it.body)
            yield from _ctxs(it.orelse)


def _wrap(node: VNode, pred, make) -> None:
    """Replace, below `node`, every node satisfying pred by make(node) (not descending into it)."""
    for i, p in enumerate(node.parts):
        if isinstance(p, VNode):
            if pred(p):
                node.parts[i] = make(p)
            else:
                _wrap(p, pred, make)



def _brief(it) -> str:
    if isinstance(it, Label):
        return f"L_{it.addr:x}"
    if isinstance(it, Ctx):
        return f"{it.kind}@{it.at:x}"
    return f"{type(it).__name__.lower()}@{_at(it):x}"


def _shown_neg(items: list, at: int) -> bool | None:
    """Whether the starting view shows the branch at `at` with its condition negated (a structured
    loop or if tests the condition under which the body runs, often the IR branch's negation)."""
    for it in items:
        if isinstance(it, Ctx):
            if it.cond is not None and it.cond.branch.at == at:
                return it.cond.neg
            for sub in (it.body, it.orelse):
                found = _shown_neg(sub, at)
                if found is not None:
                    return found
    return None


def _node_key(S, k: str) -> str:
    """The key of the node class k resolves to (equal to k unless k is a resolved hole)."""
    try:
        return S.node_by_key(k).key()
    except KeyError:
        return k


def _implied(S, key: str, t: tuple, depth: int = 0):
    """(class, type) pairs a draft type sets: its own class, and through a pointer or an array
    the class of the pointee or element."""
    yield key, t
    if depth > 3 or t[0] not in ("ptr", "arr"):
        return
    inner = t[2] if t[0] == "ptr" else t[1]
    if inner is None:
        return
    try:
        node = S.node_by_key(key)
    except KeyError:
        return
    if node.tag == t[0] and node.to is not None:
        yield from _implied(S, node.to.key(), inner, depth + 1)
