All nine functions are complete, no holes open, no active contradictions.

## Structs declared

```c
struct Node {            // size 96, align 8 — allocated by calloc(1,96)
  0:  name       u8[32]; // strncpy(v, src, 31)
  32: kind       i32;    // 1/2/3, dispatched in collect_stats/print_tree
  36: code       i32;    // 493 if kind==2 else 420
  40: value      i64;    // summed by subtree_sum / collect_stats
  48: parent     ptr Node;
  56: first_child ptr Node;
  64: last_child  ptr Node;
  72: next_sibling ptr Node;
  80: link       ptr Link;  // back-link: address of the pointer slot that points here
  88: ref        ptr Node;  // extra node reference printed by print_tree
};

struct Link  { 0: target ptr Node } size 8;   // pointee of Node.link
struct Stats { 0: n1 i32; 4: n2 i32; 8: n3 i32; 16: total i64; 24: max_depth i32 } size 32;
```

## Final signatures

| fn | signature | evidence |
|---|---|---|
| `new_node` (c1) | `Node *new_node(ptr u8 name, i32 kind, i64 value)` | calloc(1,96), strncpy 31, stores kind/value/code |
| `add_child` (c2) | `Node *add_child(Node *parent, Node *child)` | sets child->parent, appends to last_child/next_sibling, sets link |
| `subtree_sum` (c3) | `i64 subtree_sum(Node *node)` | node->value + recursive sum over children |
| `collect_stats` (c4) | `void collect_stats(Node *node, i32 depth, Stats *stats)` | kind counters, total += value, max_depth |
| `find_node` (c5) | `Node *find_node(Node *node, ptr u8 name)` | strcmp + DFS over children |
| `format_path` (c6) | `i32 format_path(Node *node, ptr u8 buf, u64 size)` | snprintf up the parent chain, returns int |
| `print_tree` (c7) | `void print_tree(Node *node, i32 depth)` | indentation, kind marker, name/code/ref/sum, recurse |
| `free_tree` (c8) | `void free_tree(Node *node)` | post-order free |
| `main` (c9) | `i32 main(void)` | builds/prints tree, returns 0 |

## Retracted claims
- **a8 `?T16 = u8`** → NOGOOD (S-Clash): `?T16` is the 8-byte pointer value itself, not its element; replaced by **`?T16 = ptr u8`**.
- **a20–a23 `?T36..?T39 = i32/i64`**: closed the stale offset-view holes but discarded the inferable `Stats` typing of the 32-byte stack buffer; re-claimed so that `?T36 = Stats` (the object at &stack[-104]) and `?T37/?T39 = i32`, `?T38 = i64` (the field values at &stack[-100]/&stack[-80]/&stack[-88]).
- **a25 `?T36 = I32Box`** and **a24** box declaration: superseded by the Stats identification.
- **a35–a37 `arity c2 = 3`, `arity c7 = 3`, `arity c6 = 4`**: call sites show an extra value, but the decompiled signatures stay 2/2/3 params and the bodies never read rdx/rcx — the extra values are stale registers at -O0, so arity stands at 2/2/3.

## Holes still open
None. Two cosmetic notes: the unused frame-pointer slots in c1/c2/c3/c5/c6 are typed as byte pointers (only pointer width is certified), and in `main` the five stats prints render as raw `load[4,/8,?](&stack[-104]±k)` because the four offset-view holes were typed individually rather than as one object; the `Stats` layout itself stays declared and fully used in `collect_stats`.
