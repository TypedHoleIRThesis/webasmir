"""Typed accesses in the view (S-Field, S-Index, T-Index) on the O0 running example.

Claims give the store types; the view must show every access those types explain
as a field, an element or a typed stack object, and keep the raw load/store for
any access they do not explain exactly.
"""
from __future__ import annotations

import re

import pytest

from ..conftest import FIX, symbols

COUNTER = "declare struct Counter { 0: zero: i64; 8: count: i32 } size 16"


@pytest.fixture
def sess():
    from asmwebir.session import Session

    s = Session(str(FIX / "running_example.O0.stripped"))
    s.names = symbols(FIX / "running_example.O0.elf")
    return s


def pointee_hole(sess, fn: str) -> str:
    return re.search(r"ptr#d\d+ (\?T\d+)", sess.view(sess.names[fn]).splitlines()[0]).group(1)


def test_S_Index(sess):
    """Rules: S-Index, T-Index.

    `a[i]` through a pointer to an array, and on a stack array."""
    out = sess.claim(f"{pointee_hole(sess, 'sum16')} = i32[16]")
    assert "NOGOOD" not in out
    assert re.search(r"\(v\d+ \+ \(\*a0\)\[v\d+\]\);", sess.view(sess.names["sum16"]))
    main = sess.view(sess.names["main"])
    assert re.search(r"local (local_\d+): i32\[16\];", main)
    arr = re.search(r"local (local_\d+): i32\[16\];", main).group(1)
    assert re.search(rf"{arr}\[v\d+\] = \(a0 \* v\d+\);", main)  # arr[i] = i * argc
    assert f"(&{arr})" in main  # sum16(arr): the address of the whole array


def test_S_Field_stack_object(sess):
    """Rules: S-Field, S-Arg.

    A stack slot passed as `ptr Counter` is a typed local."""
    sess.claim(COUNTER)
    sess.claim(f"{pointee_hole(sess, 'counter_bump')} = Counter")
    assert "a0->count = (a0->count + 1);" in sess.view(sess.names["counter_bump"])
    main = sess.view(sess.names["main"])
    local = re.search(r"local (local_\d+): Counter;", main).group(1)
    assert f"{sess.names['counter_bump']}(&{local});" in main


def test_S_Field_keeps_unexplained_access_raw(sess):
    """Rules: S-Field, V-Raw.

    A struct without a field at +8 leaves that access raw."""
    sess.claim("declare struct Half { 0: zero: i64 } size 16")
    sess.claim(f"{pointee_hole(sess, 'counter_bump')} = Half")
    v = sess.view(sess.names["counter_bump"])
    assert "a0->zero = 0;" in v
    assert "store[4](a0 + 8) = (load[4,int](a0 + 8) + 1);" in v


def test_param_name_applies_to_body_uses():
    """A parameter named by position (`name(param i of c)`) is shown under that name in
    the body as well as the header (02 fs_new: `strncpy(v55, name, 31)`, not `a0`)."""
    from pathlib import Path
    from asmwebir.session import Session
    s = Session(str(Path(__file__).resolve().parents[1]
                    / "fixtures/samples/bin/O0/02_recursive_struct.stripped"))
    s.claim('name(param 1 of c1) = "name"')
    s.claim('name(param 2 of c1) = "kind"')
    v = s.view("sub_4011b6")
    assert v.splitlines()[0].count("name#") == 1 and "kind#" in v.splitlines()[0]
    assert re.search(r"strncpy\(v\d+, name, 31\)", v) and "(kind == 2)" in v
    assert " a0" not in v and " a1" not in v
