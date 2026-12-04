I've reached the limit of well-founded claims. Final state and summary:

## Structs declared

**`Item`** — size 40, align 4 (the array element; c1 fills it, c2 transposes it, c4 reduces it, c6 prints it, c8 sorts it with element size 40):
```
0: a: i32; 4: b: i32; 8: c: i32; 12: d: i32; 16: e: i32; 20: f: i32;
24: g: i32; 28: h: f32; 32: id: i32; 36: s: i16; 38: x: u8; 39: y: u8
```
Evidence: c1 stores offsets 0,4,8,12,16,20,24 as 4-byte ints; offset 28 gets 0x3f800000/0xbf800000 (±1.0f); offset 32 gets index+500 (printed by c6 as a 4-byte int, no float promotion); 36 is 2-byte, 38/39 1-byte flags.

**`Flat`** — size 400, align 4 (c2 output / c3 in-place / c8 print-sort buffer):
```
0: m: i32[96];   // 8 x 12 int matrix
384: x: u8[12];
396: n: i32;
```

**`Stats`** — size 136, align 8 (c4/c5 output, c8 reads it):
```
0: v0: f64; 8: v1: f64; ... 128: v16: f64   (17 distinct f64 fields)
```

## Final signatures
| fn | signature |
|---|---|
| c1 `init_items` | `(items: ptr ?T1, n: i64) -> void` |
| c2 `items_to_columns` | `(items: ptr ?T1, n: i64, out: ptr Flat) -> void` |
| c3 `matrix_transform` | `(out: ptr Flat) -> void` — **complete** |
| c4 `compute_stats` | `(stats: ptr Stats, items: ptr ?T1, n: i64) -> void` |
| c5 `stats_from_values` | `(stats: ptr Stats, a1..a5: ?, a6..a22: f64) -> void` (arity 23 certified) |
| c6 `print_items` | `(items: ptr ?T1, n: i64, title: ptr u8) -> void` |
| c7 `print_labeled_double` | `(value: ptr f64, label: ptr u8) -> void` |
| c8 `main` | `() -> i32` |

## Claims retracted (with reason)
- **a5** `Stats { 0: v: f64[17] }` — NOGOOD n1–n16: each of the 17 slots is accessed as its own field; an array field spans them.
- **a7** `?T139 = Stats` — depended on a5; re-established with the 17-field `Stats`.
- **a10** `?T1 = Item` — NOGOOD n17: c8's `rep movsq` array copy accesses offset 0 of this web as 8 bytes, clashing with `Item`'s i32 at 0.
- **a12/a19** `?T3` as i64 then i32 — NOGOOD n18/n19: same index is kept in 8-byte form (×40 addressing, 64-bit compare) *and* truncated into 4/2/1-byte stores; no single width fits.
- **a96** `arity #c5 = 17` — NOGOOD n20: the code web certifies 23 live-in registers.

## Holes left open (not well-founded / genuinely contradictory)
- **`?T1`** (c1,c2,c4,c6,c8): one data web used both as `Item*` (40-byte stride fields) and as an 8-byte-chunk copy pointer — no struct satisfies both. This is why c2/c6/c8 can't complete.
- **c1 `?T3`** (mixed 8-byte/4-byte/2-byte/1-byte uses) and its x87/256-bit intermediates `?T7–?T36`.
- **c2 `?T74`**: an unused `&stack[0]` local pointer.
- **c4**: `?T141` (unused frame pointer) plus ~43 wide 256-bit floating intermediates (`?T143…?T234`).
- **c5 `?T235–?T239`** (register args a1–a5, purpose not determinable) and wide intermediates `?T257…?T274`.
- **c7 `?T301`** and **c8 `?T342`**: internal scratch/ANC holes with no visible accesses.

Only `matrix_transform` is fully complete; all structural/data-web holes were closed, the rest are compiler/lifter artifacts or the contradictory `?T1` view.
