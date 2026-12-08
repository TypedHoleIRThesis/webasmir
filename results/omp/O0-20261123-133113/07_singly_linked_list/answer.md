All 13 functions are complete, every open hole is closed, and no active contradictions remain.

## Structs declared

```c
struct Node {                 // size 56 (certified by calloc(1,56))
    0:  id;      i32
    4:  name;    i8[20]       // strncpy(dst+4, 19) + NUL
    24: klass;   i8[12]       // strncpy(dst+24, 11) + NUL
    36: score;   i32
    40: age;     u16
    48: next;    ptr Node     // self-referential link
};

struct List {                 // size 32
    0:  head;    ptr Node
    8:  tail;    ptr Node
    16: len;     u64          // incremented/decremented per insert/remove
    24: total;   i64          // sum of Node.score
};
```

- `?T9` unified to `Node` (all accesses at 0/4/24/36/40/48; link at +48).
- `?T1` unified to `List` (fields at 0/8/16/24; c1 zero-initializes all four).

## Final signatures

| fn | signature |
|---|---|
| c1 `list_init` | `void list_init(List *a0)` |
| c2 `node_create` | `Node *node_create(i32 id, ptr i8 name, ptr i8 klass, i32 score, u16 age)` |
| c3 `list_append` | `void list_append(List *a0, Node *a1)` |
| c4 `list_prepend` | `void list_prepend(List *a0, Node *a1)` |
| c5 `find_by_id` | `Node *find_by_id(List *a0, i32 id)` |
| c6 `remove_by_klass` | `i32 remove_by_klass(List *a0, ptr i8 klass)` |
| c7 `list_reverse` | `void list_reverse(List *a0)` |
| c8 `merge` | `Node *merge(Node *a0, Node *a1)` |
| c9 `merge_sort` | `Node *merge_sort(Node *a0)` |
| c10 `list_sort` | `void list_sort(List *a0)` |
| c11 `list_print` | `void list_print(List *a0, ptr i8 fmt)` |
| c12 `list_free` | `void list_free(List *a0)` |
| c13 `main` | `i32 main(void)` |

## Claims retracted
None — no claim produced a NOGOOD.

## Remaining open holes
None. The seven `&stack[0]` frame-address values (`?T2, ?T8, ?T12, ?T16, ?T20, ?T25, ?T27`) were never dereferenced with a typed access, so they were given the neutral `ptr void` type; they were the only unconstrained holes.

## Notes
- Signedness choices (`id`/`score` i32, `len` u64, `total` i64, `age` u16) follow usage: `len`/`total` are 8-byte arithmetic accumulators, `age` is a 2-byte field fed small positive constants.
- `name`/`klass` are `char` arrays since they're passed to `strncpy`/`strcmp`/`printf %s`.
