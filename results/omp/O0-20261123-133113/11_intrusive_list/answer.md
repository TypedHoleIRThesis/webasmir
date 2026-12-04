## Summary

I recovered the types by inspecting the ten lifted functions and testing each claim against the binary. Only `list_unlink` reaches `complete`; the rest are blocked by a single irreducible hole (`?T1`).

### Structs declared (all claims survived, none active NOGOOD)

```c
struct ListHead {          // size 16
    ListHead *prev;        // +0
    ListHead *next;        // +8
};

struct Item {              // size 72  (calloc(1,72) in manager_add_item)
    int32_t    id;         // +0
    char       name[16];   // +4   (strncpy 15 bytes)
    int32_t    state;      // +20  (1/2/4)
    ListHead   link0;      // +24  (manager list at +0)
    ListHead   link1;      // +40  (manager list at +16)
    int32_t    prio;       // +56
    int64_t    total;      // +64
};

struct CallbackItem {      // size 48  (2-element stack array, stride 48)
    int64_t    key;        // +0   (compared with manager total)
    ListHead   link;       // +8   (manager list at +32)
    void      *cb;         // +24  (called: fn(item))
    char       name[12];   // +32  (snprintf 12)
};

struct Blob {              // size 56  (3-element stack array, stride 56)
    uint8_t    tag;        // +0   (printed zero-extended)
    int32_t    size;       // +32  (used as memset length)
    int32_t    id;         // +36
    ListHead   link;       // +40  (manager list at +48)
};
```

Hole assignments: `?T3/?T8/?T10/?T12 = ListHead`, `?T18/?T32/?T135 = Item`, `?T29 = CallbackItem`, `?T35 = Blob`, `?T6 = i32`, `?T38/?T43/?T77/?T118/?T119 = i32`. Scalars: `list_is_empty` returns `u8`, `main` returns `i32`, `manager_process` amount is `i64`, `manager_add_item` name is `ptr u8`.

### Final signatures
```c
void *list_insert_after(void *head, void *node);                 // c1  (?T1)
void  list_unlink(ListHead *node);                               // c2  complete
uint8_t list_is_empty(void *head);                               // c3  (?T1)
int32_t list_length(void *head);                                 // c4  (?T1)
void  manager_init(void *mgr);                                   // c5  (?T1)
void  manager_add_item(void *mgr, int32_t id, char *name, int32_t prio); // c6 (?T1)
void *manager_pick_max(void *mgr);                               // c7  (?T1)
void  manager_process(void *mgr, int64_t amount);                // c8  (?T1)
void  manager_dump(void *mgr);                                   // c9  (?T1)
int   main(void);                                                // c10 (?T1 + 10 orphans)
```

### Intended manager type (undescribable in this IR)
`manager_init` certifies: four embedded `ListHead` sentinels at +0, +16, +32, +48; `int64_t` total at +64 (init 1000); `int32_t` count at +72; size 76. This is what `?T1` means for the manager side.

### Retracted claims and why
- `type(ret of c7) = ptr Item`, `type(v56 of c7) = ptr Item`, `?T1 = Manager` (twice with different layouts), `type(param 1 of c4) = ptr ListHead` — all contradicted. The pointer web `d1` is one type: `manager_pick_max` compares its list cursor against the manager base and `manager_process` passes the same base into `list_length`, so manager pointers, `ListHead*` cursors and `Item` container pointers are unified into `?T1`. The merged layout is self-contradictory (8-byte pointer at +16 vs 4-byte int at +20; 8-byte at +48..55 vs 4-byte at +56), and the checker rejects both overlapping fields (K-Struct) and 4-byte accesses inside 8-byte cells (S-Clash). No C struct can express it, so `?T1` stays open.

### Holes still open
- `?T1` in all functions except `list_unlink` — one merged type; unsatisfiable as declared above.
- `main`: `?T41 ?T52 ?T55 ?T60 ?T67 ?T82 ?T87 ?T101 ?T108 ?T134` — orphan holes (no value in the displayed IR, no access evidence), left open per the evidence rule.
- Low-confidence placeholders kept: `?T2/?T4/?T5/?T7/?T17 = ptr u8` model the never-used `&stack[0]` local slots; they are undereferenced, so the binary cannot distinguish any pointee type.
