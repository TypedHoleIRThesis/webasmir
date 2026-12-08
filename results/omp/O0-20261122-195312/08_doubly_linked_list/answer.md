Task complete. 9 of 10 functions are fully closed; one irreducible hole remains.

## Recovered struct

```c
struct DListY {            // size 88, align 8, used by every function
    struct DListY *next;   // +0    sentinel/forward link (ptr to self initially)
    struct DListY *prev;   // +8    backward link
    int            key;    // +16   lookup key
    char           name[24];// +20  strncpy(...,23) destination
    int            hits;   // +44   per-entry hit counter
    /* +48  size/count: 8-byte counter  -> open as ?T17  */
    unsigned long  capacity; // +56  from list_init's 2nd arg
    unsigned long  lookups;  // +64  ++ on every list_find call
    unsigned long  misses;   // +72  ++ when key not found
    unsigned long  evictions;// +80  ++ when a tail node is evicted
};
```

Evidence: `list_init` memsets 88 bytes, sets +0/+8 to self and stores `capacity` at +56; nodes are `calloc(1,48)` (key at +16, name at +20, hits at +44); +48/+56/+64/+72/+80 are all accessed with 8-byte loads/stores.

## Final signatures

| fn | signature |
|---|---|
| c1 | `void list_init(struct DListY *list, u64 capacity)` |
| c2 | `void list_unlink(struct DListY *node)` |
| c3 | `void list_link_before(struct DListY *at, struct DListY *node)` |
| c4 | `void list_push_front(struct DListY *list, struct DListY *node)` |
| c5 | `struct DListY *list_find(struct DListY *list, i32 key)` |
| c6 | `void list_put(struct DListY *list, i32 key, const char *name)` |
| c7 | `void list_dump(struct DListY *list, const char *title)` |
| c8 | `void list_trim(struct DListY *list, ?T17 count)` |
| c9 | `void list_clear(struct DListY *list)` |
| c10 | `i32 main(void)` |

## Claims retracted (all due to witness contradictions)

- **DList with `48: u64`** (a1/a2) and with `u32` (a3/a4), `i32[2]` (a38/a39), split `i32;i32` (a9/a10), and **padding at 48** (a6/a7) — each hit S-Clash: the +48 web contains both 8-byte accesses (`mov rdx, qword ptr [rax+0x30]` @40138f/4013f3/4013ff/401478) and 4-byte accesses (`mov dword ptr [rbp-0x1c], edx` @4015d4).
- `?T17 = i32/u32` and `?T17 = u64`, and `param 2 of c8 = u64` (a14/a51/a5/a8) — the same 4-vs-8 clash.
- **Final resolution**: declaring the +48 field as the open hole `?T17` (exactly the web it shares) was accepted, allowing `?T1 = DListY` to close everything else.

## Holes still open

- `?T17` — shared between `struct DListY.size` (+48) and `list_trim`'s `count` parameter. The binary genuinely presents both widths: the header counter is manipulated as a qword in `list_put`/`list_clear` and compared to `capacity`, while `list_trim`'s loop counter is a 32-bit value (`subl`, spilled as a dword) that the engine's φ-web merges with the size field. No single scalar type satisfies both, so it is left open rather than guessed.
