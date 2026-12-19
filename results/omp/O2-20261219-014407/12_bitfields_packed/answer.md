## Summary

### Structs declared
- **None retained.** I tried declaring the 12-byte packed record `?T39` as `PackedElem { 0: f0: u16; 2: f1: u16; 8: f8: u8 } size 12`, but it was refuted, and no plain-struct representation can satisfy both access widths at offset 2. Details under *Holes still open* below.

### Final function signatures
- **`main`** (was `sub_401050`, code web `c1`): `fn main() -> i32` — takes 0 parameters, returns `i32` (`return 0` at `@401339`).
- **`read_first_byte`** (was `sub_401430`, code web `c2`): `fn read_first_byte(fmt: ptr u8, p: ptr u8) -> void` — `fmt` is the rodata string pointer passed at `0x402151`/`0x40215d`; `p` points to a byte (`load[1](p+0)`), with `?T5 = u8` and `?T75 = u8` for the loaded byte.

### Type claims recorded (selected, all accepted)
- Loop/value scalars: `?T1 = u32` (counter), `?T6 = u8` (7-bit field), `?T7 = i32` (`0xfffffffe` / signed bitfield extraction), `?T8 = u8` (5-bit field), `?T25 = u8` (4-bit field), `?T35 = i16` (arithmetic `>>s 4` sign-extended 12-bit field), `?T54 = u32` (rolling hash `h*31 + byte & 0xffffffff`), `?T66 = u8` (truncated hash byte).
- Packed constant words: `?T2/?T3/?T4 = u64`, `?T9/?T10/?T17/?T18/?T26/?T27 = u32` (masked `& 0xf8000000` OR results), `?T13/?T14/?T21/?T22/?T30/?T31 = u8` (byte-store operands and casts), `?T57/?T58/?T59 = u64` (the three packed 8-byte initializers at `rsp+0x3c/0x48/0x54`), `?T69 = u32`, `?T70 = u64`, `?T37 = u64` (pointer stride `i*12`), `?T53/?T55 = u32`, `?T34 = u32`, `?T40 = u64`, `?T65/?T67 = u64`.
- Pointers/bytes: `?T52 = u8` (raw byte pointer), `?T5 = u8`, `?T74 = ptr u8`, `?T75 = u8`.
- Names: `main`, `read_first_byte`, params `fmt` and `p`.

### Retracted claims and reasons
- `a1` — `declare struct PackedElem { 0: f0: u16; 2: f1: u16; 8: f8: u8 } size 12`: the `u16` field at `+2` clashed with the 1-byte bitfield access (`movzx r8d, byte ptr [rcx+2]` at `401195`, masked `&0x7f` at `4011b6`).
- `a6` — `?T39 = PackedElem`: same S-Clash witness as `a1`.
- `a30` — `?T41 = u32`: refuted because the value is also used as an 8-byte operand (`sar r9w` at `4011b1`).
- `a42` — `?T41 = u64`: refuted because the same value is produced by a 4-byte instruction (`shl r9d, 6` at `4011a7`).

### Holes still open (left unclaimed; no well-founded claim remains)
- **`?T39`** — `[>=9, 2, agg]`, layout `{2: [1/2,1/2,int], 8: [1,1,int]}`: the 12-byte packed bitfield record at `&stack[-72]` (stride 12). At byte offset 2 the binary performs both a 1-byte bitfield load (`load[1,int](+2) & 127`) and a 2-byte load (`load[2,int](+2) * 64`, shifted; `shl r9d,6` / `sar r9w,13`). A `u16` member is rejected against the 1-byte access (`S-Clash`); a `u8`, `u8[2]`, or nested-struct member is rejected against the 2-byte load (`no field of this width at +2`); duplicate/overlapping members are rejected (`fields ... overlap`); and there is no bitfield-width type in the claim grammar. The layout at offset 8 is a plain `u8`.
- **`?T41`** — kind `[4/8,4/8,int]`: value `v120` is certified at both 4-byte and 8-byte widths by the two witnesses above, so neither `u32` nor `u64` is consistent; no type covers a 4-or-8-wide scalar.

### Verification run after last edit
- `complete("read_first_byte")` → **complete**.
- `complete("main")` → **not complete: 2 open holes (`?T39`, `?T41`)** — both demonstrated inexpressible/contradictory as above.
- `list_nogoods(active_only=true)` → **none** (all refuted claims retracted); `list_claims` confirms the final claim set.
