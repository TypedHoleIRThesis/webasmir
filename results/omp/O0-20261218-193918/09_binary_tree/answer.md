## Recovery complete

Checks after the last edit: `complete` returned `complete` for all 17 functions; `list_holes` reports **no open holes**; `list_nogoods(active_only)` reports **none** active.

### Structs declared

```c
struct Node {            // size 64
    0  : name    char[24];   // strncpy(...,23) + calloc zeroing
    24 : count   i32;
    28 : weight  i32;
    32 : left    ptr Node;
    40 : right   ptr Node;
    48 : parent  ptr Node;
    56 : subtree i32;
};

struct Stack {           // size 516
    0   : items ptr Node[64];  // indexed by (top * 8), top <= 63
    512 : top   i32;
};

struct Queue {           // size 520
    0   : items ptr Node[64];
    512 : head  i32;           // dequeue index
    516 : tail  i32;           // enqueue index
};
```

### Type/signedness claims (summary)
- `?T2 = ?T7 = ?T18 = Node`
- `?T1 = Stack`, `?T12 = Queue`
- integer temporaries: `?T3, ?T13, ?T17, ?T24, ?T27, ?T31, ?T33, ?T34, ?T35, ?T38, ?T41, ?T39, ?T42 = i32`
- strings: `?T23, ?T32 = ptr i8`
- 64-bit header counters: `?T44, ?T45 = u64`
- `type(ret of main) = i32`
- frame-slot pointees `?T11, ?T22, ?T25, ?T37, ?T40 = u64` (the `&stack[0]` base address created by the prologue `push rbp`, holding the saved caller frame pointer)

### Final function signatures

| # | name | signature |
|---|------|-----------|
| c1 | `stack_push` | `void (Stack *stack, Node *node)` |
| c2 | `stack_pop` | `Node *(Stack *stack)` |
| c3 | `stack_empty` | `i32 (Stack *stack)` |
| c4 | `queue_push` | `void (Queue *queue, Node *node)` |
| c5 | `queue_pop` | `Node *(Queue *queue)` |
| c6 | `queue_empty` | `i32 (Queue *queue)` |
| c7 | `tree_node_create` | `Node *(ptr i8 name, i32 weight)` |
| c8 | `tree_insert` | `void (tree**, ptr i8 name, i32 weight)` |
| c9 | `tree_search` | `Node *(tree**, ptr i8 key)` |
| c10 | `tree_minimum` | `Node *(Node *node)` |
| c11 | `tree_successor` | `Node *(Node *node)` |
| c12 | `tree_height` | `i32 (Node *node)` |
| c13 | `tree_print_inorder` | `void (Node *node, i32 depth)` |
| c14 | `tree_print_iterative` | `void (tree**)` |
| c15 | `tree_print_levelorder` | `void (tree**)` |
| c16 | `tree_free` | `void (Node *node)` |
| c17 | `main` | `i32 ()` |

Parameter names were also claimed for all functions.

### Retracted claim
- **a31**: `dead @401747 of sub_401735` — NOGOOD (E-Dead): its value is read at `@401751` (`mov dword ptr [rbp - 0x10], eax`). I retracted it and instead marked only `@401751` (the store to an unread stack slot) dead.

### Dead statements hidden (evidence: never read by program logic)
`@401234` (c3), `@4012dd` (c6), `@401374` (c8), `@401678` and `@401698` (c14), `@401735` and `@401751` (c15) — all are unused `&stack[0]` prologue artifacts or the SysV `eax = 0` vector-argument count before variadic `printf`.

### Holes still open
None.
