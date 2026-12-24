"""Pantograph drafts (§23–§26) on the O1 running example: boundaries, propagation,
alteration and healing in a draft, then submit (claims, derivations, raises, dead code).

Each test drives the session as an agent does (draft_open / draft_edit / draft_submit,
claim) and checks what the agent would read.
"""
from __future__ import annotations

import pytest

from ..conftest import FIX

LIST_SUM, DISPATCH, SUM16, IABS = "sub_401136", "sub_401180", "sub_4011a1", "sub_4011b6"
NODE = "declare struct Node {{ 0: next: ptr Node; 8: val: {} }} size 16"
STEP4 = ["delete @401151", "unwrap @401139", "unwrap @401149", "wrap @401140 .. @401143 while @401149"]


@pytest.fixture
def s():
    from asmwebir.session import Session

    return Session(str(FIX / "running_example.O1.stripped"))


def draft(s, fn: str, *ops: str) -> str:
    did = s.draft_open(fn).split()[1]
    for op in ops:
        out = s.draft_edit(did, op)
        assert not out.startswith("error"), out
    return did


def obligation(s):
    return s.ks.obligations[f"a{len(s.ks.claims)}"]


def test_P_Field(s):
    """Rules: P-Var, P-Field.

    A draft type re-points accesses through its pointee."""
    v = s.draft_view(draft(s, LIST_SUM, NODE.format("i32"), "type a0 = ptr Node"))
    assert "a0#w9: ptr#d1 Node" in v
    assert "v5 = (v5 + a0->val);" in v and "a0 = a0->next;" in v
    assert "![" not in v


def test_T_Err(s):
    """Rules: T-Err, A-Error.

    A draft the binary contradicts is shown with an error
    boundary and a witness; only the access that does not fit stays raw."""
    v = s.draft_view(draft(s, LIST_SUM, NODE.format("i64"), "type a0 = ptr Node"))
    assert "{ptr#d1 Node}![Node/[>=16, 8, agg]]" in v
    assert "Node.val is 8 bytes, but the binary accesses 4 at +8 — witness 401140" in v
    assert "{load[4,int](a0 + 8)}![Node has no field of this width at +8]" in v
    assert "a0 = a0->next;" in v


def test_A_AddArg(s):
    """Rules: A-AddParam, A-AddArg.

    A parameter added to a code web shows at its call
    sites with the argument the S-Arg hint finds (here: the caller's own a3)."""
    v = s.draft_view(draft(s, DISPATCH, "add param of c1"))
    assert "(a1, a2, a3, +a3)" in v


def test_H_Arg(s):
    """Rules: A-DropArg, H-Arg.

    A dropped argument is kept as a comment; adding the
    parameter back heals the call."""
    did = draft(s, DISPATCH, "drop param 3 of c1")
    assert "(a1, a2, /* ⫽ a3 */)" in s.draft_view(did)
    s.draft_edit(did, "add param of c1")
    assert "(a1, a2, a3)" in s.draft_view(did)


def test_H_Var(s):
    """Rules: Seg-Cut, Seg-Paste, H-Var.

    Cutting a binder frees its uses (⫽); pasting it
    back where it binds them heals the draft."""
    did = draft(s, LIST_SUM, "cut @40113b")
    v = s.draft_view(did)
    assert "⫽v5" in v and "free variables" in v
    s.draft_edit(did, "paste before @401140")
    v = s.draft_view(did)
    assert "⫽" not in v


def test_E_Submit(s):
    """Rules: E-Submit.

    A draft's edits become ordinary claims; the view shows them."""
    did = draft(s, LIST_SUM, NODE.format("i32"), "type a0 = ptr Node", "type ret = i32",
                "rename a0 node", "rename v5 total", "rename c2 list_sum")
    out = s.draft_submit(did, "Step 1")
    assert "NOGOOD" not in out
    assert "list_sum(node#w9: ptr#d1 Node) -> i32" in out
    assert "total = (total + node->val);" in out and "node = node->next;" in out
    assert did not in s.drafts


def test_S_Rewrite(s):
    """Rules: S-Rewrite, V-Extract.

    The view is structured: copies propagated, SSA
    left, the loop and its guard recovered."""
    v = s.view(LIST_SUM)
    assert "if (a0 == null) {" in v and "do {" in v and "} while (a0 != null);" in v
    assert "goto" not in v and "φ" not in v


def test_S_Rewrite_falls_back_flat():
    """Rules: S-Rewrite.

    A cycle the structurer cannot express (a goto back into the body) leaves the
    function flat instead of recursing forever (this function used to hang)."""
    from asmwebir.session import Session

    s = Session(str(FIX / "samples/bin/O2/09_binary_tree.stripped"))
    v = s.view("sub_401550")
    assert "goto" in v and "cycle" in s._structured["sub_401550"]


def test_E_Derived(s):
    """Rules: E-Derived.

    Step 4: the agent's while loop is the guarded do-while rotated;
    nothing is recorded and the view shows the agent's form from then on."""
    out = s.draft_submit(draft(s, LIST_SUM, *STEP4))
    assert "derived, certain (E-Derived) — loop-rotation" in out
    assert not s.ks.claims
    v = s.view(LIST_SUM)
    assert "while (a0 != null) {" in v and "if (a0 == null)" not in v


def test_E_Derived_do_to_while(s):
    """Rules: E-Derived.

    A do-while whose condition holds on entry (v3 = a0, so
    v3 != a0 + 64) is a while loop."""
    out = s.draft_submit(draft(s, SUM16, "unwrap @4011b3", "wrap @4011aa#2 .. @4011ac while @4011b3"))
    assert "derived, certain (E-Derived) — do-to-while" in out


def test_E_Raise(s):
    """Rules: E-Raise.

    Step 5: the UB-free abs is proved by z3 equal to the binary."""
    out = s.claim(f"raise @4011bd of {IABS} = (int)(a0 < 0 ? -(unsigned)a0 : a0)")
    assert "NOGOOD" not in out
    assert obligation(s).status == "proved"


def test_E_Raise_tested(s):
    """Rules: E-Raise.

    In a loop z3 is not used; the raise is tested on edge and random inputs."""
    s.claim(f"raise @4011ac of {SUM16} = v3 + 4")
    assert obligation(s).status.startswith("tested(")


def test_E_Raise_one_byte_load():
    """Rules: E-Raise.

    A 1-byte load is one memory byte, not a concatenation (z3.Concat needs two): O1/12
    bitfields reads the low byte of the u64 at a1+0 with `movzx r8d, byte ptr [rsi]`."""
    from asmwebir.session import Session

    s = Session(str(FIX / "samples/bin/O1/12_bitfields_packed.stripped"))
    out = s.claim("raise @401154#1 of sub_401136 = (u8)v7")
    assert "NOGOOD" not in out
    assert obligation(s).status == "proved"


def test_S_Refute(s):
    """Rules: S-Refute.

    Step 5: the naive abs is undefined at INT_MIN; a wrong expression
    differs from the binary; a restructuring that changes behaviour is refuted by testing."""
    out = s.claim(f"raise @4011bd of {IABS} = (a0 < 0) ? -a0 : a0")
    assert "[S-Refute]" in out and "a0 = INT_MIN" in out and "undefined behaviour" in out
    out = s.claim(f"raise @4011ac of {SUM16} = v3 + 8")
    assert "[S-Refute]" in out
    out = s.draft_submit(draft(s, IABS, "unwrap @4011ba"))
    assert "raise body of sub_4011b6" in out and "[S-Refute]" in out


def test_E_Dead(s):
    """Rules: E-Dead.

    Hiding a statement needs evidence that nothing changes: a let whose
    value is read has none, and the view keeps it."""
    out = s.claim(f"dead @40113b of {LIST_SUM}")
    assert "[E-Dead]" in out and "is read at" in out
    assert "let v5#w10: ?T7 = 0;" in s.view(LIST_SUM)


def test_E_Dead_premise():
    """Rules: E-Dead.

    An unused pure let has premise-level evidence; the view hides it."""
    from asmwebir.session import Session

    s = Session(str(FIX / "running_example.O0.stripped"))
    assert "@4012d5" in s.view("sub_401287")
    out = s.claim("dead @4012d5 of sub_401287")
    assert "NOGOOD" not in out and obligation(s).status == "premise"
    assert "@4012d5" not in s.view("sub_401287")


def test_V_Update(s):
    """Rules: V-Update, T-Up.

    A claim made while a draft is open shows in it as ↑ until accepted."""
    did = draft(s, LIST_SUM, "rename v5 total")
    s.claim("type(ret of c2) = i32")
    v = s.draft_view(did)
    assert "{i32}↑[?T7→i32]" in v and "`accept`" in v
    s.draft_edit(did, "accept")
    assert "↑" not in s.draft_view(did)
