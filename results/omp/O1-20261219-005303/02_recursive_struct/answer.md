All functions except `main` are complete, and no claims were refuted (zero NOGOODs, zero retractions). Final state verified via `view`, `list_holes`, `list_nogoods`, and `complete`.

## Structs declared

```c
struct Node {            // size 96, align 8 — from calloc(1, 96) in make_node
    char  name[32];      // 0:  strncpy(...,31), strcmp (inline name buffer)
    int   kind;          // 32: compared to 1/2/3, selects code
    int   code;          // 36: 420 or 493 depending on kind
    long  weight;        // 40: summed over subtree
    Node *parent;        // 48: ancestor chain used by format_path
    Node *first_child;   // 56: head of child list
    Node *last_child;    // 64: tail of child list
    Node *next_sibling;  // 72: sibling link
    Node **link;         // 80: address of the slot holding this node
    Node *found;         // 88: find_node result
};

struct Stats {           // size 32, align 8 — stack local in main, filled by collect_stats
    int  count1;         // 0
    int  count2;         // 4
    int  count3;         // 8
    long total;          // 16
    int  max_depth;      // 24
};
```

`?T1 = Node`, `?T6 = Stats`; the struct layout resolved the remaining data-web holes (`?T3/?T4/?T7/?T14/?T21`) automatically.

## Final signatures

| fn | signature |
|---|---|
| `append_child` (c1) | `(parent: ptr Node, child: ptr Node) -> ptr Node` |
| `sum_weights` (c2) | `(node: ptr Node) -> i64` |
| `collect_stats` (c3) | `(node: ptr Node, depth: i32, stats: ptr Stats) -> i64` |
| `format_path` (c4) | `(node: ptr Node, buf: ptr i8, size: u64) -> i32` |
| `make_node` (c5) | `(name: ptr i8, kind: i32, weight: i64) -> ptr Node` |
| `find_node` (c6) | `(node: ptr Node, name: ptr i8) -> ptr Node` |
| `print_tree` (c7) | `(node: ptr Node, depth: i32) -> i32` |
| `free_tree` (c8) | `(node: ptr Node) -> void` |
| `main` (c9) | `() -> i32` |

Other typed holes: `?T12=ptr i8`, `?T13=u64`, `?T14=i32`, `?T20=ptr i8`, `?T22=ptr i8`, `?T23=i32`, `?T24=i32`, `?T25=i32`, `?T27=i32`, `?T28=i32`, `?T29=i64`, `?T32/?T33/?T35=u64`, `?T34=i64`, `?T40=i32`, `?T2=ptr ptr Node`.

## Retracted claims

None — every claim was accepted; `list_nogoods` reports none.

## Holes still open (only in `main`)

- `?T36`, `?T37`, `?T38` — orphaned holes (not attached to any visible value) whose layout is `{0: [4,4,⊤]}`; no size or use evidence, so left open.
- `?T39` — the type of `v28`, an opaque live-in value passed as the third vararg to `__printf_chk(1, 0x40209a, v28)` at @401797 after the empty `if (v168->link == null) {}` block; no premises or size evidence, so left open.

`c1` and `c9` were the only functions with holes; `c1` closed after typing `?T2`. Functions c2–c8 report `complete`; `main` remains open only on `?T36–?T39`.
