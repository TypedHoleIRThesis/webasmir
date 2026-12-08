All well-founded claims are made; the remaining holes are compiler artifacts with no type evidence (`push rbp` frame addresses and dead initializations), so I leave them open.

## Structs declared

```c
struct Node {                    // size 64, align 8
    0:  name[24] /* char[24] */;
    24: count:  i32;
    28: value:  i32;
    32: left:   Node*;
    40: right:  Node*;
    48: parent: Node*;
    56: height: i32;
};

struct Stack {                   // size 520 (516 content, align 8)
    0:   items: Node*[64];
    512: count: i32;
};

struct Queue {                   // size 520
    0:   items: Node*[64];
    512: head: i32;
    516: tail: i32;
};

struct Tree {                    // size 24 (c17 memsets 24 bytes)
    0:  root:        Node*;
    8:  size:        u64;
    16: traversals:  u64;
};
```

Evidence: `calloc(1,64)` + `strncpy(...,23)` in `node_new`; cap `<=63` pointer-array pushes; `push rbp` provenance for the opaque frame-pointer holes; `memset(&local,0,24)` for `Tree`.

## Function signatures (final)

| fn | name | signature |
|---|---|---|
| c1 | stack_push | `void stack_push(Stack*, Node*)` |
| c2 | stack_pop | `Node* stack_pop(Stack*)` |
| c3 | stack_empty | `u8 stack_empty(Stack*)` |
| c4 | queue_push | `void queue_push(Queue*, Node*)` |
| c5 | queue_pop | `Node* queue_pop(Queue*)` |
| c6 | queue_empty | `u8 queue_empty(Queue*)` |
| c7 | node_new | `Node* node_new(char*, i32)` |
| c8 | tree_insert | `void tree_insert(Tree*, char*, i32)` |
| c9 | tree_find | `Node* tree_find(Tree*, char*)` |
| c10 | tree_min | `Node* tree_min(Node*)` |
| c11 | tree_next | `Node* tree_next(Node*)` |
| c12 | tree_height | `i32 tree_height(Node*)` |
| c13 | tree_print_inorder | `void tree_print_inorder(Node*, i32)` |
| c14 | tree_dfs_print | `void tree_dfs_print(Tree*)` |
| c15 | tree_bfs_print | `void tree_bfs_print(Tree*)` |
| c16 | tree_free | `void tree_free(Node*)` |
| c17 | main | `i32 main(void)` |

Holes resolved: `?T2/?T7/?T18 = Node`, `?T12 = Queue`, `?T1 = Stack`, `?T23/?T32 = ptr i8`, `?T24/?T27/?T33/?T34/?T35 = i32`, `?T39/?T42 = u8`, `?T44/?T45 = u64`, `?T46` via `ret = i32`.

## Retractions
- **a5 `?T1 = Queue`** — retracted: `?T1` only ever touches the offset-512 counter (push/pop/`count==0`), the DFS *stack*; offset 516 belongs to the BFS `Queue` (`?T12`). Replaced by `Stack` + `?T1 = Stack`.
- **a39 `tree_print_preorder`** — retracted: body is left → print → right, i.e. inorder; replaced by `tree_print_inorder`.

No active NOGOODS.

## Holes left open (not well-founded)
- `stack_empty:?T11`, `queue_empty:?T22`, `tree_insert:?T25`, `tree_dfs_print:?T37`, `tree_bfs_print:?T40` — all are `&stack[0]` values whose only provenance is `push rbp: used as an address`; unused frame-address artifacts with no source-level pointee type.
- `tree_dfs_print:?T38`, `tree_bfs_print:?T41` — dead locals initialized to `0` and never read; kinds are entirely `⊤`, so no type can be certified.
