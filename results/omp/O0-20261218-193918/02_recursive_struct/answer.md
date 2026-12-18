Done — all nine functions report `complete`, and `list_holes` shows no open holes.

## Structs declared

```c
struct Node {
    0:  name: i8[32];          // text name, strncpy 31 bytes; printed as %s
    32: kind: i32;             // 1/2/3, drives printing and stats buckets
    36: score: i32;            // 493 if kind==2 else 420
    40: weight: i64;           // accumulated by subtree_weight / collect_stats
    48: parent: ptr Node;      // set in add_child, walked by build_path
    56: first_child: ptr Node; // head of child list
    64: last_child: ptr Node;  // tail of child list
    72: next_sibling: ptr Node;// sibling chain
    80: prev_link: ptr NodeRef;// pointer to the cell that points at this node
    88: link: ptr Node;        // "see also" reference (found target node)
} size 96;                     // calloc(1, 96)

struct NodeRef { 0: slot: ptr Node } size 8;  // the Node* cell prev_link points into

struct Stats {
    0:  count_kind1: i32;
    4:  count_kind2: i32;
    8:  count_kind3: i32;
    16: total_weight: i64;
    24: max_depth: i32;
} size 32;                     // memset 32 in main, filled by collect_stats
```

## Final signatures

| # | Name | Signature |
|---|------|-----------|
| c1 | `node_create` | `(name: ptr i8, kind: i32, weight: i64) -> ptr Node` |
| c2 | `add_child` | `(parent: ptr Node, child: ptr Node) -> ptr Node` |
| c3 | `subtree_weight` | `(node: ptr Node) -> i64` |
| c4 | `collect_stats` | `(node: ptr Node, depth: i32, stats: ptr Stats) -> void` |
| c5 | `find_by_name` | `(node: ptr Node, name: ptr i8) -> ptr Node` |
| c6 | `build_path` | `(node: ptr Node, buf: ptr i8, size: i64) -> i32` |
| c7 | `print_tree` | `(node: ptr Node, depth: i32) -> void` |
| c8 | `free_tree` | `(node: ptr Node) -> void` |
| c9 | `main` | `() -> i32` |

## Retractions
None — every claim was accepted; no NOGOODs occurred.

## Notes / residual oddities (outside hole typing)
- Call sites in `main` show one more operand than the callee's parameter count for `add_child`/`build_path`/`print_tree` (e.g. `add_child(v265, v45, v45)`), and `build_path`'s `buf` renders as a layered pointer web. Both are display-level artifacts of the lifted IR; the typed bodies agree (`child`/`buf`/`node` semantics), and no arity claim was made since the callees never read an extra argument.
- Signedness of `kind`, `score`, counts, `depth` is `i32`; `weight`/`size` are `i64`. Numeric signedness isn't certifiable from the binary, these follow the observed 4/8-byte comparisons and additions.
- The `?T4/?T7/?T9/?T17/?T21` holes were the `push rbp` slots (`&stack[0]` at each prologue), typed `u64` as 8-byte saved-frame-pointer cells.
