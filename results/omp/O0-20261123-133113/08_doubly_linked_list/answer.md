## Summary

### What the binary is
A circular, sentinel-headed doubly linked list implementing an LRU cache: one `Node` type is used for both the sentinel head and the nodes. `init_list` memsets **88 bytes** and self-links offsets 0/8, so the type is 88 bytes; nodes allocated in `insert_node` use only the first 48 bytes (`calloc(1,48)`), while the sentinel keeps bookkeeping at 56/64/72/80.

### Inferred struct (well certified, but NOT claimable — see below)
```
struct Node {                    // size 88
  0:  next:    ptr Node          // 8B, self/circular
  8:  prev:    ptr Node          // 8B
  16: value:   i32               // key, 4B
  20: name:    u8[24]            // strncpy(...,23) @20
  44: hits:    i32               // 4B counter
  48: count:   ?  (4B vs 8B conflict!)
  56: cap:     i64               // 8B store from init_list's arg
  64: n_insert: u64              // 8B counters (++/++/++)
  72: n_miss:   u64
  80: n_evict:  u64
}
```
**Why no `declare struct Node` survived:** offset 48 is read/written with qword instructions (`mov qword [rax+0x30]`, @40138f/@4013ff/@401484) but the decompiler's φ at the *void* return join of `move_last_to_front` (@4015e9) merges that value with the 32-bit loop variable n (`mov dword [rbp-0x1c], edx`, @4015d4) into one value web. Every concrete choice (i32, i64, param type, per-value type, raw `u8[8]`) was contradicted: n1/n2/n4/n5/n6/n7/n8. I reported this as a tool issue; the web over-merges two distinct source variables (`int n` vs `long count`). `?T1` and `?T17` must therefore stay open.

### Final signatures (all names/params claimed from behaviour)
| fn | signature |
|---|---|
| c1 `init_list` | `void init_list(ptr ?T1 head, i64 capacity)` |
| c2 `unlink_node` | `void unlink_node(ptr ?T1 node)` |
| c3 `insert_before` | `void insert_before(ptr ?T1 anchor, ptr ?T1 new)` |
| c4 `insert_after` | `void insert_after(ptr ?T1 a0, ptr ?T1 new)` |
| c5 `find_node` | `ptr ?T1 find_node(ptr ?T1 a0, i32 key)` — move-to-front, hits++/miss++ |
| c6 `insert_node` | `void insert_node(ptr ?T1 a0, i32 key, ptr u8 name)` — evict-on-full, calloc(1,48) |
| c7 `print_list` | `void print_list(ptr ?T1 a0, ptr u8 header)` |
| c8 `move_last_to_front` | `void move_last_to_front(ptr ?T1 a0, ?T17 n)` |
| c9 `free_list` | `void free_list(ptr ?T1 a0)` |
| c10 `main` | `i32 main(void)` |

### Accepted claims (46)
Struct-member-adjacent types: `?T7=i32` (key), `?T12=ptr u8` (name arg), `?T20/?T52/?T53=ptr u8` (strings), `?T2=i64` (capacity), `?T38=?T22/?T23=?T26..?T37=?T40=i32` (main key array, loop counters), `?T54/?T55/?T57=i64` (main's 8-byte locals), `?T3/?T4/?T5/?T6/?T8/?T13/?T21/?T25=ptr void` (unused `&stack[0]` frame values), ret of main = i32, plus all ten function names and parameter names.

### Retracted
- a1/a4/a6/a8/a63/a65 (`declare struct Node`, i64 / i32 / raw-slot variants) and a2/a5/a7/a64/a66 (`?T1=Node`): each application hit the mixed-width count web (n1/n4/n7/n8).
- a3 (`param 2 of c8 = i64`) and a9 (`= i32`), a53 (`v30 of c8 = i64`): the merged web rejects both widths (n5/n6).

### Still open
- `?T1` in every function (the 88-byte list/node aggregate): blocked **only** by the contradictory 4B/8B count slot at +48.
- `?T17` in `move_last_to_front`: same contradiction (`int n` merged with `long count`).

No active nogoods remain; all other holes in all ten functions are closed.
