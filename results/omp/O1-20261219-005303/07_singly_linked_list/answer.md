## Summary

### Structs declared

```c
struct Node {               // size 56
    0:  id:       i32
    4:  name:     i8[20]
    24: dept:     i8[12]
    36: score:    i32
    40: priority: u16
    48: next:     ptr Node
};

struct List {               // size 32
    0:  head:  ptr Node
    8:  tail:  ptr Node
    16: count: i64
    24: total: i64
};
```

### Final function signatures

| # | Name | Signature |
|---|------|-----------|
| c1 | `list_insert` | `void list_insert(ptr List list, ptr Node node)` — appends `node`, updates `count`/`total` |
| c2 | `merge_sort` | `ptr Node merge_sort(ptr Node head)` — recursive split + score-ordered merge |
| c3 | `create_node` | `ptr Node create_node(i32 id, ptr i8 name, ptr i8 dept, i32 score, u16 priority)` — `calloc(1,56)` |
| c4 | `print_list` | `void print_list(ptr List list, ptr i8 title)` — header + per-node `__printf_chk` walk |
| c5 | `main` | `i32 main(void)` |

Hole types resolved: `?T1=Node`, `?T7/?T8/?T12/?T17=ptr i8`, `?T15=i32` (`__printf_chk` return), `?T18=ptr Node` (list tail tested against null), `?T19/?T20/?T21/?T22=i64` (8-byte list count/total and their loop phis; `?T22` had `[8,8,int]`), `?T24=i32` (32-bit removed-node counter), `?T27=i32` (`strcmp` result).

### Claims retracted
None — no claim produced a NOGOOD.

### Holes still open
- `main`: `?T28` (`v347 = 0` at `@4015c5`, web `w60`). It is a zero-initialized value with no use anywhere in the IR and no size/class/pointer evidence; nothing well-founded supports a type, so it was left open rather than guessed.

All four library functions (`list_insert`, `merge_sort`, `create_node`, `print_list`) pass `complete`; `main` has only `?T28` open.
