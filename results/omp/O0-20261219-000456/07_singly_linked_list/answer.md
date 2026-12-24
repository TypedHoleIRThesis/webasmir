All functions are complete, no holes remain, and there are no active contradictions. Here is the recovery summary.

## Structs declared

```c
struct Node {          // size 56, align 8
    0:  id:     i32          // 4-byte store from node_create arg0; compared in find_by_id
    4:  name:   i8[20]       // strncpy(dst, src, 19) == sizeof-1
    24: dept:   i8[12]       // strncpy(dst, src, 11) == sizeof-1; strcmp target in remove
    36: weight: i32          // 4-byte int store; summed into List.total; sort key in merge
    40: age:    i16          // 2-byte store (signedness not certified by binary)
    48: next:   ptr Node     // next pointer traversed everywhere
}

struct List {          // size 32, align 8
    0:  head:  ptr Node
    8:  tail:  ptr Node
    16: count: u64           // incremented/decremented count, printed as size_t
    24: total: i64           // signed accumulator of node weights
}
```
The allocations confirm the sizes: `calloc(1, 56)` for `Node`, and four 8-byte zero stores for `List`.

## Hole assignments (all from data flow, no NOGOODs)
- `?T7 = Node`, `?T1 = List`
- `?T3, ?T4, ?T15, ?T20, ?T23, ?T24 = ptr i8` (char pointers from `strncpy`/`strcmp`/`printf`/ternaries)
- `?T14 = i32` (compared with node id), `?T16 = i32` (removal count and `printf` arg), `?T18 = i32` (`strcmp` result)
- `type(ret of c13) = i32` (`main` returns 0)
- Declaring `Node` resolved the node-field params (`?T2=i32`, `?T5=i32`, `?T6=i16`) automatically.

## Function names and final signatures
| web | name | signature |
|---|---|---|
| c1 | `list_init` | `(ptr List) -> void` |
| c2 | `node_create` | `(i32, ptr i8, ptr i8, i32, i16) -> ptr Node` |
| c3 | `list_push_back` | `(ptr List, ptr Node) -> void` *(declared arity 3; param 3 `ptr Node`, unused)* |
| c4 | `list_push_front` | `(ptr List, ptr Node) -> void` *(declared arity 3; param 3 `ptr Node`, unused)* |
| c5 | `list_find_by_id` | `(ptr List, i32) -> ptr Node` |
| c6 | `list_remove_by_name` | `(ptr List, ptr i8) -> i32` |
| c7 | `list_reverse` | `(ptr List) -> void` |
| c8 | `merge_sorted` | `(ptr Node, ptr Node) -> ptr Node` |
| c9 | `merge_sort` | `(ptr Node) -> ptr Node` |
| c10 | `list_sort` | `(ptr List) -> void` |
| c11 | `list_print` | `(ptr List, ptr i8) -> void` |
| c12 | `list_free` | `(ptr List) -> void` |
| c13 | `main` | `() -> i32` |

## Retractions
None — every claim was accepted with no NOGOOD witness.

## Holes still open
None (`list_holes` reports "no open holes"; every function reports "complete").

## Notes / limits of evidence
- The **arity of `list_push_back`/`list_push_front`** is recorded as 3 because `main` explicitly passes the new `Node*` in both the second and third argument registers; the callee body never reads the third. The views still print only the used parameters.
- Field **signedness** is not certified by the binary. `id`, `weight`, `count`, `total` have signedness clues from use (signed compare/accumulation), while `age` at offset 40 is only stored, never read, so `i16` is a convention-based choice; `name`/`dept`/`age` field names and all function names are likewise inferred from behavior, not from binary data.
