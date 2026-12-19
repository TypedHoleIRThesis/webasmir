Recovery done for `09_binary_tree.stripped`. No claim was refuted (no NOGOODs), so nothing was retracted.

## Struct declared

```c
struct Node {          // size 64, align 8  (calloc(1,64))
  char  name[24];      // offset  0  (strncpy(...,23) / strcmp, NUL-terminated)
  int   count;         // offset 24  (incremented on duplicate match)
  int   word_index;    // offset 28  (index in the 15-word table)
  Node *left;          // offset 32  (strcmp < 0 branch)
  Node *right;         // offset 40  (strcmp > 0 branch)
  Node *parent;        // offset 48  (ancestor walk / successor computation)
  int   subtree_size;  // offset 56  (init 1, bumped along ancestor chain)
};
```

One structure closed the shared aggregate web `?T2` (and the alloc web `?T14 = ptr Node`) across all six functions. Word strings (`?T1`) are `ptr u8`; `strcmp` results `?T9`,`?T13` are `i32`.

## Final function signatures (all checks run: `list_functions`, `list_holes`, `list_nogoods`, `complete` x6)

| fn | signature | status |
|---|---|---|
| `main` (`c1`, @4010b0) | `int main(void)` | 4 holes open |
| `print_tree_indented` (`c2`, @4014e0) | `void print_tree_indented(Node *root, int depth)` | **complete** |
| `print_level_order` (`c3`, @401550) | `void print_level_order(Node *root)` | 1 hole open |
| `print_inorder` (`c4`, @401620) | `void print_inorder(Node *root)` | 1 hole open |
| `free_tree` (`c5`, @4016b0) | `void free_tree(Node *root)` | **complete** |
| `tree_height` (`c6`, @401d90) | `int tree_height(Node *root)` | **complete** |

Other typed holes closed: height/indices `?T15`,`?T17`,`?T3`,`?T5`,`?T20`,`?T21`,`?T25`,`?T33`,`?T47`,`?T45/46/50/53/57/61/65/66/69/72/75/78/79/82/85/87` all `i32` (except `?T25 = u8` boolean and `?T20 = u64` 8-byte loop counter in `print_level_order`).

## Holes intentionally left open (evidence is empty, so no well-founded claim)

- `main`: `?T4`, `?T7` — loop counters initialised 0 and incremented, never loaded/stored or used in any typed context (kind class `⊤`, unknown size); `?T8` — loop-carried φ with only self references (dead/undefined); `?T6` — a single `store[16](stack)=0`, a 16-byte zeroed blob with no field decomposition evidence.
- `print_level_order`: `?T23` — vacuous hole that appears nowhere in the body (kind `⊤`).
- `print_inorder`: `?T35` — same, vacuous hole (kind `⊤`).

No claims were retracted; `list_nogoods` reports none.
