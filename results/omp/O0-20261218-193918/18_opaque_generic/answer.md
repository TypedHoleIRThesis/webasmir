Recovery complete: all 11 functions are `complete`, `list_holes` reports **no open holes**, and `list_nogoods` reports **none** (no claim was ever refuted, so nothing was retracted).

## Structs declared

```c
struct Ring {                       // size 72 (calloc(1,72) in sub_4011b6)
  0:  data:       ptr u8            // byte buffer, calloc(capacity, elem_size)
  8:  elem_size:  u64               // stored from arg 1; memcpy size; pointer scale
  16: capacity:   u64               // stored from arg 2; ring modulo/limit
  24: head:       u64               // ring index, advanced mod capacity
  32: count:      u64               // stored item count
  40: written:    u64               // total pushes (incremented each push)
  48: wrapped:    u64               // overwrite/full events
  56: full_cb:    u64               // callback address (0x401630), treated as 8-byte int in binary
  64: ctx:        ptr u8            // context passed to callback (&stack[-108])
};

struct Arena {                      // size 40 (calloc(1,40) in sub_4014e2)
  0:  data:       ptr u8            // raw byte pool, calloc(1, capacity)
  8:  capacity:   u64               // pool size
  16: used:       u64               // bump cursor (aligned in arena_alloc)
  24: high_water: u64               // max used ever
  32: allocs:     u32               // 4-byte allocation counter
};
```

Generic byte-pointer holes bound to `u8`: `?T4` (Ring.data pointee), `?T41` (Ring.ctx), `?T27` (Arena.data), `?T36` (arena_alloc result), `?T10` (push/pop element buffer), `?T6/?T11/?T22/?T30` (unused frame pointers). `?T9 = ptr u8` (ring_slot return).

## Final signatures

| id | signature |
|---|---|
| c1 | `ptr Ring ring_create(u64 elem_size, u64 capacity)` |
| c2 | `ptr u8 ring_slot(ptr Ring a0, u64 index)` |
| c3 | `void ring_push(ptr Ring a0, ptr u8 elem)` |
| c4 | `i32 ring_pop(ptr Ring a0, ptr u8 out)` |
| c5 | `u64 ring_count(ptr Ring a0)` |
| c6 | `void ring_destroy(ptr Ring a0)` |
| c7 | `void ring_foreach(ptr Ring a0, ptr u8 fn, ptr u8 ctx)` |
| c8 | `ptr Arena arena_create(u64 capacity)` |
| c9 | `ptr u8 arena_alloc(ptr Arena a0, u64 size, u64 align)` |
| c10 | `void arena_destroy(ptr Arena a0)` |
| c11 | `i32 main()` |

## Key inference highlights
- **Signedness**: loop counters/indices/flags and `ring_pop` status `i32`; explicitly `(u32)`-cast expressions `u32`; truncating casts `(u16)/(u8)` typed `u16`/`u8`; sizes/capacity/counts `u64`; `strlen` and `strlen`-like 8-byte results `u64`.
- **`?T54 = i32` and `?T73 = u16`** match the stack stores at `stack[-152]` (4 bytes) and `stack[-150]` (2 bytes) inside the 48-byte message buffer.
- **`?T43 = u32`** (shared web `#w72` across `v424/v385/v407`) and **`?T47 = i32`** (message tag phi, web `#w78`).

## Retracted claims
None — every claim was accepted on first try.

## Remaining open holes
None. The only convention-based (non-contradictable) picks were `?T39`/`?T40` (unconstrained integer locals in `main`: `i32`) and `?T92`/return of `main` (`i32`).
