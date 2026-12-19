Done. All 17 functions were analyzed; 12 are complete, and the 5 that share the height web `?T2` remain open on that one hole (no well-founded scalar type exists for it).

## Structs declared
```c
struct Record { 0: key: i32; 4: name: i8[44] } size 48
struct Node   { 0: key: i32; 8: rec: Record; 56: height: ?T2;
                64: left: ptr Node; 72: right: ptr Node } size 80
struct Tree   { 0: root: ptr Node; 8: size: u64;
                16: ll: i32; 20: rr: i32; 24: lr: i32; 28: rl: i32 } size 32
```
- `Record` from the 48-byte stride of the static input array at `0x402140`, key compare at `+0`, full 48-byte copies, and printf `%s` of the payload at `+4`.
- `Node` from `calloc(1,80)` (c7), key at `+0`, `Record` copy at `+8`, byte height at `+56`, child pointers at `+64`/`+72`.
- `Tree` from `memset(...,32)` and the tree-size/rotation-counter fields.
- Attached `?T33 = Record`, `?T1 = Node`, `?T24 = Tree`.
- Also typed all 4-byte integer holes (`?T4/5/25/29/41/52/65/66/71/72 = i32`, `?T84 = ptr i8`, `?T85 = ptr i8`, `?T78 = u64`, `?T80..83 = i32`) and the 8-byte opaque word-copy holes (`?T34/35/36/38/39/40/62/63/64/67/68 = u64`), plus `type(ret of c17) = i32`.

## Final signatures
| fn | final signature | status |
|---|---|---|
| c1 `get_height` | `(node: ptr Node) -> ?T2` | open `?T2` |
| c2 `max_height` | `(a: ?T2, b: ?T2) -> ?T2` | open `?T2` |
| c3 `update_height` | `(node: ptr Node) -> void` | open `?T2` |
| c4 `balance_factor` | `(node: ptr Node) -> i32` | open `?T2` |
| c5 `rotate` | `(node: ptr Node, dir: i32) -> ptr Node` | complete |
| c6 `rebalance` | `(tree: ptr Tree, node: ptr Node) -> ptr Node` | complete |
| c7 `create_node` | `(key: i32, rec: ptr Record) -> ptr Node` | complete |
| c8 `insert_node` | `(tree: ptr Tree, node: ptr Node, key: i32, rec: ptr Record) -> ptr Node` | complete |
| c9 `tree_insert` | `(tree: ptr Tree, rec: ptr Record) -> void` | complete |
| c10 `min_node` | `(node: ptr Node) -> ptr Node` | complete |
| c11 `delete_node` | `(tree: ptr Tree, node: ptr Node, key: i32) -> ptr Node` | complete |
| c12 `tree_delete` | `(tree: ptr Tree, key: i32) -> void` | complete |
| c13 `tree_find` | `(node: ptr Node, key: i32) -> ptr Node` | complete |
| c14 `print_tree` | `(node: ptr Node, depth: i32) -> void` | open `?T2` |
| c15 `is_balanced` | `(node: ptr Node) -> i32` | complete |
| c16 `free_tree` | `(node: ptr Node) -> void` | complete |
| c17 `main` | `() -> i32` | complete |

## Retracted claims and why
- **a3 / a4, a5 / a6** (`Node.height: u8` / `i32`, `?T1 = Node`): NOGOOD n1/n2 — the binary uses +56 both as a 1-byte access (`movzx`/`mov byte`) and in 32-bit arithmetic (`40123e ret`), so neither `u8` nor `i32` satisfies the web.
- **a7** (`?T2 = u8`) and **a39** (`type(ret of c1) = i32`): NOGOOD n3/n4 — same width contradiction (1-byte field vs 4-byte promoted sub/return).
- **a23, a27** (`?T78 = u64`, `?T80 = i32` probes): retracted during probing because the partial claims temporarily detached the `Tree` local view; re-recorded as part of the complete scalar set (a41/a42 etc.).
- **a25** (`?T85 = ptr Record`): wrong probe — it corrupted v11's string-pointer type to `ptr i32`; replaced by `?T85 = ptr i8` (a26).

## Holes still open
- `?T2 :: [1/4,1/4,int]` in c1, c2, c3, c4, c14: one web spans the byte-sized height storage (`movzx`/`mov byte [node+0x38]`, 8-bit args to `max_height`) and its 32-bit zero-extended promotion in subtraction/return. No C scalar has both widths, so I left it open rather than assert a contradicted type; `Node.height` is therefore kept as `?T2`.
