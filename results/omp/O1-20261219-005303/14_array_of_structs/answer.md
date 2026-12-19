All three functions are complete with no contradictory claims and no open holes.

## Structs declared
```c
struct Record {          // size 40, align 4  (was ?T1, stride-40 element)
  0:  f0: i32;
  4:  f1: i32;
  8:  f2: i32;
  12: f3: i32;
  16: f4: i32;
  20: f5: i32;
  24: f6: i32;
  28: f7: i32;
  32: f8: i32;
  36: flags: u16;        // low byte index, high byte forced odd
  38: cat: u8;           // 0..3, used as 4-bin category index
  39: ok: u8;            // boolean, tested as != 0
};

struct Stats {           // size 56, align 8  (was ?T7)
  0: s0: i64;  8: s1: i64;  16: s2: i64;  24: s3: i64;
  32: s4: i64; 40: s5: i64; 48: s6: i64;
};

struct Table {           // size 388, align 4  (was ?T196, frame buffer at stack[-1416])
  0:   c0: i32;  48:  c1: i32;  96:  c2: i32;  144: c3: i32;
  192: c4: i32;  240: c5: i32;  288: c6: i32;  336: c7: i32;
  384: cats: u8;
};
```

## Final function signatures
- `int?` — actually `print_records(a0: ptr Record, a1: u64, a2: ptr u8) -> void`  (renamed `items`, `count`, `title`)
- `print_stats(a0: ptr Stats, a1: ptr u8) -> void`  (renamed `stats`, `label`)
- `main() -> i32`

## Other notable type recoveries in `main`
- Loop index `v6` → `i64`; unsigned magic products `v164` → `u64`.
- The six per-field weighted accumulators `v658..v663` (T78–T83) → `i64`.
- 64-bit totals `v15/v30` (T93), `v17/v32/v677` (T94), `v272` (T106), scaled temporaries (T179/T183/T187) → `i64`.
- Min/max accumulators are `i32` with `INT_MAX`/`INT_MIN` sentinels (T74/T75), counters T76/T199/T202 → `i32`.
- All comparison/selection flags (T72, T84–T92) → `i32`.
- Record-category counter at `stack[-1924]` (T95/T97) → `i32`.
- `rep stosq` / `rep movsq` counts (17, 50, 60) → `u64` (T71/T197/T229).
- Block-copy chunks: 8-byte chunks → `i64`, 16-byte chunks → `i64[2]`.
- Frame scratch pointer `ptr#d3` (T73) → element `i64` (stride 8; 17-qword zeroing and two 3-long runs scaled by ×2500/1000).
- Snprintf/printf results → `i32` (T151/T191/T206), argument loads from the table → `i32`.

## Retractions / contradictions
None. No claim returned NOGOOD.

## Holes still open
None — `print_records`, `print_stats`, and `main` all report `complete`.
