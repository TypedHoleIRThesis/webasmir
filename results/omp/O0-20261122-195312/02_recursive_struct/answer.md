## Summary

### Structs declared
- **`struct Node`** (size 96) — the recursive tree node, `?T5`:
  `0: name: i8[32]`, `32: kind: i32`, `36: weight: i32`, `40: total: i64`, `48: parent: ptr Node`, `56: first_child: ptr Node`, `64: last_child: ptr Node`, `72: next_sibling: ptr Node`, `80: prev_link: ptr ptr Node` (address of a next-link slot, written as `&a0->first_child` / `&last->next_sibling`), `88: match: ptr Node`.
- **`struct Stats`** (size 32) — the accumulator `?T11`:
  `0: n_kind1: i32`, `4: n_kind2: i32`, `8: n_kind3: i32`, `16: total: i64`, `24: max_depth: i32`.
- **`?T8 = ptr Node`** — pointee of the `prev_link` field.

### Final signatures
| fn | signature |
|---|---|
| `node_create` | `(name: ptr i8, kind: i32, total: i64) -> ptr Node` |
| `node_add_child` | `(parent: ptr Node, child: ptr Node) -> ptr Node` |
| `subtree_sum` | `(node: ptr Node) -> i64` |
| `collect_stats` | `(node: ptr Node, depth: i32, stats: ptr Stats) -> void` |
| `find_by_name` | `(node: ptr Node, name: ptr i8) -> ptr Node` |
| `node_path` | `(node: ptr Node, buf: ptr i8, size: u64) -> i32` |
| `print_tree` | `(node: ptr Node, depth: i32) -> void` |
| `free_tree` | `(node: ptr Node) -> void` |
| `main` | `(void) -> i32` |

Other recovered holes: `?T1 = i8` / `?T19 = i8` (pointee char of `char*` params), `?T16 = ptr i8` (strcmp key), `?T18/?T22 = i32` (strcmp/snprintf results), `?T20 = u64` (size_t), `?T30 = i8` (tree tag char), `?T31/?T36/?T37/?T39 = i32`, `?T38 = i64`, `?T40 = i32` (bool).

### Retractions
- **a6 `?T1 = ptr i8`** → replaced by `?T1 = i8`: `?T1` is the *pointee* of the parameter's pointer web, so `ptr i8` made the parameter `char**`; call sites pass string literals and a 32-byte `char` buffer.
- **a11 `?T19 = ptr i8`** → replaced by `?T19 = i8`: same off-by-one; the corrected type makes `node_path` show the expected `&buf[v90]` pointer arithmetic.

No NOGOODs were ever produced; all claims were consistent with the binary.

### Functions complete
`collect_stats`, `print_tree`, `free_tree`, `main` (4 of 9).

### Holes still open (left deliberately, no source-level evidence)
One per function: `?T4`, `?T7`, `?T9`, `?T17`, `?T21` — each is the value of `&stack[0]` arising from the prologue `push rbp`. The witness is `K-Ptr @<entry> push rbp: used as an address`, i.e. the saved caller frame pointer. Its pointee is never accessed, so no type is certified or inferable; claiming anything would be a guess. These are calling-convention artifacts, not program data, and they block `complete` only for `node_create`, `node_add_child`, `subtree_sum`, `find_by_name`, `node_path`.
