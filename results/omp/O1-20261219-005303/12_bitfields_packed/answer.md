## Summary

### Structs declared
- `struct PackedRecord { 0: w0: u16; 2: w2: u16; 4: stamp: u32; 8: flags: u8 } size 12` — models the 4-element, 12-byte-stride array of packed bitfield records at `stack[-88..-41]` (offset 0/2: 2-byte bitfield words, offset 4: 32-bit timestamp-like constants `0x6553f100 + 60*i`, offset 8: 1-byte 5-bit-field word).
- (`Packed64` was declared during investigation and later retracted as it was based on a misreading.)

### Final signatures
- `void show_packed(label: ptr i8, data: ptr u8[8])` — complete. (`data` is an 8-byte packed buffer read as a whole 64-bit word and as its first byte; `label` receives `.rodata` string addresses.)
- `i32 main()` — returns `0`; not complete because of one hole (`?T158`).

Other recovered type facts: the 64-bit bitfield word at `stack[-128]` is `u64`; the 8-byte local at `stack[-152]` is `u64`; the byte-buffer local at `stack[-120]` is `u8`; the stack bases at `-94`, `-93`, `-80`, `-88`, `-74`, `-62`, `-50`, `-84` are `u8`/`u16`/`u32` matching their per-record fields; bitfield words and their RMW hidden operands were typed `u8`/`u16`, the 32-bit record stamps `u32`, `v160` (sign-extended `>>s 4`) `i16`, loop index `i32`, scaled indices `u64`, hash accumulator/intermediates `u32`, hash byte result `u8`, vector-logic pointer `ptr u8`, and the printf-group constants `u32` (`0xaabbccdd`, 412, 41, 300, …) with the 60-bit `0x17979d0c2e715807` as `u64`.

### Claims retracted (all marked in the record, no active nogoods)
1. `type(v7 of sub_401136) = u64` — NOGOOD: 1-byte access at offset 0 (`movzx r8d, byte ptr [rsi] @401154`). Replaced by modeling the pointee as `u8[8]` (`?T2 = u8[8]`) and `type(v7) = u8[8]`.
2. `declare struct Packed64 { 0: lo: u8; 0: all: u64 } size 8` — NOGOOD: overlapping struct fields not allowed.
3. `?T2 = Packed64` — NOGOOD: `u8` field conflicts with 8-byte load `@40113d`. Replaced by `?T2 = u8[8]`.
4. `?T2 = Packed64` (the alias) — NOGOOD n3, replaced by `?T2 = u8[8]`.
5. `?T158 = u32` — NOGOOD: 8-byte use at printf call `@40144c`.
6. `?T158 = u64` — NOGOOD: 4-byte `shl r9d, 6` at `@4013e7`.
7. Diagnostic `f32` probes on `?T200`, `?T225`, `?T227` — retracted after identifying them (`?T225` = record offset-8 byte storage at `stack[-80]`, `?T200`/`?T227` = byte-buffer end markers at `stack[-94]`/`stack[-93]`), then claimed as `u8`.
8. `Packed64` struct declaration retracted as misleading after the `u8[8]` resolution.

### Hole still open
- `?T158` in `main` (type of `v150`, kind `[4/8,4/8,int]`): the binary uses it as a 32-bit result (`shl r9d, 6` at `@4013e7`) but as an 8-byte operand in the printf argument expression (`@40144c`). Both `u32` and `u64` are refuted by the binary, so no plain scalar is well-founded; left open.
