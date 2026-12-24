"""Lifter normalisations found by the DeepSeek batch of 2026-11-22
(results/omp/O0-20261122-161704/findings.md, problems P2-P4), on the -O0 samples."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from asmwebir.session import Session

BIN = Path(__file__).resolve().parents[1] / "fixtures/samples/bin/O0"


@pytest.fixture(scope="module")
def s07():
    return Session(str(BIN / "07_singly_linked_list.stripped"))


@pytest.fixture(scope="module")
def s08():
    return Session(str(BIN / "08_doubly_linked_list.stripped"))


@pytest.fixture(scope="module")
def s10():
    return Session(str(BIN / "10_avl_tree.stripped"))


def header(view: str) -> str:
    return view.splitlines()[0]


def test_S_ABI_void_when_no_caller_reads_the_result(s07, s08):
    """P2: rax at `ret` of a void function is not a return value.
    08 lru_rotate (`steps-- > 0 && c->size > 1` leaves steps or c->size in rax),
    07 list_init (rax = l reloaded from its slot) are void; 07 list_remove_dept,
    whose result main reads, keeps its 4-byte return."""
    assert header(s08.view("sub_401592")).endswith("-> void")
    assert header(s07.view("sub_401176")).endswith("-> void")
    assert not header(s07.view("sub_401384")).endswith("-> void")


def test_S_ABI_fake_return_no_longer_merges_an_int_with_a_field(s08):
    """P2: before the fix, return φ(steps, c->size) put the int parameter `steps`
    and the 8-byte field `size` in one class, so `size: u64` was a nogood."""
    v = s08.view("sub_401592")
    assert "return φ" not in v and "return v" not in v


def test_L_Nest_offset_zero_field_pointer(s07):
    """P3: `pp = &l->head; … pp = &cur->next` is φ(l, cur + 48). `l` enters the φ as a
    pointer to its offset-0 field, so EmployeeList stays a struct of its own
    {0: ptr Node, 8: ptr Node, 16, 24} instead of collapsing into `ptr ptr Node`."""
    v = s07.view("sub_401176")  # list_init(EmployeeList *l)
    m = re.match(r"fn#c\d+ \S+\(a0#w\d+: ptr#d\d+ (\?T\d+)\)", header(v))
    assert m, header(v)
    lay = next(line for line in v.splitlines() if f"{m.group(1)} ::" in line)
    assert "0: ptr#" in lay and "8: ptr#" in lay and "16:" in lay and "24:" in lay


def test_S_Access_block_copy_chunks_are_not_fields(s10):
    """P4: `node->value = *city` (a 48-byte struct with char[20]) is copied in 8-byte
    chunks; the chunks must not become 8-byte fields at +8..+32 of the node. The real
    int64 fields at node+40 and node+48 (value.location.latitude/longitude, read
    elsewhere) stay."""
    v = s10.view("sub_4013d7")
    holes = v.split("holes:", 1)[1]
    node = next(line for line in holes.splitlines() if "64: ptr#" in line)
    for off in (8, 16, 24, 32):
        assert f" {off}: " not in node, node
    assert " 40: [8,8," in node and " 48: [8,8," in node


@pytest.fixture(scope="module")
def s14():
    return Session(str(BIN / "14_array_of_structs.stripped"))


def test_S_Access_interleaved_register_copy_is_not_fields(s14):
    """A struct returned by value (14 compute_stats, 136-byte SystemStats) is copied out
    of a stack struct that Clinic promoted to SSA values, with two registers interleaved:
    `mov rcx,[rbp-0xc0]; mov rbx,[rbp-0xb8]; mov [rax],rcx; mov [rax+8],rbx`. There is no
    load in the IR to pair with, so the copy is read from the machine code; its chunks
    give no layout to the hidden return pointer's pointee."""
    f = s14.ks.prog.functions["sub_4016ce"]
    assert {0x401a78, 0x401a7b, 0x401a8d, 0x401a91} <= f.copy_chunks
    v = s14.view("sub_4016ce")
    m = re.match(r"fn#c\d+ \S+\(a0#w\d+: ptr#d\d+ (\?T\d+)", header(v))
    lay = next(line for line in v.split("holes:", 1)[1].splitlines() if f"{m.group(1)} ::" in line)
    assert ":>" not in lay, lay


def test_S_Access_rep_movs_is_not_an_array_of_units(s14):
    """`rep movsq` (14 main, a 480-byte copy) is lifted as a loop of 8-byte loads and
    stores; it gives neither an 8-byte access nor an 8-byte stride."""
    at = 0x40237f
    assert at in s14.ks.prog.functions["sub_401fa5"].copy_chunks
    assert not [p for p in s14.ks.premises.items
                if getattr(p, "at", None) == at and type(p).__name__ in ("Access", "Stride")]


def test_S_Access_overlapping_moves_are_not_a_copy(s07):
    """07 list_reverse: `prev = cur; cur = next` moves 8-byte locals by one slot. Source
    and destination overlap, so it is not a block copy."""
    assert not s07.ks.prog.functions["sub_401480"].copy_chunks


def test_unused_frame_pointer_is_not_a_hole(s07):
    """-O0 `mov rbp, rsp` lifts to `let v = &stack[0]`, which nothing reads: its pointee
    hole had no evidence and stayed open in every function (07: 7 of 44 holes). The let is
    dropped; stack slots that are used keep their `&stack[-n]` addresses."""
    views = [s07.view(f) for f in s07.ks.prog.functions]
    assert not any("= &stack[0];" in v for v in views)
    assert any("&stack[-" in v for v in views)
