All work is done through the engine; here is the final report.

## Structures declared

**`Node` (size 80, align 8)** — the AVL node
```
0:  key    i32
8:  d0     u64   ┐
16: d1     u64   │ 48-byte payload copied verbatim
24: d2     u64   │ from a Record (c7/c8/c11)
32: d3     u64   │
40: d4     u64   │
48: d5     u64   ┘
56: height i8        (1-byte store/load; c1/c3/c14)
64: left   ptr Node  (c3/c4/c10/c11/c13/c14/c15/c16)
72: right  ptr Node
```
Evidence: `calloc(1,80)` in c7, `d5` at +48 read as 8 bytes, 1-byte height at +56, self-recursive child pointers at +64/+72.

**`Tree` (size 32, align 8)** — the tree wrapper
```
0:  root   ptr Node
8:  count  u64
16: ll_rot i32   20: rr_rot i32
24: lr_rot i32   28: rl_rot i32
```
Evidence: `memset(&tree,0,32)` in main; c8/c11 bump count by ±1; c6 increments exactly one of +16/+20/+24/+28 for LL/RR/LR/RL; main prints all four.

**`Record` (size 48, align 8)** — the 48-byte input row
```
0:  key i32
8:  v8  u64 , 16: v16 u64 , 24: v24 u64 , 32: v32 u64 , 40: v40 u64
```
Evidence: main strides the table at `0x402140` by 48; c7/c8/c11 copy six 8-byte chunks from +0..+40; c9 reads the 4-byte key at +0.

## Final function signatures

| fn | signature | status |
|---|---|---|
| get_height | `?T2 get_height(Node *a0)` | open `?T2` |
| max_height | `?T4 max_height(?T2, ?T2)` | open `?T2,?T3,?T4` |
| update_height | `void update_height(Node *a0)` | open `?T2` |
| balance_factor | `i32 balance_factor(Node *a0)` | open `?T2` |
| rotate | `Node *rotate(Node *a0, i32 side)` | **complete** |
| rebalance | `Node *rebalance(Tree *tree, Node *node)` | **complete** |
| create_node | `Node *create_node(i32 key, Record *rec)` | **complete** |
| insert_node | `Node *insert_node(Tree*, Node*, i32 key, Record *rec)` | **complete** |
| tree_insert | `void tree_insert(Tree *tree, Record *rec)` | open `?T56` |
| min_node | `Node *min_node(Node*)` | **complete** |
| delete_node | `Node *delete_node(Tree *tree, Node*, i32 key)` | **complete** |
| tree_delete | `void tree_delete(Tree *tree, i32 key)` | open `?T70` |
| tree_search | `Node *tree_search(Node*, i32 key)` | **complete** |
| print_tree | `void print_tree(Node*, i32 depth)` | **complete** |
| is_avl | `i32 is_avl(Node*)` | **complete** |
| free_tree | `void free_tree(Node*)` | **complete** |
| main | `i32 main()` | **complete** |

11 of 17 functions are complete.

## Claims retracted (and why)

- **a8** `?T7=i32` — retracted accidentally, immediately re-claimed as **a11** (valid, no NOGOOD).
- **a9** `?T2=i8` — NOGOOD: same web is used at 1, 4 and 8 bytes (`movzx` 8→64 at 401189, 32-bit `Sub` at 40123e, 1-byte ABI live-ins).
- **a10** `?T2=i32` — NOGOOD: clashes with the 1-byte ABI live-in and the 8-byte widening.
- **a32** `?T4=i64` — NOGOOD: max's result also flows into the 1-byte `Node.height` store at 4011f8.
- **a42** `?T4=u8` — NOGOOD: witness `movzx edx,[rbp-8]; movzx eax,[rbp-4]` shows byte params, but the engine counts the widening as an 8-byte access.

## Holes still open (deliberately)

- **`?T2` (kind 1/4/8, in get_height/update_height/balance_factor/max_height)** and **`?T4` (kind 1/8, max_height)** — these genuinely span 1-, 4- and 8-byte uses: the height is a byte field, but it is promoted to 32 bits in arithmetic and cast to 64 bits when loaded (`(u64)a0->height`). No single scalar satisfies 1/4/8, so any claim is contradicted; I left them open rather than assert an unsupported type. The witnesses (`movzx byte ptr [rbp-8]/[rbp-4]` for max's parameters, `mov byte ptr [rax+0x38]` for the height store) indicate the source-level type is a byte (zero-extended, so likely `unsigned char`), but the engine's promotion model makes a well-founded claim impossible.
- **`?T3` (max_height), `?T56` (tree_insert), `?T70` (tree_delete)** — dead `&stack[0]` frame-base/spill placeholders with no accesses anywhere; nothing in the binary supports a pointee type. (The analogous slot in `rotate`, `?T9`, *was* typed as `ptr Node` because there the slot is the actual spill of the rotated child pointer `v52`.)
