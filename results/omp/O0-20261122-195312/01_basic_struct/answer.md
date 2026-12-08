## Summary

Opened the binary, worked function by function, and closed everything the premises actually certify.

### Structs declared
- **`Info`** — final: `declare struct Info { 0: name: i8[16]; 16: key: u32; 20: color: u32; 24: value: f32; 28: count: i32 } size 32` (claim a38, assigned to `?T83` via a39). Evidence: `memset(a0,0,32)`, `strncpy(...,15)` at +0, dword store of the key at +16, dword store of `lerp_color`'s result at +20, `movss` at +24, constant 5 at +28.
- **`Record`** — final: `declare struct Record { 0: id: i64; 8: name: i8[24]; 32: a: u64; 40: b: u8[4]; 44: v: u8[8]; 52: c: u32; 56: d: u64; 64: e: u32; 68: info: Info; 100: mode: u16; 102: flag: i8; 104: score: i64 } size 112` (a86). Evidence: `memset(a0,0,112)`, 8-byte id, `strncpy(...,23)` name, and stores at 32/40/44/52/56/64/100/102/104; main indexes one array with stride 112 and passes elements at base+32/+48/+56/+68, confirming a single 112-byte object. Assigned as pointee in `?T115 = Record` (a78) and `?T167 = ptr Record` (a57).

### Final signatures
| fn | signature |
|---|---|
| sub_401156 | `void sub_401156(void)` |
| sub_4011a8 | `void sub_4011a8(void)` |
| sub_401236 | `void sub_401236(void)` |
| sub_4012a9 | `void sub_4012a9(void)` |
| c5 | `u32 lerp_color(u32, i32, u8)` |
| c6 | `void info_init(ptr Info, ptr u8, u32)` |
| c7 | `void record_init(ptr Record, u64, ptr u8)` — pointee `?T93` still open |
| c8 | `void record_update(ptr Record)` |
| c9 | `void record_print(ptr Record)` |
| c10 | `i32 main(void)` |

### Claims retracted (NOGOODs)
- **alignment**: `i64` at +44 (n1) — x86 stores 8 bytes at 44 but C layout requires 8-alignment → modelled as opaque blob.
- **S-Clash, pointer-typed data web `#d17`**: n2/n5/n6/n8/n9–n13/n15/n17/n18. The engine merges the 24-byte char-buffer argument (`snprintf`/`strncpy` source, used as an address at 40181f) with the 4-byte integer values stored at `Info+16/+20/+24` and `Record+40/+52/+64`, typing that whole web `[8,8,ptr]`. Any struct member at those 4-byte slots then contradicts it.
  - `?T83 = Info` was only accepted after `type(a2 of sub_401407) = u32` (a16) broke the Info-side link — that is the final state.
  - `?T93 = Record` could never be accepted: the offset-40 store of the truncated pointer value forces a pointer-sized member, but a pointer at 40 swallows the 8-byte access at 44 (n19 overlap), and padding is rejected (n9–n13). Retracted a5/a7/a13/a19/a79/a84 for this.
- **overlapping members**: `40: ptr u8` + `44: u8[8]` (n19) — rejected.
- **`type(v133 of sub_4014b2) = u32`** (a17/a20, n14/n16) — the value is a premise-level member of `#d17`, whose type is fixed as pointer; the 4-byte truncation the binary performs is not expressible.
- Minor layout revisions of `Info`/`Record` were retracted and replaced (a1, a3, a4, a6, a8, a12, a14, a85).

### Holes still open (left open deliberately)
- **`?T93`** (record_init's `a0` pointee): blocked by the `#d17` pointer-web clash described above; the same bytes are typed through `?T115 = Record` in the two other record functions.
- **SIMD/256-bit artifacts** (kinds `⊤`, no scalar width in the type lattice): `?T14` in sub_401236; `?T103/?T112/?T113` in record_init; and 16 holes in main (`?T125/?T126/?T127/?T147/?T148/?T151/?T152/?T153/?T160/?T161/?T162/?T168/?T174/?T176/?T185/?T186`). Several, like `?T185/?T186` (`v32/v33`), have no premises at all (pure vararg placeholders) and `?T103` is a `(u128)` cast.

Six functions are complete with no open holes: sub_401156, sub_4011a8, sub_4012a9, lerp_color, info_init, record_update, record_print (7), plus no active nogoods remain.
