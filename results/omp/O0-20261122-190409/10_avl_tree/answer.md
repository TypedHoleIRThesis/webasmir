All functions that can be finished are finished. Final state:

## Structs declared
```c
struct Record {            // 48-byte table entries at 0x402140 (stride 48)
    int   key;             // +0   (c9 reads it as the BST key)
    char  name[44];        // +4   (node+12 is printed as a %s string)
};                         // size 48

struct Node {              // calloc(1,80) in node_create
    int   key;             // +0   compared/stored as 4 bytes
    u8    pad[4];          // +4
    Record rec;            // +8   48 bytes copied verbatim (c7/c8/c11)
    u8    height;          // +56  store[1]/load[1]
    Node *left;            // +64  leftmost walk / descent
    Node *right;           // +72
};                         // size 80, align 8

struct Tree {              // memset(..,0,32) in main
    Node *root;            // +0
    u64   count;           // +8   ++/-- on insert/delete
    i32   ll_rot;          // +16  rebalance case counters
    i32   rr_rot;          // +20
    i32   lr_rot;          // +24
    i32   rl_rot;          // +28
};                         // size 32
```
Also `?T1 = Node`, `?T28 = Tree`, `?T37 = Record`, `?T36 = i32` (key), `?T7 = i32` (balance factor), `?T77 = i32` (boolean), and all u64 record/height chunks (`?T38-40,42-44,67-69,73-74`), `?T45/?T57 = u32` (bool indices), stack-temp holes `?T3/9/56/70 = u8`.

## Final signatures (13 complete)
| fn | name | signature |
|---|---|---|
| c1 | node_height | `(Node*) -> ?T2` (open) |
| c2 | height_max | `(?T2, ?T2) -> u64` (open) |
| c3 | node_update_height | `(Node*) -> void` (open) |
| c4 | balance_factor | `(Node*) -> i32` (open) |
| c5 | rotate | `(Node*, i32) -> Node*` |
| c6 | rebalance | `(Tree*, Node*) -> Node*` |
| c7 | node_create | `(i32, Record*) -> Node*` |
| c8 | tree_insert_rec | `(Tree*, Node*, i32, Record*) -> Node*` |
| c9 | tree_insert | `(Tree*, Record*) -> void` |
| c10 | subtree_min | `(Node*) -> Node*` |
| c11 | tree_delete_rec | `(Tree*, Node*, i32) -> Node*` |
| c12 | tree_delete | `(Tree*, i32) -> void` |
| c13 | tree_find | `(Node*, i32) -> Node*` |
| c14 | tree_traverse | `(Node*, i32) -> void` |
| c15 | tree_is_balanced | `(Node*) -> i32` |
| c16 | tree_free | `(Node*) -> void` |
| c17 | main | `() -> i32` |

## Retracted claims
- **a13 (`?T2 = u64`)** — NOGOOD: height stored/compared as 1 byte.
- **a16 (`?T2 = u8`)** — NOGOOD: same web used as 32-bit subtraction operand and zero-extended into rax.
- **a44/a45 (struct Height, `?T2 = Height`)** — NOGOOD: binary uses it as int, not agg.
- **a46/a47 (`?T2 = i32`)** — NOGOOD: clashes with the 1-byte height field and the 8-byte movzx.
- **a94 (`type(ret of c1) = u8`)** — same clash, position-level typing doesn't separate the shared web.

## Open holes
Only **`?T2`** (node_height return / height_max params / height temporaries). The binary genuinely touches this one value at three widths — 1-byte field access at `[node+56]` (`mov [rax+0x38], dl` / `movzx ... byte ptr`), 32-bit subtraction (`sub` operand at `40123e`), and an 8-byte `movzx` widening into `rax` (`401189`). No scalar type in {i8,u8,i16,u16,i32,u32,i64,u64} satisfies all three (each candidate is refuted by a different witness), so the hole is left open rather than guessed.
