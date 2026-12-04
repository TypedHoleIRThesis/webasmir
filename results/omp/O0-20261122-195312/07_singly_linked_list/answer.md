All functions now have coherent structural types. The only remaining holes are six dead `&stack[0]` address values that are materialized once and never used, so no evidence supports any pointee type; I left those open rather than fabricate.

## Summary

### Structs declared

```c
struct Node {                 // size 56, align 8  (calloc(1,56); linked-list node)
    0:  key:    i32;
    4:  name:   i8[19];       // strncpy(dst+4, src, 19)
    24: desc:   i8[11];       // strncpy(dst+24, src, 11)
    36: weight: i32;          // sort key / summed into total
    40: code:   i16;          // store[2]
    48: next:   ptr Node;
};

struct List {                 // size 32, align 8  (list header, a stack local in main)
    0:  head:  ptr Node;
    8:  tail:  ptr Node;
    16: count: u64;
    24: total: i64;           // sum of Node.weight
};
```

Holes unified: `?T1 = List`, `?T9 = Node` (one web each, closed all member holes).

### Final signatures

| fn | name | signature |
|----|------|-----------|
| c1  | `list_init`        | `void list_init(List *a0)` |
| c2  | `create_node`      | `Node *create_node(i32 key, i8 *name, i8 *desc, i32 weight, i16 code)` |
| c3  | `list_append`      | `void list_append(List *a0, Node *a1)` |
| c4  | `list_push_front`  | `void list_push_front(List *a0, Node *a1)` |
| c5  | `list_find`        | `Node *list_find(List *a0, i32 key)` |
| c6  | `list_remove`      | `i32 list_remove(List *a0, i8 *desc)` |
| c7  | `list_reverse`     | `void list_reverse(List *a0)` |
| c8  | `merge_lists`      | `Node *merge_lists(Node *a0, Node *a1)` |
| c9  | `merge_sort`       | `Node *merge_sort(Node *a0)` |
| c10 | `list_sort`        | `void list_sort(List *a0)` |
| c11 | `list_print`       | `void list_print(List *a0, i8 *title)` |
| c12 | `list_free`        | `void list_free(List *a0)` |
| c13 | `main`             | `i32 main(void)` |

Named holes: `?T3=i32, ?T4=?T5=ptr i8, ?T6=i32, ?T7=i16` (create_node); `?T18=i32` (find key); `?T19=ptr i8, ?T21=i32, ?T23=i32` (remove desc / count / strcmp); `?T26=ptr i8, ?T30=?T31=ptr i8` (print title / name-or-literal). `type(ret of c13)=i32`.

### Retractions
None — no claim was contradicted by the binary.

### Holes left open
Six identical dead stack-address values, each `&stack[0]` used once and never dereferenced or read, so the binary certifies nothing about their pointee type: `?T8` (create_node), `?T12` (list_append), `?T16` (list_push_front), `?T20` (list_remove), `?T25` (list_reverse), `?T27` (list_print). These are the only reason those six functions are not reported complete; the other seven are complete.

One low-evidence claim worth flagging: `type(v15 of c1) = ptr List` (a1). The value is likewise an unused `&stack[0]`, but within `list_init` the only aggregate in play is `List`, and the claim is consistent with (not contradicted by) the binary.
