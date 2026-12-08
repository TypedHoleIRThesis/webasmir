All ten functions are complete, with no open holes and no active contradictions.

## Summary

### Structs declared

I recovered a small intrusive-list workload manager. Declarations (fields in file offsets):

| Struct | Size | Layout |
|---|---|---|
| `ListHead` | 16 | `0: next ptr ListHead`, `8: prev ptr ListHead` — circular doubly-linked node |
| `Job` | 72 | `0: id i32`, `4: name i8[16]`, `20: status i32`, `24: ready ListHead`, `40: all ListHead`, `56: priority i32`, `64: time i64` |
| `Timer` | 48 | `0: when i64`, `8: node ListHead`, `24: callback ptr void`, `32: name i8[12]` |
| `Record` | 56 | `0: name i8[32]`, `32: length i32`, `36: id i32`, `40: node ListHead` |
| `Table` | 80 | `0: ready ListHead`, `16: all ListHead`, `32: timers ListHead`, `48: records ListHead`, `64: total_time i64`, `72: count i32` |

Evidence: `calloc(1,72)` + strncpy(...,15) + two embedded 16-byte self-linked nodes (Job); `memset(...,48)` with deadline/callback/12-byte snprintf buffer (Timer); `memset(...,56)` with byte buffer, two i32 and a node at 40 (Record); `sub_4012b4` initializes four self-referential 16-byte sentinels at 0/16/32/48 plus 1000 and 0 (Table).

### Final signatures
- `c1 list_insert_before(pos, node: ptr Table) -> ptr Table`
- `c2 list_unlink(node) -> void`
- `c3 list_empty(head: ptr Table) -> u8`
- `c4 list_count(head: ptr Table) -> i32`
- `c5 table_init(table: ptr Table) -> void`
- `c6 job_create(table: ptr Table, id: i32, name: ptr i8, priority: i32) -> void`
- `c7 pick_highest_priority(ready: ptr Table) -> ptr Table`
- `c8 process_step(table: ptr Table, delta: i64) -> void`
- `c9 dump_lists(table: ptr Table) -> void`
- `c10 main() -> i32`

### Claims retracted
- **a16** `type(a0 of c5)=ptr Table` — bound the shared data web to `ptr Table`, turning every member into pointer-to-pointer; replaced by binding the web hole itself (`?T1 = Table`).
- **a11–a14** `?T8/?T10/?T12/?T3 = ListHead` — bound piecewise against the same web and prevented `Table` from applying as a struct (it rendered as an unresolved recursive pointer). After retracting them, `?T1 = Table` resolved cleanly with named field access; `?T3` was then re-claimed alone (a67) and completed `list_unlink`.
- **a32** `?T41 = ptr Timer` — `?T41` is the single shared base address of *both* stack arrays (`-232`, `Timer[2]`, and `-408`, `Record[3]`), so it wrongly typed the Record array as Timer; replaced with `ptr void`.

### Caveat / merge artifact
The generic list routines (`list_insert_before/unlink/empty/count`, `pick_highest_priority`) and the `Table` context all share one pointer data web, so the engine types those generic node pointers as `ptr Table` (e.g. `a0->ready.next`) even though at runtime they point at embedded `ListHead` nodes inside `Job`/`Timer`/`Record`. The separately-allocated objects (`Job`, `Timer`, `Record`) live in their own webs and are rendered with their correct structs.

### Open holes
None — every function reports `complete`; `list_holes` is empty; no active NOGOODs.
