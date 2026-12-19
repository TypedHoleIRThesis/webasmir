## Recovered types

### Structs declared (active claims)

```c
struct ListNode { 0: next: ptr ListNode; 8: prev: ptr ListNode } size 16

struct Group {
    0:  a: u16;          2:  b: u16;
    16: x: u16;          18: y: u16;        20: z: u16;
    24: head: ListNode;                       // embedded doubly-linked sentinel
    40: count: i32;
    48: parent: ptr Group;
    56: children: ptr Group;
    64: sibling: ptr Group;
    72: matrix: u8[24];                       // 4 x 6 byte matrix, offsets 72..95
} size 96

struct TreeNode {
    0:  key: u32;
    8:  value: ptr ?T13;                      // Record*
    16: left: ptr TreeNode;
    24: right: ptr TreeNode;
    32: depth: u32;
} size 40

struct Ctx { 16: next_id: u32; 20: count: u32 } size 32

struct Buffer { 0: len: u16; 2: cap: u16 } size 4   // header; payload follows at +4
```

### Holes resolved by unification

- `?T1 = ListNode`, `?T2 = ListNode`, `?T80 = ListNode`
- `?T7 = Group`, `?T29 = Group`, `?T8 = ?T7` (Group)
- `?T9 = Ctx`
- `?T75 = TreeNode`
- `?T93 = Buffer`
- `?T81 = ?T13`, `?T30 = ?T13`, `?T180 = ?T13` (all are views of the same 96-byte Record)

### Final function signatures

| id | name | signature |
|---|---|---|
| c1 | `list_init` | `void (ptr ListNode node)` |
| c2 | `list_insert` | `void (ptr ListNode at, ptr ListNode node)` |
| c3 | `list_del` | `void (ptr ListNode node)` |
| c4 | `group_create` | `ptr Group (ptr i8 name, u16 x, u16 y, u16 z)` |
| c5 | `group_add_child` | `ptr Group (ptr Group parent, ptr Group child)` |
| c6 | `record_create` | `ptr ?T13 (ptr Ctx ctx, ptr i8 name, u32 kind, u64 amount)` |
| c7 | `group_attach_record` | `void ()` (binary arguments not surfaced: Group*, Record*) |
| c8 | `group_detach_record` | `void (ptr Group, ptr Group, ptr ?T13)` |
| c9 | `buffer_create` | `ptr Group (ptr i8 data, u16 len, u16 cap)` (return merged into pointer web d3) |
| c10 | `tree_insert` | `ptr TreeNode (ptr TreeNode root, ptr ?T13 record, u32 depth)` |
| c11 | `tree_find` | `ptr ?T13 (ptr TreeNode root, u32 key)` |
| c12 | `tree_print` | `void (ptr TreeNode node)` |
| c13 | `tree_free` | `void (ptr TreeNode node)` |
| c14 | `group_sum` | `i32 (ptr Group group)` |
| c15 | `record_print` | `void (ptr ?T83 record, u32 depth)` |
| c16 | `group_print` | `void (ptr Group group, u32 depth)` |
| c17 | `record_eval` | `i32 (ptr ?T13 record)` |
| c18 | `group_free` | `void (ptr Group group)` |
| c19 | `main` | `i32 ()` |

### Scalar/signedness claims

- pointers to char data: `?T3/?T68` = `ptr i8`, `?T10` = `ptr i8`, `?T191` = `ptr i8`
- counters/ids: `?T14`, `?T76`, `?T77`, `?T84`, `?T96`, `?T184`, `?T11` = `u32`; `?T50` = `i32`
- indices/fields held in 2 bytes: `?T34`, `?T51`, `?T52`, `?T69`, `?T70`, `?T87`, `?T88`, `?T92`, `?T94`, `?T98`, `?T99`, `?T115`, `?T121` = `u16`
- byte values: `?T33`, `?T116` = `u8`
- signed evaluation/aggregate results: `?T79`, `?T95`, `?T112`, `?T113` = `i32`
- 64-bit amount: `?T12` via `type(a3 of c6) = u64`; `?T85`, `?T86` = `u64`

## Claims retracted and why

- **a7** `declare struct Record { ... 72: ptr Group; 74: u16; ... }`: `K-Struct` — fields overlap; target programme *20_combined_stress* actually contains a tagged union at Record+72.
- **a9** `?T13 = Record` (ptr-at-72 variant): `S-Clash` — binary writes 2 bytes at +74/+76 and 4 bytes at +80 while field `data` is a pointer/other size.
- **a10/a11** `TestRec` with `72: u8[16]` and `?T13 = TestRec`: `S-Clash` — engine forbids sub-access inside an array field (+74, +76, +78, +80).
- **a8** incomplete `Record` declaration omitting the union: superseded and never assigned to a hole; retracted.
- **a12** `Record` with `72: ?T8`: unification dragged in unrelated pointer constraints, causing `S-Clash` (`ptr` vs 2-byte Group fields).
- **a55** `?T83 = ?T13`: `S-Clash` — merging the two Record views unifies the pointer web at +72 (`Group*` in `?T13`, `Buffer*` in `?T83`) with the 2/4-byte inline union reads at +72 (`witness 401c1f`, `401c9c`).
- **a56** `?T8 = ptr Group`: `S-Clash` — `?T8` turned out to be the Group element type, not `ptr Group`; corrected by **a57** `?T8 = ?T7`.
- **a62 and a82–a111**: parameter-name claims issued with 0-based `param i`; the engine uses 1-based parameter indices, so they named the wrong/previous parameter or nothing. Re-issued correctly as **a112–a142**.

No active NOGOODs remain (`list_nogoods(active_only)` = none).

## Holes still open

- **`?T13`** (in `record_create`, `group_attach_record`, `group_detach_record`, `tree_insert`, `tree_find`, `group_sum`, `record_eval`, `group_free`, `main`): the 96-byte `Record`. Known non-union layout:
  `0: u32 id; 24/26/28: u16; 32: u64 amount; 40: u16; 48: u32 kind; 56: ListNode link; 72..87: tagged union payload; 88: callback`.
  The payload at 72 is accessed as an 8-byte pointer (`Group*`), 4-byte int, 2-byte u16, and byte values; offsets +80 are accessed as u16 and u32. This is a C `union`, and the claim language has no union declaration (only non-overlapping `struct` fields), so no well-founded `struct` claim can close it.
- **`?T83`** (in `record_print`): the same conceptual Record seen through pointer web d15, with union payload pointer typed as `Buffer*` and 2/4-byte inline reads at +72. It cannot be unified with `?T13` (NOGOOD n14/n15) and cannot be a struct because of the overlapping payload.
- **`?T174`** (in `record_eval`): unconstrained self-referential value `v7 = φ(v7)` passed as the flags pseudo-argument `vvar_7` to `amd64g_calculate_condition`; no concrete type evidence.
- **`?T192`** (in `main`): unconstrained residual hole with no visible typed value; left open rather than guessed.
