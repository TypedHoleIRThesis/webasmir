All functions are complete, no active nogoods, no open holes.

## Structs declared

**`struct Item` (size 120)** — the tagged-union record allocated as six consecutive stack items (`local_744 … local_144`, stride 120, `memset(a0,0,120)`):

```
struct Item {
  0:  tag:  u32;    // discriminator 0..5 (switch/`<= 5`)
  4:  id:   u32;    // incrementing global sequence id (0x404048)
  8:  hash: u64;    // id*37 + 0x5f5e1000
  16: value: void;  // union payload slot: u64 in variant 0, u32 in variants 1..5
  20: f20:  void;   // u32 (v2/v4) or u16 (v3) or char[] start (v5)
  24: f24:  void;   // u32 (v2) or u8[64] bytes (v4)
  25: f25:  u8;     // byte printed for variant 4
  28: f28:  u32;    // variant-2 field (0)
  32: f32:  u32;    // variant-2 field (id*1000 + a2)
  36: f36:  u32;    // variant-2 field (id*2000 + a3)
  40: f40:  void;   // u32 (v2) or u8[16] (v1)
  44: f44:  u16;    // variant-2 field
  56: f56:  u32;    // variant-1 field (0x30201)
} size 120
```

The `void` slots are the union members: the binary accesses those offsets at different widths in different tag variants (`+16` both 4 and 8 bytes, `+20` 2 and 4, `+24` 1 and 4, `+40` 1 and 4), so no non-overlapping concrete-width field can be certified there. `?T1` and `?T49` both resolve to `Item` (`type(a0 of sub_401156) = ptr Item`, `?T49 = Item`).

## Final signatures

| fn | address | final signature |
|---|---|---|
| `item_init` | sub_401156 | `(ptr Item, u32) -> void` |
| c2 | sub_4011c6 | `(ptr Item, void) -> void` (tag 0) |
| c3 | sub_4011f6 | `(ptr Item, ptr u8, u32) -> void` (tag 1) |
| c4 | sub_401296 | `(ptr Item, void, i32, i32, i32) -> void` (tag 2) |
| c5 | sub_401348 | `(ptr Item, void, ptr u8) -> void` (tag 3) |
| c6 | sub_4013af | `(ptr Item, void, void) -> void` (tag 4) |
| c7 | sub_401436 | `(ptr Item, void, ptr u8) -> void` (tag 5) |
| `item_hash` | sub_401483 | `(ptr Item) -> u32` |
| `item_print` | sub_40165f | `(ptr Item) -> void` |
| `main` | sub_4017f4 | `() -> i32` |

Other hole claims: `?T9 = ptr u8`, `?T12 = i32`, `?T13 = u64`, `?T23 = ?T24 = ?T25 = i32`, `?T35 = ptr u8`, `?T38 = i32`, `?T48 = ptr u8`, `?T50 = u32`, `?T55 = i32`, `?T61 = ?T62 = ?T69 = u32`, `?T77 = ?T82 = ?T88 = i32`, `?T96 = u32`, `?T100 = u32`, `?T101 = i32`, `type(ret of c10) = i32`.

## Retracted claims

- **a1** `declare struct Tagged { … 16: payload: u8[104] } size 120` — retracted: the engine showed the binary accesses individual fields at `+20,+24,+28,+32,+36,+40,+44,+56` inside the byte payload, and uses the union member at `+16` as an int, not an aggregate.
- **a2** `type(a0 of sub_401156) = ptr Tagged` — retracted with the same contradiction (NOGOODs n1–n9). Replaced by concrete-width fields plus `void` for the genuinely variant-sized union slots (a3/a4), which validated without nogoods.

## Holes still open

None — `list_holes` reports "no open holes" and all ten functions return `complete`; `list_nogoods` reports none.
