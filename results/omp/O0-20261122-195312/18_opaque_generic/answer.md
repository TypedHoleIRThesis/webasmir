All well-founded claims are in, with **no NOGOODs** raised during the entire session, so nothing needed retracting.

## Summary

### Structs declared
```
struct Queue  size 72           struct Arena  size 40
 0: buf        ptr u8            0: buf         ptr u8
 8: elem_size  u64               8: capacity    u64
16: capacity   u64              16: offset      u64   (bump pointer)
24: head       u64              24: high_water  u64   (max offset)
32: count      u64              32: allocations u32   (4-byte counter)
40: pushes     u64
48: drops      u64
56: callback   u64   (code ptr)
64: context    ptr u8
```
Evidence: `queue_new` does `calloc(1,72)` and fills offsets 0/8/16; push/pop use 24 as head, 32 as live count (32==16 means full; 32 decremented on pop), 40 bumped per push, 48 bumped per overflow drop, 56 is a `call` target, 64 a pointer forwarded to it. `arena_new` does `calloc(1,40)`; `arena_alloc` uses 16 as running offset, 24 as watermark, 32 as a 4-byte allocation counter.

### Final signatures
| fn | signature |
|---|---|
| c1 `queue_new` | `(u64 elem_size, u64 capacity) -> ptr Queue` |
| c2 `queue_at` | `(ptr Queue, u64 idx) -> ptr u8` |
| c3 `queue_push` | `(ptr Queue, ptr ?T10) -> void` |
| c4 `queue_pop` | `(ptr Queue, ptr ?T10) -> i32` (0 empty / 1 ok) |
| c5 `queue_count` | `(ptr Queue) -> u64` |
| c6 `queue_free` | `(ptr Queue) -> void` |
| c7 `queue_foreach` | `(ptr Queue, ?T23 fn, ptr ?T24 ctx) -> void` |
| c8 `arena_new` | `(u64 size) -> ptr Arena` |
| c9 `arena_alloc` | `(ptr Arena, u64 size, u64 align) -> ptr ?T36` |
| c10 `arena_free` | `(ptr Arena) -> void` |
| c11 `main` | `() -> i32` |

### Claims retracted
None — no claim was contradicted by the binary.

### Holes left open (deliberately, not well-founded)
- **?T6, ?T11, ?T22, ?T30** — dead `&stack[0]` locals, never loaded/stored through; no evidence for a pointee.
- **?T10** — the generic queue element. It is passed 48-byte (`&stack[-168]`) and 4-byte (`&stack[-176]`, `&stack[-180]`) buffers through the *same* push/pop parameter; no single type fits.
- **?T23, ?T24** — opaque iteration callback and its context (a string address in one call, a stack int in another).
- **?T36** — the arena allocator's return. Four allocations of sizes 4/20/8/32 are merged into one web; it is a raw byte region, not one struct.
- **?T39, ?T40** — `v474 = 0`, `v475 = 10`: unsized constants with no uses that pin a width.
- **?T84, ?T85** — 128/256-bit opaque vector temporaries (`Conv(256->128)` arithmetic of the opaque-generic predicate); no C type applies.

Completed: c1, c6, c8, c10. The rest are blocked only by the generic/opaque holes above, which the binary genuinely does not certify.
