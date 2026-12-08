## Summary

### The recovered type

`struct Item` (size 120, align 8), reconstructed from the 120-byte `memset` and the 120-byte stride in `main`:

```
struct Item {
  0:  tag    : i32      // variant selector 0..5
  4:  id     : i32      // global sequence counter
  8:  hash   : u64      // id*37 + 0x5f5e1000
  16: u_head : void     // union head: u64 in tag 0, u32/other widths in tags 2-5
  20: u_w20  : void     // u32 or u16 depending on tag
  24: u_b24  : void     // u32 or u8[] depending on tag
  25: b25    : u8
  28: n28    : i32
  32: n32    : i32
  36: n36    : i32
  40: u_b40  : void     // u32 or u8[16] depending on tag
  44: n44    : u16
  56: x56    : i32
}
```

The payload at +16 is a **tagged union** (tag 0: `u64`; tag 1: `char[24]` + 16 bytes + `u32`; tag 2: 7×`i32` + `u16`; tag 3: `u32` + `u16` len + `char[]`; tag 4: `u32`,`u32` + `u8[64]`; tag 5: `u32`). The engine forbids both overlapping fields (K-Struct) and union declarations, and requires each accessed offset to be a distinct field with a matching access size. The only non-contradictory encoding was to give the conflicting head offsets (+16, +20, +24, +40) opaque `void` fields, which tolerate the per-tag width reinterpretation, and concrete scaled fields elsewhere. `?T1` (web d1) and `?T54` (web d13) were unified since `main` drives the same 120-byte array through both.

### Final signatures
| fn | signature |
|---|---|
| init_common `sub_401156` | `void (Item *a0, u32/i32 kind)` — kind stored to tag |
| init_u64 `sub_4011c6` | `void (Item *, u64 value)` — 8-byte store at +16 |
| init_text `sub_4011f6` | `void (Item *, ptr i8 src, i32 extra)` |
| init_numbers `sub_401296` | `void (Item *, i32 seed)` |
| init_string `sub_401363` | `void (Item *, i32, ptr i8 src)` |
| init_bytes `sub_4013ca` | `void (Item *, i32, i32 count)` |
| init_single `sub_401451` | `void (Item *, i32 value, ...)` |
| hash_item `sub_40149e` | `u32 (Item *item)` |
| print_item `sub_40166c` | `void (Item *item)` |
| main `sub_401845` | `i32 (void)` (returns 0) |

### Retracted claims (kept as record)
- `a1`/`a2` `Payload = u8[104]` — mixed 2/4/8-byte accesses inside a byte blob (class agg vs int).
- `a3` overlapping union arms — `K-Struct`: fields may not overlap.
- `a4`/`a5` flat exact-size fields — `u64` at 16 clashes with 4- and 2-byte accesses at 16/20.
- `a6`/`a7` header-only struct — payload accesses land in padding.
- `a8`/`a9` per-function variant `V2` — parameter types unify across the whole web, so a single-variant struct conflicts with the other variants.
- `a10`/`a11` `agg` field — kind token has zero extent; +20.. still padding and class agg vs int.
- `a12`/`a13` hole-typed field `?T9` — no extent.
- `a14`/`a15` `int` field — same, class agg/no extent.
- `a16`/`a17` `any` field — same.
- `a19`/`a20` `void` at +16 only — remaining offsets still padding (replaced by the full-offset layout).

### Holes still open
None — `list_holes` reports no open holes and all ten functions report `complete`, with no active nogoods.

### Caveat
Because the IR cannot express a union, several values that flow through the opaque head are rendered as `void` (e.g. the `kind`/`seed`/`value` parameters and some loop counters). These are not open holes and not contradictions, but their display width is a consequence of the `void` union-head fields; the access sizes at every offset are nevertheless matched exactly.
