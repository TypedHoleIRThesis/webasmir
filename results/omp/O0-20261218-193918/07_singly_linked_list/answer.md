All 13 functions are now **complete** with **no open holes** and **no retractions**. Here is the final state.

## Structs declared

```c
struct Node {              // size 56, align 8   (the ?T9 data web)
  0:  id:     i32
  4:  name:   i8[20]       // strncpy(..., 19)
  24: dept:   i8[12]       // strncpy(..., 11)
  36: score:  i32          // summed into List.total
  40: extra:  u16          // store[2]
  48: next:   ptr Node     // null-terminated next link
};

struct List {              // size 32, align 8   (the ?T1 data web)
  0:  head:  ptr Node
  8:  tail:  ptr Node
  16: count: u64
  24: total: i64
};
```

`?T9 = Node` closed the node web shared by all 13 functions; `?T1 = List` closed the list-header web.

## Final function signatures

| # | Name | Signature |
|---|------|-----------|
| c1 | `init_list` | `(ptr List) -> void` |
| c2 | `create_node` | `(i32, ptr i8, ptr i8, i32, u16) -> ptr Node` |
| c3 | `push_back` | `(ptr List, ptr Node) -> void` |
| c4 | `push_front` | `(ptr List, ptr Node) -> void` |
| c5 | `find_by_id` | `(ptr List, i32) -> ptr Node` |
| c6 | `remove_by_dept` | `(ptr List, ptr i8) -> i32` |
| c7 | `reverse_list` | `(ptr List) -> void` |
| c8 | `merge_sorted` | `(ptr Node, ptr Node) -> ptr Node` |
| c9 | `merge_sort` | `(ptr Node) -> ptr Node` |
| c10 | `sort_list` | `(ptr List) -> void` |
| c11 | `print_list` | `(ptr List, ptr i8) -> void` |
| c12 | `free_list` | `(ptr List) -> void` |
| c13 | `main` | `() -> i32` |

## Other holes closed
- `?T4, ?T5, ?T19, ?T26` = `ptr i8` (string arguments: `strncpy`/`strcmp`/printf label sources).
- `?T18, ?T21, ?T23` = `i32` (id comparison, removed-node count returned by `remove_by_dept`, `strcmp` result).
- `?T30, ?T31` = `ptr i8` (either rodata empty string or `&node->name`).
- `?T2, ?T8, ?T12, ?T16, ?T20, ?T25, ?T27` = `void`: these are the pointee of the frame-base pointer `&stack[0]` materialized at function entry (why confirmed: `@… push rbp: used as an address`), never loaded or stored through. With an entirely unconstrained hole kind `[?,?,⊤]`, `void` was the least-committed mapping (no artificial size/align/class asserted).

## Retractions / rejections
- **Retracted claims: none** (no NOGOODs were ever produced).
- One claim call was *rejected* (not recorded): `?T34 = i32` returned `unknown hole ?T34`; replaced by `type(ret of c13) = i32`, which closed it.

## Holes still open
- **None** — `list_holes` reports `no open holes`, and `complete` returned `complete` for all 13 functions.

Note on signedness/names: the binary does not certify signedness or identifiers, so those are inferred from usage (`count`/`total` chosen as `u64`/`i64`, node strings as `i8[]`, etc.); the layouts and sizes are all binary-certified.
