## Summary

### Structs declared
- **`Node`** `size 40`, align 8:
  `{ 0: next: ptr Node; 8: hash: u32; 12: keylen: u16; 16: count: i32; 24: total: u64; 32: flag: ?T48 }`
  (flexible key bytes live at offset +40, evidenced by `calloc(1, len+41)`, `memcpy(v57+40, ...)`, `strcmp(v94+40, ...)`, but are not a fixed-layout field.)
- **`Table`** `size 32`, align 8:
  `{ 0: buckets: ptr ptr Node; 8: size: i32; 12: count: i32; 16: resizes: i32; 20: collisions: i32; 24: total: u64 }`
- **`Pair`** `size 8`:
  `{ 0: count: i32; 4: index: i32 }` — histogram element sorted by `qsort(..., 8, ...)`.

Unifying holes to these closed the large data webs: `?T10=Table`, `?T13=ptr Node`, `?T15=?T23=?T66=?T83=?T111=?T117=Node`, `?T75=Pair`.

### Final signatures
| fn | signature | status |
|---|---|---|
| c1 `sub_4011b6` | `(ptr u8, u64) -> u32` | complete |
| c2 `sub_401210` | `(ptr Table, i32) -> void` | complete |
| c3 `sub_401272` | `(ptr u8, u32) -> ptr Node` | complete |
| c4 `sub_4012f8` | `(ptr Table) -> void` | complete |
| c5 `sub_401405` | `(ptr Table, ptr u8) -> ptr Node` | complete |
| c6 `sub_4014bf` | `(ptr Table, ptr u8, u64, ?T48) -> void` | **blocked by `?T48`** |
| c7 `sub_40162e` | `(ptr Table, ptr u8) -> i32` | complete |
| c8 `sub_40175b` | `(ptr Table) -> void` | complete |
| c9 `sub_401972` | `(ptr Table) -> void` | complete |
| c10 `sub_401a51` | `(ptr Table) -> void` | complete |
| c11 `sub_401ade` | `() -> i32` | complete |

(`?T136` was typed via `type(ret of c11) = i32`; the bare hole label claim was rejected as unknown.)

### Retracted claims and why
- **a6** `?T15 = Node` (with `Node.flag: u8`) — NOGOOD **n1** `[S-Clash]`: call `401b6c` passes a 4-byte computed argument to `sub_4014bf`, while the callee saves only `dl` (the byte field). Retracted during resolution.
- **a1** (initial `Node` with `flag: u8`) — retracted to re-declare `Node` with offset 32 kept at the engine's own ambiguous kind via `?T48`.
- **a37** `?T48 = u32` — NOGOOD **n2** `[S-Clash]`: `u32` contradicts the 1-byte memory accesses at `4015b7` (`mov byte ptr [rax+0x20], dl`), `4019ce`, `401bb3` (`movzx eax, byte ptr [rax+0x20]`). Retracted.

`u8` and `u32` are each contradicted by one side of a real implicit truncation at the call site (`uint8_t` param called with an `int` expression); the IR shows no explicit conversion node, and `replace`/`raise` cannot prove a truncation equal, so it is not well-founded to claim either.

### Holes still open
- **`?T48 :: [1/4,1/4,int]`** in `sub_4014bf` — also the type of `Node.flag` (offset 32) and c6's 4th parameter. This is the only open hole; no nogoods remain active.
