Work complete. Here is the final state.

## Structs declared (all binary-certified sizes/layouts)

```
struct Item {           size 48
  0:  key   : i32       // record key, read as 4 bytes at 0
  4:  name  : u8[44]    // node+12 (item+4) is printed with %s
}
struct Node {           size 80   (calloc(1,80))
  0:  key    : i32      // BST key
  8:  data   : Item     // 48-byte record copy (6 qword moves)
  56: height : u8       // stored/loaded as one byte
  64: left   : ptr Node
  72: right  : ptr Node
}
struct Tree {           size 32   (memset 32 on stack in main)
  0:  root   : ptr Node
  8:  count  : u64      // +1 per new node, -1 per free, 8-byte access
  16: ll_rot : i32
  20: rr_rot : i32
  24: lr_rot : i32
  28: rl_rot : i32
}
```
`?T1 = Node`, `?T28 = Tree`, `?T37 = Item`, `?T36 = i32` (key) closed the whole data web. The global array at `0x402140` is `Item[11]` (stride 48, insert loop 0..10).

## Function signatures (final)

| # | name | signature |
|---|------|-----------|
| c1 | `get_height` | `(node: ptr Node) -> ?T2` |
| c2 | `max_height` | `(a: ?T2, b: ?T2) -> ?T4` |
| c3 | `update_height` | `(node: ptr Node) -> void` |
| c4 | `balance_factor` | `(node: ptr Node) -> i32` |
| c5 | `rotate` | `(node: ptr Node, dir: i32) -> ptr Node` |
| c6 | `rebalance` | `(tree: ptr Tree, node: ptr Node) -> ptr Node` |
| c7 | `create_node` | `(key: i32, item: ptr Item) -> ptr Node` |
| c8 | `insert_node` | `(tree: ptr Tree, node: ptr Node, key: i32, item: ptr Item) -> ptr Node` |
| c9 | `tree_insert` | `(tree: ptr Tree, item: ptr Item) -> void` |
| c10 | `find_min` | `(node: ptr Node) -> ptr Node` |
| c11 | `delete_node` | `(tree: ptr Tree, node: ptr Node, key: i32) -> ptr Node` |
| c12 | `tree_delete` | `(tree: ptr Tree, key: i32) -> void` |
| c13 | `tree_search` | `(node: ptr Node, key: i32) -> ptr Node` |
| c14 | `print_tree` | `(node: ptr Node, depth: i32) -> void` |
| c15 | `check_balanced` | `(node: ptr Node) -> i32` |
| c16 | `free_tree` | `(node: ptr Node) -> void` |
| c17 | `main` | `() -> i32` |

Other scalar holes closed: `?T7=i32` (balance), `?T8=i32` (rotation dir), `?T29/?T33=i32`, `?T38..40/?T42..44/?T67..69=u64` (payload copies), `?T45/?T57=i32`, `?T71=i32`, `?T72=i32`, `?T73/?T74=u64`, `?T77=i32` (bool), `?T78=i32`, `?T91/?T92=ptr u8` (name string), `?T3/?T9/?T56/?T70=u8` (unused allocas), `?T84=u64`, `?T87..90=i32` (anonymous 8/4-byte vararg scalars in main).

## Claims retracted
- `a7 ?T2=i32`, `a9 ?T2=u8`, `a116 ?T4=u64`, `a8 ?T4=i32` — S-Clash witnesses: the height is read/stored as **1 byte** (`movzx byte ptr [rax+0x38]`, `mov byte ptr [rax+0x38], dl`) yet participates in **4/8-byte** arithmetic/return (`ret`, `u64` widening). No single width satisfies both.
- `a65,a67,a69,a71,a72,a73,a75,a78,a79,a81,a83,a85` — parameter-name claims that landed on the wrong argument: parameter indices are **1-based** (param N = argument N−1). Re-claimed with correct indices.

## Holes left open (well-founded reason)
- `?T2` (`get_height` ret/param, `update_height`, `balance_factor` operand, `max_height` params) and `?T4` (`max_height` ret): the engine's strict size rule cannot express the C integer promotion of the 8-bit height field, so any width (u8/i32/u64) contradicts one of the 1-byte vs 4/8-byte access witnesses. Semantically the height is `unsigned char`; left open rather than asserting an unsupported type.

**Completion:** 13 of 17 functions report `complete`; `get_height`, `max_height`, `update_height`, `balance_factor` are blocked only by the unsatisfiable `?T2`/`?T4`. No active NOGOODs remain.
