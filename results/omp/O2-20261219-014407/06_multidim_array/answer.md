## Complete — `sub_401060` has no open holes

### Structs declared
| Struct | Fields | Size | Evidence |
|---|---|---|---|
| `Cell` | `0: a: u8`, `1: b: u8`, `2: c: u16` | 4 (align 2) | `?T4` / data web `#d2` at `0x404530` walks an `[8][8]` array with inner stride 4, outer stride 32 and accesses offsets 0/1/2 with widths 1/1/2; only the 3 fields are touched (`v17->a`, `v17->b`, `v17->c`). |

### Final signature
`fn#c1 sub_401060() -> i32` — 0 parameters, returns `i32` (constant `0` at `@40155b`).

### Type bindings claimed (all recorded, none retracted)
- **Pointers / aggregates**
  - `?T4 = Cell` (data web `#d2`, the `Cell[8][8]` grid at `0x404530`).
  - `v244 = ptr i32` (`ptr#d1`: zero-fill walker over `0x404520`, only typed access `store[4](v2+0)=0`).
  - `v434`, `v685`, `v652 = ptr u8` (`ptr#d13`: byte arrays at `0x404954` and the 6×32-byte `snprintf` buffers at `0x404060`).
  - `v154 = ptr i32`, and the interior-pointer webs `v137`, `v473`, `v147 = ptr i32` (the `int [3][8][8]` array at `0x404630`; all three compare/step with the same pointer arithmetic).
  - `v502 = ptr i32` (`&stack[-312]`, the `[8][8] i32` stack array, row stride 32).
  - `?T111`, `?T112`, `?T113 = i32` (anonymous 4-byte stack locals at `&stack[-284]`, `&stack[-88]`, `&stack[-60]`).
- **Counters / integers**
  - 32-bit: `v264`/`v265`/`v14`/`v287` = `u32`; `v269`, `v270`, `v312`, `v315`, `v347`, `v351`, `v355`, `v472`, `v477`, `v503`, `v506`, `v519` = `i32`.
  - 64-bit: `v241` = `u64` (rep-stosq count); `v245`, `v308`, `v319`, `v323`, `v342`, `v343`, `v359`, `v394`, `v435`, `v436`, `v661`, `v511`, `v512`, `v515`, `v526`, `v570` = `i64` (all directly added/multiplied into 64-bit addresses, or the signed 64-bit `/7` magic multiply).

### Retracted claims
None — no claim returned a NOGOOD.

### Holes still open
None (`complete(sub_401060)` returns `complete`; `list_holes` reports `no open holes`).

### Notes / residual uncertainty
Signedness and the exact source widths of the tool-unconstrained holes (`[?,?,⊤]` / `[?,?,int]`) are not binary-certifiable; I chose natural C widths matching how each value is used (address arithmetic widened to 64-bit, small loop counters 32-bit). The `ptr i32` choice for the global zero-fill walker `?T2` is the weakest inference: the engine only certifies a 4-byte, 4-aligned element at offset 0 (from `store[4](v2+0)=0`); the surrounding `rep stosq` is an untyped bulk clear covering the whole global region.
