## Recovery summary

### Declared type

```c
struct Node {           // size 88, align 8  (memset 88 in list_init)
    struct Node *prev;      // +0   self/back link   (offset 0 accesses)
    struct Node *next;      // +8   forward link
    int          key;       // +16  compared with search key (4-byte)
    char         name[24];  // +20  strncpy(...,23) buffer
    int          refcount;  // +44  4-byte counter, incremented on hit
    /* +48  size/count — left as web ?T17 (see below) */
    u64          capacity;  // +56  ctor argument, compared to size
    u64          searches;  // +64  ++ on every lookup
    u64          misses;    // +72  ++ when lookup fails
    u64          evictions; // +80  ++ when a node is evicted
};
```

`?T1 = Node` and `?T12 = i8` (shared name/snprintf buffer) tie the data web together.

### Final signatures
| fn | signature |
|---|---|
| list_init | `void list_init(Node *list, u64 capacity)` |
| list_unlink | `void list_unlink(Node *node)` |
| list_insert_after | `void list_insert_after(Node *after, Node *node)` |
| list_insert_before | `void list_insert_before(Node *before, Node *node)` |
| list_find | `Node *list_find(Node *list, i32 key)` |
| list_add | `void list_add(Node *list, i32 key, char *name)` |
| list_print | `void list_print(Node *list, char *title)` |
| list_remove_n | `void list_remove_n(Node *list, ?T17 count)` |
| list_clear | `void list_clear(Node *list)` |
| main | `i32 main(void)` |

### Retracted claims
- **a1 / a2** (`i64` size field; `?T1=Node`): NOGOOD `n1` — the engine fused `list_remove_n`'s 32-bit loop counter with the 8-byte `size` field into one web, so a 64-bit field clashed with a 4-byte store.
- **a3** (`type(param 2 of c8)=i32`): NOGOOD `n2` — naming the counter i32 clashed with the 8-byte `size` loads.
- **a4 / a5** (`u64` size field; `?T1=Node`): NOGOOD `n3` — same symmetric clash, unsigned class does not help.
- **a6** replaced them: offset 48 declared as the open web `?T17`, which lets the rest of `Node` type cleanly with no active nogoods (all three were cleared by retraction; `list_nogoods` = none).

### Holes still open
- **`?T17` in `list_remove_n`** (`[4/8,4/8,int]`): irreducibly ambiguous. Memory at +48 is read/stored as 8 bytes at six sites (e.g. `40138f mov rdx,[rax+0x30]`), while `4015d4 mov dword ptr [rbp-0x1c],edx` proves the loop counter is 4 bytes. The decompiler merged two distinct source variables (a `long size` field and an `int count` parameter) into one SSA web, so no single C type satisfies both widths. Left open deliberately.

All other functions have 0 open holes and report `complete`; 9 of 10 functions are finished.
