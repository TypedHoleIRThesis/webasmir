All functions are complete except `list_remove_tail`, which retains one open hole that the engine itself forces.

## Struct declared

```c
struct Node {              // size 88, align 8
  0:  next:      ptr Node;   // circular next (self for sentinel)
  8:  prev:      ptr Node;   // circular prev
  16: id:        i32;        // key
  20: name:      i8[24];     // 23-byte name via strncpy + NUL
  44: hits:      i32;        // match counter
  48: count:     ?T11;       // size/count, accessed 8 bytes; left as the joined hole
  56: cap:       u64;        // capacity from list_init
  64: lookups:   u64;        // statistics
  72: misses:    u64;
  80: evictions: u64;
}
?T1 = Node
```

Rationale: `list_init` memset's exactly 88 bytes, links 0/8 to itself, and stores the capacity at 56; `list_find`/`list_insert` compare id at 16, copy 23 bytes at 20, increment hits at 44; 64/72/80 are the stats printed in `main` from `&stack[-40/-32/-24]`.

## Final signatures

- `list_init(list: ptr Node, capacity: u64) -> void`
- `unlink_node(node: ptr Node) -> void`
- `append_node(list: ptr Node, node: ptr Node) -> void`
- `push_front(list: ptr Node, node: ptr Node) -> void`
- `list_find(list: ptr Node, key: i32) -> ptr Node`
- `list_insert(list: ptr Node, key: i32, name: ptr i8) -> void`
- `list_dump(list: ptr Node, title: ptr i8) -> void`
- `list_remove_tail(list: ptr Node, n: ?T11) -> void`  ← one open hole
- `list_clear(list: ptr Node) -> void`
- `main() -> i32`

Other resolved holes: `?T7 = i8` (via `param 3 of c6 = ptr i8`), `?T14 = ptr i8` (dump title), the 12 key constants `v141..v152` = `i32`, loop index `v139` = `i32`, the two string literals `v10/v11` = `ptr i8`, `?T30 = i32`, `?T32 = i32` (the 12-key stack array), `?T46/47/48 = u64` (lookups/misses/evictions loads at offsets 64/72/80), `?T50 = i32` (main return), and the dead count variables `v97/v100` = `i32` by convention.

## Retracted claims and why

- **a1** — first struct declaration with `48: count: u64`; replaced because the engine's web `?T11` ties offset 48 to the 4-byte parameter of `list_remove_tail`.
- **a2** `?T1 = Node` (first attempt) — NOGOOD n1: `u64 is [8,8] but the binary accesses 4 bytes`, witness @40159e/@4015d4 (the 4-byte stack store of `n`). Re-claimed successfully after declaring field 48 as the open hole.
- **a29/a31** — NOGOOD n2/n4: the `dead` form found no statement at `@4015e9#0/#1` (it is a synthetic block-entry φ over a `nop`).
- **a30** — NOGOOD n3: `dead @4015df` refused because its value is read by the φ at @4015e9.
- **a32/a33** — draft-submit of the two `delete`s became `dead` claims and hit the same n5/n6 NOGOODs, so retracted.

## Open hole

`list_remove_tail: ?T11 :: [4/8, 4/8, int]`. This single type variable is shared by `Node.count` (offset 48, always 8-byte loads/stores in `list_insert`/`list_clear`/`list_remove_tail`) and `list_remove_tail`'s parameter `n` (4-byte ABI store at @40159e, 32-bit decrement at @4015d4). The lift joins them through the dead φ `v14 = φ(v24, v30)` at @4015e9 (`v24` = `n`, `v30` = 8-byte load of `count`). No concrete type can satisfy both widths, the φ cannot be targeted by `dead`, and draft deletions/replacements did not break the store-level web (`replace`/`delete` were discarded, not submitted). Left open as the honest result.
