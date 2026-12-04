All 13 functions are complete with no open holes and no active nogoods.

## Structs declared

```c
struct Node {              // size 56, align 8 — calloc(1,56) in node_create
    0:  int    id;         // store[4]; compared with the find-by-id argument
    4:  char   name[20];   // strncpy(&node->name, src, 19) + NUL
    24: char   nick[12];   // strncpy(&node->nick, src, 11) + NUL
    36: int    score;      // load[4,int] at +36 in every sort/merge/sum path
    40: short  age;        // store[2] in node_create only
    48: Node  *next;       // self-referential link; load[8,ptr]
};

struct List {              // size 32 — list_init zeroes 4 quadwords
    0:  Node *head;        // load[8,ptr](a0+0)
    8:  Node *tail;        // load[8,ptr](a0+8)
    16: u64   count;       // inc/dec around insert/remove
    24: i64   sum;         // += node->score / -= node->score
};
```
`?T9 = Node`, `?T1 = List`.

## Final signatures

| fn | signature |
|---|---|
| c1 `list_init` | `void list_init(List *l)` |
| c2 `node_create` | `Node *node_create(i32 id, char *name, char *nick, i32 score, i16 age)` |
| c3 `list_append` | `void list_append(List *l, Node *n)` |
| c4 `list_push_front` | `void list_push_front(List *l, Node *n)` |
| c5 `list_find_by_id` | `Node *list_find_by_id(List *l, i32 id)` |
| c6 `list_remove_by_nick` | `i32 list_remove_by_nick(List *l, char *nick)` |
| c7 `list_reverse` | `void list_reverse(List *l)` |
| c8 `merge_sorted` | `Node *merge_sorted(Node *a, Node *b)` |
| c9 `merge_sort` | `Node *merge_sort(Node *n)` |
| c10 `list_sort` | `void list_sort(List *l)` |
| c11 `list_print` | `void list_print(List *l, char *fmt)` |
| c12 `list_free` | `void list_free(List *l)` |
| c13 `main` | `i32 main(void)` |

Notes: `merge_sorted` is typed `Node*` (it relinks through `next` and returns the merged chain) but the lifted return value is the untouched zero-init `v63`, i.e. the source appears to drop the merged result (its return is not consumed by `merge_sort`, which uses the side effects).

## Retracted claims
- `a5` — `type(param 1 of c2) = ptr i8`: param indices are 1-based, so param 1 is `a0`, the `i32` id (witnessed by `mov dword ptr [rax], edx`).
- `a7` — `type(param 1 of c5) = i32`: param 1 is the `List*`; the id is param 2.
- `a8` — `type(param 1 of c6) = ptr i8`: param 1 is `List*`; the search string is param 2.
All three were re-issued with the correct index.

## Holes closed on non-observable evidence
Unused stack-slot addresses (`&stack[0]` in the prologue, never dereferenced or passed) were typed `void` pointee: `?T2, ?T8, ?T12, ?T16, ?T20, ?T25, ?T27`. The dead ternary values in `list_print` (`node+4` or a string-literal address) were typed `ptr i8` (`?T30, ?T31`).

**No holes remain open.**
