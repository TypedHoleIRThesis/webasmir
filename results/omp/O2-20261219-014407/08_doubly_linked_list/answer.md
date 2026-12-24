## Recovered types

### Struct declared
```c
struct Node {              // size 80, align 8
    0:  prev:    ptr Node; // circular doubly-linked list links
    8:  next:    ptr Node;
    16: id:      i32;      // node id (store[4], compared to lookup id, printed %d)
    20: name:    i8[24];   // strncpy(..., 23) at +20, printed as %s at +20
    44: count:   i32;      // load[4,int]/increment at +44
    64: lookups: u64;      // sentinel counters, incremented in list_find
    72: misses:  u64;
}
```
`?T11 = Node`. The single aggregate web `#d3` covers both the 48-byte heap nodes (`calloc(1,48)`) and the 80-byte stack sentinel (`&stack[-136]`, accessed at +64/+72); the engine's kind is `[>=80, 8, agg]`, so the declared type has size 80 with 48..63 untouched through that web. The separate 16-byte zero store at `&stack[-88]` was typed `?T7 = u64[2]`.

### Other type claims (all accepted, no NOGOODs)
- `?T1 = i32` (id / element type), `?T10 = i32`, `?T16 = i32`, `?T12 = i32`, `?T8 = i32`, `?T22 = i32` (loop constants/counters)
- `?T3 = i32` (the `ptr#d1` walk from `&stack[-180]` to `&stack[-136]`, stride 4)
- `?T2/?T4/?T5/?T6/?T9 = i64` (the 8-byte immediates `0x200000003`, `0x100000004`, `0x300000005`, `0x200000006`, `0x700000002`)
- `?T23 = u64`, `?T24 = u64`, `?T25 = u64` (the two 8-byte sentinel counter loads at `&stack[-72]`/`&stack[-64]`)
- `?T18 = i8[24]` (the `&stack[-216]` buffer: `__snprintf_chk(...,24,...)` destination, `strncpy(...,23)` source)
- `?T7 = u64[2]` (the 16-byte zero store block at `&stack[-88]`)
- `?T20 = ptr i8`, `?T21 = ptr i8` ("yes/no" .rodata strings), `?T31 = ptr i8` (`title` string literal), `?T32 = i32`, `?T34 = i32` (print traversal counters)
- `type(ret of c1) = i32`

### Final function signatures
- `main` (`c1`, `sub_4010a0`): `main() -> i32` — **not complete**: 3 unsupported holes left open.
- `list_find` (`c2`, `sub_4014d0`): `list_find(list: ptr Node, id: i32) -> ptr Node` — **complete**.
- `list_print` (`c3`, `sub_401540`): `list_print(list: ptr Node, title: ptr i8) -> void` — **complete**.

Param/value names added: `list`, `id`, `title`; functions named `main`, `list_find`, `list_print`.

### Retracted claims
- **a16 `?T24 = Node`** — `?T24` is the type of the object at `&stack[-72]` for the 8-byte load (`lookups`). Binding it to `Node` made that load resolve to `Node.prev` (`ptr Node`), contradicting its u64 counter use; replaced by a17 `?T24 = u64`.
- **a25 `?T18 = u64`** — `?T18` is the stack slot at `&stack[-216]`, the 24-byte `snprintf` buffer copied with `strncpy(...,23)`; replaced by a26 `?T18 = i8[24]`.
- **a27 `?T13 = u64`** — speculative typing of the unused zero constant `v349`; withdrawn for consistency with the evidence rule.

### Holes still open
- `main`: `?T13`, `?T14`, `?T15` — the three bare zero constants `v349 = 0` (@40113f), `v350 = 0` (@401144), `v351 = 0` (@401149). Their hole kind is unconstrained `[?,?,⊤]`, they have no uses or layout constraints in the lifted view, and the binary gives no width/type evidence; left open rather than guessed.

### Verification run after last edit
- `view(main/list_find/list_print)`, `list_holes`, `list_functions`, `list_nogoods(active_only=true)` → no active nogoods; only `main` has 3 open holes.
- `complete(list_find)` → complete; `complete(list_print)` → complete; `complete(main)` → not complete, 3 open holes (`?T13; ?T14; ?T15`).
