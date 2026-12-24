## Summary

### Final signatures
- `sub_401136(label: ptr i8, a1: ?T2) -> void` — `?T2 :: [2/4, 2/4, int]` still open.
- `main() -> i32` (`sub_401178`, no params, returns 0).

### Claims recorded (active)
- `type(param 1 of c1) = ptr i8` (a0 is an 8-byte rdi given `.rodata` string addresses).
- `name(param 1 of c1) = "label"`.
- `name c2 "main"`, `type(ret of c2) = i32`.
- Array/stack slots (from the stores `0x11111111..0x88888888`, the 4-byte ops, and the stride-4 print loop):
  - `?T5 = i32` (loop element / pointer stride 4), `?T6 ?T7 ?T9 ?T10 ?T11 ?T12 = i32`, `?T8 = i32` (slot `stack[-76]`, also word-aliased), `?T3 = u64` (slot `stack[-56]`: 8-byte zero store, low 4 bytes read).
  - `?T15 = i8[8]` (slot `stack[-44]`: 8-byte `"vm-core-"` write, address passed to printf), `?T4 = u64` (slot `stack[-40]`: 8-byte zero store).
- Builder temporaries/constants: `?T18 = u8` (v200 flags), `?T19 = u8` (v199), `?T25 = u64` (v88, used under 64-bit mask), `?T13 = i32` (v192 = 0x400500), `?T37 = i32` (v201 = v192+12), `?T14 = i32`, `?T16 = i32`, `?T54..?T61 = i32` (bare int literals 0x7ffff000, 48, 160..167).

### Struct declarations
None accepted as a real type: the overlapping/type-punned slots cannot be expressed.
- `declare struct U8 { 0: i: i32; 0: s: i16 } size 4` → NOGOOD (overlapping fields rejected).
- `declare union ...` → not parseable; the claim language/engine has no union form.
- A probe struct `S2 { 0: lo: i16; 2: hi: i16 }` was declared then retracted (no evidence, and it would not represent the alias).

### Retracted claims and why
- `type(param 2 of c1) = i32` → NOGOOD: unified web `?T2` also sees 2-byte accesses (word load/store at `rsp+0xc`).
- `?T15 = u64`, `?T15 = i32` → replaced by `i8[8]`; the i32 probe showed `?T15` is `stack[-44]`, the 8-byte `"vm-core-"` write passed as a string.
- `?T4 = ptr i8`, `?T4 = i32` → replaced by `u64`; probes showed `?T4` is `stack[-40]` (8-byte zero store), not the `stdout` load.
- `?T8 = ...` probe? no; `?T2 = i16` → NOGOOD: 4-byte accesses (0x11111111, etc.) in the same web.
- `declare struct U8` and `declare struct S2` retracted as above.

### Holes still open
- `?T2 :: [2/4, 2/4, int]` in both `sub_401136` and `main`: one value web conflates 4-byte `int` arithmetic/values (array sum, doubling) with the 2-byte word load/store at `stack[-76]` (an anonymous-union alias of the low 16 bits of an `int`). No scalar type can be both widths, and overlapping struct fields/unions cannot be declared, so this hole is left open on the evidence.
- The `putc` stream argument `load[8,?](0x404038)` remains an untyped imported global (`stdout`); it is not presented as a numbered open hole.
