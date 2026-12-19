## Summary

### Structs declared (all consistent with the binary's access sizes/offsets)

- **`DNode`** (16 B, align 8) — intrusive circular doubly-linked node: `0: next: ptr DNode; 8: prev: ptr DNode`
- **`TaskNode`** (72 B, align 8) — `0: id: i32; 4: name: u8[16]; 20: state: i32; 24: link_a: DNode; 40: link_b: DNode; 56: prio: i32; 64: elapsed: u64`
- **`EventNode`** (48 B, align 8) — `0: deadline: u64; 8: link: DNode; 24: callback: ptr void; 32: name: u8[12]`
- **`Chunk`** (56 B, align 8) — `0: data: u8[32]; 32: len: i32; 36: id: i32; 40: link: DNode`
- **`Context`** (80 B, align 8) — `0: head_a: DNode; 16: head_b: DNode; 32: head_c: DNode; 48: head_d: DNode; 64: total: u64; 72: count: i32`

Other holes assigned: `?T2,?T4,?T6,?T8 = DNode`; `?T13,?T27,?T132 = TaskNode`; `?T24 = EventNode`; `?T30 = Chunk`; `?T20 = u64`; `?T3,?T32,?T37,?T74,?T79,?T84,?T115,?T116,?T131 = i32`; `?T130 = u8`; `?T49 = ptr void`; `?T52 = u8[12]`; `?T57,?T64,?T98,?T105 = ptr DNode`; `param 3 of c6 = ptr u8`.

### Final function signatures

| fn | name | signature | status |
|---|---|---|---|
| c1 | `list_add_tail` | `(head: ptr ?T1, node: ptr ?T1) -> ptr ?T1` | 1 hole `?T1` |
| c2 | `list_del` | `(node: ptr DNode) -> void` | **complete** |
| c3 | `list_empty` | `(head: ptr ?T1) -> u8` | 1 hole `?T1` |
| c4 | `list_size` | `(head: ptr ?T1) -> i32` | 1 hole `?T1` |
| c5 | `context_init` | `(ctx: ptr ?T1) -> void` | 1 hole `?T1` |
| c6 | `task_create` | `(ctx: ptr ?T1, id: i32, name: ptr u8, prio: i32) -> void` | 1 hole `?T1` |
| c7 | `task_pick` | `(ctx: ptr ?T1) -> ptr ?T1` | 1 hole `?T1` |
| c8 | `task_step` | `(ctx: ptr ?T1, amount: u64) -> void` | 1 hole `?T1` |
| c9 | `context_dump` | `(ctx: ptr ?T1) -> void` | 1 hole `?T1` |
| c10 | `main` | `() -> i32` | 2 holes `?T1`, `?T35` |

No active NOGOODs remain.

### Claims retracted and why

- **a11** (`param 1 of c1 = ptr DNode`) → NOGOOD n1–n9: the shared `?T1` pointer web also reaches Context (+16…+72) and TaskNode (+20/+56/+64), so DNode is too small.
- **a12, a13, a14, a15** (`param 2 of c1`, `ret c1`, `param 1 of c3`, `param 1 of c4` = `ptr DNode`) → they collapsed the whole `#d1` pointer web to DNode despite Context/TaskNode accesses; not consistent with the binary.
- **a24** (`ret c7 = ptr TaskNode`) → NOGOOD n10–n14: the return value shares the `#d1` hole; TaskNode clashes with Context (+8/+16/+72) and DNode links (+8/+16).
- **a52** (`v56 of c7 = ptr TaskNode`) → NOGOOD n15–n19: even a local annotation propagates through the shared `#d1` web.
- **a30** (`?T35 = EventNode`) → `?T35` types the base slot of both the 48-byte event array and the 56-byte chunk array; it mislabeled chunk fields as `EventNode.name[...]`.
- **a44** (`?T35 = i32`) — probe showing the same shared-base issue.
- **a49** (`?T131 = TaskNode`) — probe; it is actually the 4-byte count slot at `stack[-64]`, later claimed `i32` (a50).
- **a31–a38** — exploratory `i32` probes to map hidden stack-slot holes (replaced with the proper `i32` / `ptr DNode` / `ptr void` / `u8[12]` claims), plus **a39** (`?T52 = ptr DNode`, wrong: it is the 12-byte name buffer).

### Holes still open (nothing well-founded left to claim)

- **`?T1`** appears in c1, c3–c10. Its layout merges two incompatible source types: the 80-byte **Context** (8-byte `DNode` heads at +16/+24/+32… and total at +64, count at +72) and the 72-byte **TaskNode** (4-byte `state` at +20 overlapping the head at +16, `prio` at +56 vs context prev pointer at +56, elapsed at +64). Any attempt to assign a single struct produces S-Clash NOGOODs, and the shared pointer web cannot be split by value/param claims.
- **`?T35`** in c10. It is the untyped base slot shared by both stack arrays (`stack[-232]` = 48-byte EventNode array and `stack[-408]` = 56-byte Chunk array); no single struct type fits both. The individual fields of those arrays were resolved (`?T49`, `?T52`, `?T57`, `?T64`, `?T84`, `?T98`, `?T105`, `?T131`), leaving only this merged base hole.
