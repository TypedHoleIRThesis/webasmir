All 17 functions are complete with no open holes and no active contradictions.

## Structs declared

```c
struct Node {              // size 64 (calloc(1,64) in node_create)
    0:  name:   i8[24];    // strncpy(buf, name, 23), strcmp target
    24: count:  i32;       // occurrence counter, init 1
    28: value:  i32;       // payload int
    32: left:   ptr Node;
    40: right:  ptr Node;
    48: parent: ptr Node;
    56: height: i32;       // init 1, incremented up the parent chain
};

struct NodeStack {         // size 520
    0:   items: ptr Node[64];  // 512-byte pointer array
    512: top:   i32;           // stack top / queue read index
    516: count: i32;           // queue write count
};

struct Tree {              // size 24, zeroed by memset(&local,0,24) in main
    0:  root:  ptr Node;
    8:  count: u64;            // insertion counter (incremented in bst_insert)
    16: steps: u64;            // comparison/step counter (incremented in insert/find)
};
```

Hole bindings: `?T2, ?T7, ?T17 = Node`; `?T1, ?T11 = NodeStack`. Scalar holes: `?T3, ?T12, ?T16, ?T22, ?T28, ?T31, ?T33, ?T24, ?T30, ?T35, ?T37 = i32`; `?T21, ?T29 = ptr i8`; `?T36, ?T38 = u8`; `?T40, ?T41 = u64`; `type(ret of c17) = i32` (`?T42`).

## Final signatures

| id | name | signature |
|---|---|---|
| c1 | `stack_push` | `(ptr NodeStack s, ptr Node node) -> void` |
| c2 | `stack_pop` | `(ptr NodeStack s) -> ptr Node` |
| c3 | `stack_empty` | `(ptr NodeStack s) -> u8` |
| c4 | `queue_push` | `(ptr NodeStack q, ptr Node node) -> void` |
| c5 | `queue_pop` | `(ptr NodeStack q) -> ptr Node` |
| c6 | `queue_empty` | `(ptr NodeStack q) -> u8` |
| c7 | `node_create` | `(ptr i8 name, i32 value) -> ptr Node` |
| c8 | `bst_insert` | `(ptr Tree tree, ptr i8 name, i32 value) -> void`¹ |
| c9 | `bst_find` | `(ptr Tree tree, ptr i8 name) -> ptr Node`¹ |
| c10 | `bst_min` | `(ptr Node node) -> ptr Node` |
| c11 | `bst_successor` | `(ptr Node node) -> ptr Node` |
| c12 | `bst_height` | `(ptr Node node) -> i32` |
| c13 | `bst_print_indented` | `(ptr Node node, i32 depth) -> void` |
| c14 | `traverse_inorder_iterative` | `(ptr Tree tree) -> void`¹ |
| c15 | `traverse_level_order` | `(ptr Tree tree) -> void`¹ |
| c16 | `bst_free` | `(ptr Node node) -> void` |
| c17 | `main` | `() -> i32` |

¹ The `ptr Tree` claims (a27–a30) were recorded, but the engine kept rendering these parameters with the structurally-equivalent web type `ptr#d2 ptr#d2 Node` (offset-0 root pointer plus 8-byte counters at +8/+16). The `Tree` declaration itself was accepted.

## Retractions

None. No NOGOOD was returned by any claim.

## Holes still open

None (`list_holes` reports "no open holes"). Two holes were resolved by convention rather than size evidence: `?T35` (c14 `v81`) and `?T37` (c15 `v100`/`v101`) are unused locals initialized to 0, claimed as `i32`. All other signedness/name choices are unverifiable source conventions but consistent with observed uses (counters, indices, `strcmp` int results, `u8` booleans, `u64` counters).
