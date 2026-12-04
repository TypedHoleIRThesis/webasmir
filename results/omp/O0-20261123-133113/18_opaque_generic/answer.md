## Summary

I recovered the types of `18_opaque_generic.stripped` through the IR tool. No active contradictions remain (`list_nogoods` → none); all well‑founded claims were accepted.

### Structs declared

```c
struct Message {            // size 48  — ring-buffer element
    0:  tag: i32;           // only certified field (4-byte int at +0)
};                          // size 48: elem size from gvec_new(48,5), memset(...,48)

struct GVec {               // size 72 — calloc(1,72)
    0:  data: ptr Message;  // calloc(capacity, elem_size)
    8:  elem_size: u64;
    16: capacity: u64;
    24: head: u64;          // oldest / overwrite index
    32: count: u64;
    40: n_push: u64;        // ++ on every push
    48: n_overflow: u64;    // ++ when a push overwrites while full
    56: on_overflow: u64;   // code address (binary certifies int class)
    64: ctx: ptr u8;
};

struct Arena {              // size 40 — calloc(1,40)
    0:  base: ptr u8;       // calloc(1,size)
    8:  size: u64;
    16: used: u64;          // bump pointer
    24: peak: u64;          // high-water mark
    32: n_alloc: u32;       // 4-byte allocation counter
};
```

All GVec fields are 8‑byte loads/stores in the binary, so the bounded‑width “ints” are really 8‑byte integers. Two further structs (`ArenaBlock`, `ArenaRaw`) were declared while trying to close the arena block hole but were **not** assigned; they remain as inert records.

### Final signatures

| fn | signature | status |
|---|---|---|
| `gvec_new` (#c1) | `(u64 elem_size, u64 capacity) -> GVec*` | complete |
| `gvec_at` (#c2) | `(GVec*, u64 index) -> Message*` | complete |
| `gvec_push` (#c3) | `(GVec*, Message*) -> void` | complete |
| `gvec_pop` (#c4) | `(GVec*, Message*) -> i32` (bool) | complete |
| `gvec_count` (#c5) | `(GVec*) -> u64` | complete |
| `gvec_free` (#c6) | `(GVec*) -> void` | complete |
| `gvec_foreach` (#c7) | `(GVec*, u64 callback, u8* ctx) -> void` | complete |
| `arena_new` (#c8) | `(u64 size) -> Arena*` | complete |
| `arena_alloc` (#c9) | `(Arena*, u64 size, u64 align) -> ?T36*` | 1 hole |
| `arena_free` (#c10) | `(Arena*) -> void` | complete |
| `main` (#c11) | `() -> i32` | 3 holes |

### Claims retracted (with reason)
- **a11** `?T10 = ptr Message` — `?T10` is the *pointee* variable of `ptr#d4 ?T10`; the claim produced `ptr ptr Message`. Replaced by **a12** `?T10 = Message`.
- **a41** `?T36 = ArenaBlock` → **NOGOOD S‑Clash**: the arena block is written as 2‑ and 4‑byte integers at offset 0, and 2‑/1‑byte integers at +2/+3 (inside a `u32@0`), and 4 bytes at +4, 1 byte at +16 — genuinely overlapping variant payloads.
- **a43** `?T36 = ArenaRaw` (`u8[24]`) → **NOGOOD S‑Clash**: the binary uses the block as integer members at +0, +2, +3, +4, +16, which the engine rejects inside a byte array.

### Holes left open
- `?T36` (`arena_alloc`, `main`): the pointer target of `arena_alloc`. Four distinct allocations (a 4‑byte, a 20‑byte, an 8‑byte `{u16,u16,f32}`, and a 32‑byte string buffer) are merged into one type by the engine because they share the same return; their certified accesses overlap, so it is a union of variants, not a struct. No struct/array claim is sound, so it stays open.
- `?T84`, `?T85` (`main`): loop‑carried 256‑bit “⟨…Conv(256→128)…⟩” values produced by opaque dead‑code (the opaque predicate’s vector computation). They have no premises and no source‑level type; left open deliberately per “only claim what the evidence supports.”

Functions `gvec_*`, `arena_new`, `arena_free` are fully complete; `arena_alloc` and `main` remain open only for the union block type and the opaque vector artifacts.
