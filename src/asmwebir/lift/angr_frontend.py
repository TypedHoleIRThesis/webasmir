"""Lift an ELF x86-64 (SysV) binary into AsmWebIR terms using angr.

We use angr for function recovery (CFGFast), the calling-convention analysis
(live-in argument registers) and Clinic's SSA form of AIL. We never import
angr's type guesses, variable names or prototypes' C types: only register
numbers, sizes and dataflow cross this boundary. Everything angr-specific is
confined to this module, which is pinned to angr 9.2.147.
"""
from __future__ import annotations

import logging
from functools import lru_cache

from ..ir.syntax import (
    BinOp, Block, Branch, Call, CallStmt, Const, Conv, Expr, Function, Jump, Let,
    Load, Opaque, Phi, StackAddr, Program, Residual, Return, Store, UnOp, Var, VarRef,
    var_refs,
)
from ..trace import rule

log = logging.getLogger(__name__)

SKIP_NAMES = {
    "_start", "_init", "_fini", "deregister_tm_clones", "register_tm_clones",
    "__do_global_dtors_aux", "frame_dummy", "_dl_relocate_static_pie",
}

_BINOPS = {
    "Add", "Sub", "Mul", "And", "Or", "Xor", "Shl", "Shr", "Sar", "Div", "Mod",
    "CmpEQ", "CmpNE", "CmpLT", "CmpLE", "CmpGT", "CmpGE", "LogicalAnd", "LogicalOr",
}


def _angr():
    import angr  # heavy import, keep lazy

    logging.getLogger("angr").setLevel(logging.ERROR)
    logging.getLogger("cle").setLevel(logging.ERROR)
    logging.getLogger("pyvex").setLevel(logging.ERROR)
    return angr


def sub_name(addr: int) -> str:
    return f"sub_{addr:x}"


def lift_binary(path: str, only: list[int] | None = None, ail: dict[str, str] | None = None) -> Program:
    """Lift the user functions of an ELF binary. If `ail` is given, it receives each
    function's AIL (Clinic's output, the input of our lifter) as text, by function name."""
    angr = _angr()
    proj = angr.Project(path, auto_load_libs=False)
    cfg = proj.analyses.CFGFast(normalize=True, data_references=True)

    externals: dict[int, str] = {}
    code: dict[int, object] = {}
    for f in sorted(proj.kb.functions.values(), key=lambda f: f.addr):
        if f.is_plt or f.is_simprocedure:
            externals[f.addr] = f.name
            continue
        sec = proj.loader.main_object.find_section_containing(f.addr)
        if f.is_alignment or f.size == 0 or sec is None or sec.name != ".text":
            continue
        code[f.addr] = f
    keep = user_code(proj, code) if only is None else set(only)
    candidates = [code[a] for a in sorted(keep) if a in code]

    names = {f.addr: sub_name(f.addr) for f in candidates}
    names.update(externals)
    functions: dict[str, Function] = {}
    call_tables: dict[int, tuple[str, ...]] = {}
    for f in candidates:
        fn = _lift_function(proj, cfg, f, names, call_tables, ail)
        drop_unused_frame_addresses(fn)
        functions[fn.name] = fn
    for f, stores in block_copy_stores(candidates).items():
        functions[sub_name(f)].copy_chunks = frozenset(stores)
    prog = Program(path=path, functions=functions, externals=externals, call_tables=call_tables)
    drop_unobserved_returns(prog, rax_read_after_calls(proj, candidates))
    return prog


_RAX = {"rax", "eax", "ax", "al", "ah"}

_MOVES = {"mov", "movq", "movdqu", "movdqa", "movups", "movaps", "movupd", "movapd"}


@rule("S-Access")
def block_copy_stores(funcs) -> dict[int, set[int]]:
    """Read block copies from the machine code: per function, the addresses of the
    loads and stores that are chunks of a copy `mov r, [s + j]; ...; mov [d + j + δ], r`.

    The lifted IR alone is not enough: Clinic promotes a stack struct to SSA
    variables, so a copy out of it (e.g. a struct returned by value through the
    hidden pointer) is lifted as `store[8](a0 + k) = v` with no load to match.
    GCC interleaves registers (`mov rcx, [rbp-0xc0]; mov rbx, [rbp-0xb8];
    mov [rax], rcx; mov [rax+8], rbx`), so a load is paired with the next store
    of the same register. Within a basic block, pairs with the same bases (not
    redefined in between), size and δ, whose source chunks are contiguous, form a
    run; runs of at least 2 chunks whose source and destination do not overlap
    are block copies. `rep movs` / `rep stos`
    (lifted as a loop of n-byte stores) are block copies or fills of n-byte units.
    """
    from capstone import x86

    out: dict[int, set[int]] = {}
    for f in funcs:
        for blk in f.blocks:
            try:
                insns = blk.capstone.insns
            except Exception:  # pragma: no cover - unreadable block
                continue
            gen: dict[str, int] = {}  # register -> number of writes so far (bases must not change)
            pending: dict[str, tuple] = {}  # register -> (src base, gen, disp, size) of its load
            runs: dict[tuple, list[tuple[int, int]]] = {}
            for ins in insns:
                ci = ins.insn
                if ins.mnemonic.startswith(("rep movs", "rep stos")):  # memcpy / memset of n units
                    out.setdefault(f.addr, set()).add(ins.address)
                    _bump(ci, gen, pending)
                    continue
                ops = ci.operands if ins.mnemonic in _MOVES else ()
                if len(ops) == 2:
                    dst, src = ops
                    if (dst.type == x86.X86_OP_REG and src.type == x86.X86_OP_MEM
                            and src.mem.index == 0 and src.mem.base != 0):
                        sb = ci.reg_name(src.mem.base)
                        r = ci.reg_name(dst.reg)
                        _bump(ci, gen, pending)
                        if sb not in (r, "rip"):
                            pending[r] = (sb, gen.get(sb, 0), src.mem.disp, src.size, ins.address)
                        continue
                    if (dst.type == x86.X86_OP_MEM and src.type == x86.X86_OP_REG
                            and dst.mem.index == 0 and dst.mem.base != 0):
                        r = ci.reg_name(src.reg)
                        if r in pending and pending[r][3] == dst.size:
                            sb, sg, sd, n, la = pending.pop(r)
                            db = ci.reg_name(dst.mem.base)
                            if db == "rip":
                                continue
                            k = (db, gen.get(db, 0), sb, sg, dst.mem.disp - sd, n)
                            runs.setdefault(k, []).append((sd, ins.address, la))
                        continue
                _bump(ci, gen, pending)
            for k, chunks in runs.items():
                db, dg, sb, sg, delta, n = k
                chunks.sort()
                group = [chunks[0]]
                for c in chunks[1:] + [None]:
                    if c is not None and c[0] == group[-1][0] + n:
                        group.append(c)
                        continue
                    # source and destination of a copy do not overlap; shifted scalar moves
                    # between locals (07 `prev = cur; cur = next`) do
                    overlap = (db, dg) == (sb, sg) and abs(delta) < len(group) * n
                    if len(group) >= 2 and not overlap:
                        out.setdefault(f.addr, set()).update(a for c in group for a in c[1:])
                    group = [c] if c is not None else []
    return out


def _bump(ci, gen: dict[str, int], pending: dict[str, tuple]) -> None:
    """Record the registers an instruction writes: a written register no longer holds its
    load, and a written base starts a new generation (chunks across it are not one copy)."""
    _, written = ci.regs_access()
    for w in written:
        r = ci.reg_name(w)
        gen[r] = gen.get(r, 0) + 1
        pending.pop(r, None)


def rax_read_after_calls(proj, funcs) -> tuple[dict[int, bool], dict[int, set[int]]]:
    """Read from the machine code which call results are used.

    Returns (read, passthrough): read[callee] is True if some direct call site
    reads rax/eax/ax/al/ah before overwriting it; passthrough[callee] holds the
    callers that return with rax untouched right after the call (a call in tail
    position), whose result is read only if that caller itself returns a value.
    The lifted IR alone is not enough: Clinic may delete the store of a call
    result (e.g. into a local array read through computed addresses).
    """
    read: dict[int, bool] = {}
    passthrough: dict[int, set[int]] = {}
    for f in funcs:
        for site in f.get_call_sites():
            tgt, ret = f.get_call_target(site), f.get_call_return(site)
            if tgt is None:
                continue
            seen = False
            try:
                insns = proj.factory.block(ret).capstone.insns if ret is not None else []
            except Exception:  # pragma: no cover - unreadable return site: assume read
                insns, seen = [], True
            for ins in insns:
                regs_r, regs_w = ins.insn.regs_access()
                if {ins.insn.reg_name(r) for r in regs_r} & _RAX:
                    seen = True
                    break
                if ins.mnemonic == "ret":
                    passthrough.setdefault(tgt, set()).add(f.addr)
                    break
                if {ins.insn.reg_name(r) for r in regs_w} & _RAX or ins.mnemonic in ("call", "jmp"):
                    break
            read[tgt] = read.get(tgt, False) or seen
    return read, passthrough


@rule("S-ABI")
def drop_unobserved_returns(prog: Program, asm: tuple[dict[int, bool], dict[int, set[int]]] | None = None) -> None:
    """A function returns a value only if some caller reads it.

    Lifted without a prototype, every function whose rax is defined at `ret`
    seems to return it, including `void` functions, where rax holds whatever was
    computed last (at -O0 often a parameter reloaded from its slot, or one arm of
    `&&`). Such a fake return unifies unrelated values (e.g. an `int` parameter
    with an 8-byte field). The binary certifies a return value only through its
    callers: if no direct call site reads rax, the function is `void`.

    A call site reads the result if the lifted IR reads the call's result
    variable, if the call is nested in an expression, or if the machine code
    after the call reads rax (`asm`, from rax_read_after_calls). A call in tail
    position reads it only if its caller returns a value (least fixpoint).
    Functions with no direct call site, or whose address is taken (call tables,
    code pointers passed as constants), keep their return: their callers are not
    all visible.
    """
    by_addr = {f.addr: f.name for f in prog.functions.values()}
    asm_read, passthrough = asm if asm is not None else ({}, {})
    called: dict[str, bool] = {}  # callee -> some direct call site reads the result
    taken: set[str] = {n for names in prog.call_tables.values() for n in names}
    for f in prog.functions.values():
        reads = set().union(*(var_refs(s) for s in f.stmts)) if f.blocks else set()
        for s in f.stmts:
            top = s.call if isinstance(s, CallStmt) else None
            for c in _calls(s):
                if not (isinstance(c.target, str) and c.target in prog.functions):
                    continue
                # a call nested in an expression (`a[i] = f(x)`, `g(f(x))`) reads its result
                used = c is not top or (s.ret is not None and s.ret.id in reads)
                called[c.target] = called.get(c.target, False) or used
            taken |= {by_addr[c.value] for c in _consts(s) if c.value in by_addr}
    for name in called:
        called[name] = called[name] or asm_read.get(prog.functions[name].addr, False)
    # callers not all visible (no direct call site, or address taken): whoever calls them may read rax
    unseen = {n for n in prog.functions if n not in called or n in taken}
    returning = {n for n, f in prog.functions.items() if f.returns_value and (called.get(n, True) or n in taken)}
    changed = True
    while changed:  # a tail call's result is read when its caller returns it to a reader
        changed = False
        for n, f in prog.functions.items():
            if n in returning or not f.returns_value:
                continue
            # main is never called by lifted code, and Clinic may give it no return value when rax
            # passes through unchanged (`call get_val; add rsp, 8; ret`); libc still reads it
            if any((g := by_addr.get(c)) in returning or g in unseen for c in passthrough.get(f.addr, ())):
                returning.add(n)
                changed = True
    for n, f in prog.functions.items():
        if f.returns_value and n not in returning:
            f.returns_value = False
            for b in f.blocks:
                b.stmts = [Return(None, s.at) if isinstance(s, Return) else s for s in b.stmts]
    void = {n for n, f in prog.functions.items() if not f.returns_value}
    for f in prog.functions.values():  # call sites of a void function define no result
        for b in f.blocks:
            b.stmts = [CallStmt(s.call, None, s.at)
                       if isinstance(s, CallStmt) and s.call.target in void and s.ret is not None else s
                       for s in b.stmts]


def drop_unused_frame_addresses(fn: Function) -> None:
    """Drop `let v = &stack[k]` (stack-address arithmetic only) when nothing reads v.

    At -O0 Clinic keeps the frame pointer set up by `mov rbp, rsp` as `let v = &stack[0]`,
    while every stack access is already rewritten to its own `&stack[-n]`, so v is never
    read. Its pointee hole has no access, call or value flow to type it and stays open
    unless an agent guesses. Such a let carries no load, call or variable, so dropping it
    loses no evidence about any other value.
    """
    def frame_address(e) -> bool:
        terms = _subterms(e)
        return (any(isinstance(t, StackAddr) for t in terms)
                and all(isinstance(t, (StackAddr, Const, BinOp, UnOp, Conv)) for t in terms))

    reads = set().union(*(var_refs(s) for s in fn.stmts)) if fn.blocks else set()
    for b in fn.blocks:
        b.stmts = [s for s in b.stmts
                   if not (isinstance(s, Let) and s.var.id not in reads and frame_address(s.expr))]


def _consts(node) -> list[Const]:
    return [n for n in _subterms(node) if isinstance(n, Const)]


def _calls(node) -> list[Call]:
    return [n for n in _subterms(node) if isinstance(n, Call)]


def _subterms(node) -> list:
    out, todo = [], [node]
    while todo:
        n = todo.pop()
        out.append(n)
        if isinstance(n, Let):
            todo.append(n.expr)
        elif isinstance(n, CallStmt):
            todo.append(n.call)
        elif isinstance(n, Call):
            todo.extend(n.args)
            if not isinstance(n.target, str):
                todo.append(n.target)
        elif isinstance(n, BinOp):
            todo += [n.a, n.b]
        elif isinstance(n, (UnOp, Conv)):
            todo.append(n.a)
        elif isinstance(n, Load):
            todo.append(n.addr)
        elif isinstance(n, Store):
            todo += [n.addr, n.data]
        elif isinstance(n, Phi):
            todo.extend(v for _, v in n.srcs)
        elif isinstance(n, Branch):
            todo.append(n.cond)
        elif isinstance(n, Return) and n.value is not None:
            todo.append(n.value)
    return out


def user_code(proj, code: dict[int, object]) -> set[int]:
    """User functions = closure over the call graph from main and from code
    pointers stored in data sections (not .init_array/.fini_array, which hold
    the crt's frame_dummy and __do_global_dtors_aux)."""
    roots = {a for a, f in code.items() if f.name == "main"}
    obj = proj.loader.main_object
    for sec in obj.sections:
        if sec.name in {".data", ".data.rel.ro", ".rodata"} and sec.memsize:
            for off in range(0, sec.memsize - 7, 8):
                try:
                    w = proj.loader.memory.unpack_word(sec.vaddr + off)
                except Exception:
                    break
                if w in code:
                    roots.add(w)
    if not roots:  # no main recovered: fall back to every .text function not named by the crt
        return {a for a, f in code.items() if f.name not in SKIP_NAMES}
    seen, todo = set(), list(roots)
    cg = proj.kb.callgraph
    while todo:
        a = todo.pop()
        if a in seen or a not in code:
            continue
        seen.add(a)
        if a in cg:
            todo.extend(cg.successors(a))
    return seen


def _lift_function(proj, cfg, f, names: dict[int, str], call_tables, ail: dict[str, str] | None = None) -> Function:
    angr = _angr()
    name = names[f.addr]
    # Clinic consults callee prototypes recovered by earlier Clinic runs, which
    # makes call-site arguments depend on lifting order. Reset them so every
    # function is lifted as if alone: call arguments then come from the
    # registers defined at the call site (the S-Arg reading of the binary).
    for g in proj.kb.functions.values():
        if not g.is_plt and not g.is_simprocedure:
            g.prototype = None
            g.calling_convention = None
            g.is_prototype_guessed = True
    try:
        clinic = proj.analyses.Clinic(f)
    except Exception as exc:  # pragma: no cover - lifter fragility is reported, not hidden
        log.warning("Clinic failed on %s: %s", name, exc)
        return Function(name, f.addr, f.size, [], [Block(f.addr, [Residual(f.addr, f.addr + f.size, f"clinic: {exc}")])])

    lifter = _AilLifter(proj, name, names, call_tables)
    params: list[Var] = []
    for idx, arg in enumerate(clinic.arg_list):
        bits = arg.size * 8 if getattr(arg, "size", None) else 64
        params.append(Var(name, f"a{idx}", bits))
    lifter.param_by_reg = {arg.reg: params[i] for i, arg in enumerate(clinic.arg_list) if hasattr(arg, "reg")}

    nodes = sorted(clinic.graph.nodes(), key=lambda n: (n.addr, n.idx or 0))
    if ail is not None:
        args = ", ".join(f"{a} (size {a.size})" for a in clinic.arg_list)
        ail[name] = f"args: {args or 'none'}\n" + "\n".join(n.dbg_repr() for n in nodes)
    defined = _defined_vvars(nodes)
    lifter.defined = defined
    blocks = []
    for n in nodes:
        stmts = []
        for s in n.statements:
            try:
                out = lifter.stmt(s)
            except Exception as exc:  # keep the instruction as typed residual code (T-Resid)
                a = getattr(s, "ins_addr", None) or n.addr
                out = Residual(a, a, f"lifter: {type(exc).__name__}: {exc}")
            if out is not None:
                stmts.append(out)
        blocks.append(Block(n.addr, stmts))
    returns_value = any(isinstance(s, Return) and s.value is not None for b in blocks for s in b.stmts)
    return Function(name, f.addr, f.size, params, blocks, returns_value,
                    symbol=None if f.name.startswith("sub_") else f.name)


def _defined_vvars(nodes) -> set[int]:
    import ailment

    out: set[int] = set()
    for n in nodes:
        for s in n.statements:
            if isinstance(s, ailment.Stmt.Assignment) and isinstance(s.dst, ailment.Expr.VirtualVariable):
                out.add(s.dst.varid)
            if isinstance(s, ailment.Stmt.Call) and isinstance(getattr(s, "ret_expr", None), ailment.Expr.VirtualVariable):
                out.add(s.ret_expr.varid)
    return out


class _AilLifter:
    def __init__(self, proj, fn_name, names, call_tables):
        self.proj = proj
        self.fn = fn_name
        self.names = names
        self.call_tables = call_tables
        self.param_by_reg: dict[int, Var] = {}
        self.defined: set[int] = set()

    # -- variables
    def var(self, vv) -> Var | None:
        if vv.was_parameter:
            p = self.param_by_reg.get(vv.parameter_reg_offset)
            if p is not None:
                return p
        return Var(self.fn, f"v{vv.varid}", vv.bits)

    def _undefined(self, vv) -> bool:
        return not vv.was_parameter and vv.varid not in self.defined

    # -- statements
    def stmt(self, s):
        import ailment

        S = ailment.Stmt
        at = getattr(s, "ins_addr", None) or 0
        if isinstance(s, S.Label):
            return None
        if isinstance(s, S.Assignment) and isinstance(s.dst, ailment.Expr.VirtualVariable):
            src = s.src
            # spills of callee-saved registers (initial values never defined here)
            if isinstance(src, ailment.Expr.VirtualVariable) and self._undefined(src):
                return None
            return Let(self.var(s.dst), self.expr(src, at), at)
        if isinstance(s, S.Store):
            return Store(self.expr(s.addr, at), self.expr(s.data, at), s.size, at)
        if isinstance(s, S.Call):
            call = self.call(s, at)
            ret = s.ret_expr if isinstance(getattr(s, "ret_expr", None), ailment.Expr.VirtualVariable) else None
            return CallStmt(call, self.var(ret) if ret is not None else None, at)
        if isinstance(s, S.ConditionalJump):
            return Branch(self.expr(s.condition, at), _target(s.true_target), _target(s.false_target), at)
        if isinstance(s, S.Jump):
            return Jump(_target(s.target), at)
        if isinstance(s, S.Return):
            vals = list(s.ret_exprs or [])
            return Return(self.expr(vals[0], at) if vals else None, at)
        return Residual(at, at, f"unmodelled statement {type(s).__name__}: {s}")

    def call(self, c, at) -> Call:
        import ailment

        args = tuple(self.expr(a, at) for a in (c.args or []))
        tgt = c.target
        if isinstance(tgt, ailment.Expr.Const):
            return Call(self.names.get(tgt.value, sub_name(tgt.value)), args, at)
        if isinstance(tgt, str):
            return Call(tgt, args, at)
        texpr = self.expr(tgt, at)
        targets = self._table_targets(tgt)
        return Call(texpr, args, at, targets)

    def _table_targets(self, tgt) -> tuple[str, ...]:
        """Resolve `call [table + idx*8]`: read consecutive code pointers from the table."""
        import ailment

        if not isinstance(tgt, ailment.Expr.Load):
            return ()
        addr = tgt.addr
        base = None
        if isinstance(addr, ailment.Expr.BinaryOp) and addr.op == "Add":
            for o in addr.operands:
                if isinstance(o, ailment.Expr.Const):
                    base = o.value
        if base is None:
            return ()
        if base in self.call_tables:
            return self.call_tables[base]
        mem = self.proj.loader.memory
        out = []
        for i in range(256):
            try:
                ptr = mem.unpack_word(base + 8 * i)
            except Exception:
                break
            if ptr not in self.names or ptr in getattr(self, "_externals", ()):  # only lifted functions
                break
            out.append(self.names[ptr])
        self.call_tables[base] = tuple(out)
        return tuple(out)

    # -- expressions
    def expr(self, e, at) -> Expr:
        import ailment

        E = ailment.Expr
        if isinstance(e, E.VirtualVariable):
            return VarRef(self.var(e))
        if isinstance(e, E.Const):
            return Const(e.value if isinstance(e.value, int) else 0, e.bits)
        if isinstance(e, E.Load):
            return Load(self.expr(e.addr, at), e.size, getattr(e, "ins_addr", None) or at)
        if isinstance(e, E.BinaryOp):
            op = e.op
            if op not in _BINOPS:
                return Opaque(str(e), e.bits)
            a, b = e.operands
            return BinOp(op, self.expr(a, at), self.expr(b, at), e.bits, bool(getattr(e, "signed", False)))
        if isinstance(e, E.Convert):  # Convert subclasses UnaryOp: test it first
            return Conv(self.expr(e.operand, at), e.from_bits, e.to_bits, bool(e.is_signed))
        if isinstance(e, E.UnaryOp):
            return UnOp(e.op, self.expr(e.operand, at), e.bits)
        if isinstance(e, E.StackBaseOffset):
            return StackAddr(e.offset)
        if isinstance(e, E.Phi):
            return Phi(tuple((src[0] if src else 0, self.expr(v, at)) for src, v in e.src_and_vvars if v is not None))
        if isinstance(e, ailment.Stmt.Call):
            return self.call(e, at)
        return Opaque(str(e), getattr(e, "bits", 64) or 64)


def _target(t) -> int:
    import ailment

    if isinstance(t, ailment.Expr.Const):
        return t.value
    return -1
