All holes in the single function are closed and it checks complete.

## Structs declared
- `struct Cell { 0: kind: u8; 1: flag: u8; 2: code: u16 } size 4`
  - Derived from `ptr#d3` over `0x404530` with stride 4/32 and byte accesses at +0, +1 and 2-byte access at +2.
  - Bound with `?T4 = Cell`.

## Final signature
- `main` (was `sub_401146`): `fn main() -> i32`
  - `type(ret of c1) = i32` (returns 0)
  - `name c1 "main"` (sole user function, calls `__printf_chk`, `__snprintf_chk`, `strlen`)

## Other type claims recorded
- Loop counters/indices: `u64` for 64-bit indices/counters (`?T5`, `?T44`, `?T45`, `?T55`, `?T70`, `?T74`, `?T83`, `?T90`, `?T91`, `?T106`, `?T115`, `?T138`, `?T1`), `i32` for 32-bit counters/accumulators (`?T6`, `?T7`, `?T17`, `?T26`, `?T43`, `?T49`, `?T69`, `?T71`, `?T99`, `?T101`, `?T104`, `?T105`), `u32` for truncated unsigned values (`?T19`, `?T34`), and `i64` for signed 64-bit values (`?T72`, `?T111`).
- Memory types:
  - `?T102 = i32` (`ptr#d23`, `load[4,int]`, stride 4), propagated to `?T100 = ptr ?T102`, `?T98 = ptr ?T102`.
  - `?T103 = i32` (stack matrix `ptr#d24`), `?T89 = u8` (byte array at `0x404954`), `?T2 = u64` (`ptr#d1`, 8-byte zeroing), `?T125 = i32` (end-of-matrix sentinel at `&stack[-40]`).
  - `?T81 = ptr i8`, `?T82 = ptr i8` (6×32 character row pointers at `0x404060`).
  - `?T126 = i32`, `?T127 = i32`, `?T128 = i32` (4-byte-only data webs with layout `{0:[4,4]}`).

## Retractions
- None. No active or recorded NOGOODs (`list_nogoods` → `none`).

## Open holes
- None (`list_holes` → `no open holes`).
- Final verification: `complete("main")` → `complete`.

Note: signedness and symbolic names are not certified by the binary; they were chosen from the evidence (signed-division correction patterns, explicit unsigned casts/truncations, pointer stride and access sizes) and follow source conventions.
