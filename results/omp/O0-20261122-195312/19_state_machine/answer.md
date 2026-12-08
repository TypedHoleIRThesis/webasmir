All functions are complete except one genuinely unrepresentable value hole (`?T16` in the two handlers that touch the union-typed payload word at `State+72`). No active contradictions remain.

## Summary

### Structs declared
- **`Transition`** (size 24) — one entry of the transition table at `0x402220`, stride `state*168 + event*24` (7 events per state):
  ```
  struct Transition { 0: next_state: i32; 8: handler: ptr void } size 24
  ```
  Offsets 4 and 16..23 are padding.

### Struct *not* declared (and why)
The machine object (called `State`, 104 bytes, memset'd by `machine_init`) has an unambiguous **72-byte prefix**:
```
0: id (i32)         4: name[24] (char)      28: state (i32)
32: prev_state (i32) 36: transitions (i32)  40: finals (i32)
44: event_counts[7] (i32, indexed (event+8)*4+12)
```
but offsets 72..103 are a **union/variant payload**: offset 72 is written/read as 4 bytes (`handler_init_payload_from_id`, `handler_format_payload`, `handler_copy_payload`) **and** 8 bytes (`handler_accumulate`); offset 80 is 2 bytes (`handler_clear_payload`) **and** 8 bytes; 76/82/88/92/94 are 4/1/4/2/1. I tried three representations (opaque `u8[32]`, `i64` members, explicit scalars); the engine rejected every one (`n5`–`n17`: sub-field access in an aggregate; scalar width clashes). The claim language has no union construct, so `State` is left as a named opaque aggregate. This is the honest limit of the certified layout.

### Final function signatures
| fn | signature |
|---|---|
| `state_name` (c1) | `char* state_name(int index)` |
| `event_name` (c2) | `char* event_name(int index)` |
| `handler_clear_payload` (c3) | `State* (State*, int)` |
| `handler_init_payload_from_id` (c4) | `State* (State*, int)` |
| `handler_start_timer` (c5) | `State* (State*, int)` |
| `handler_accumulate` (c6) | `State* (State*, int)` |
| `handler_increment_flag` (c7) | `State* (State*, int)` |
| `handler_format_payload` (c8) | `int (State*, int)` (returns `snprintf`) |
| `handler_copy_payload` (c9) | `char* (State*, int)` (returns `strncpy`) |
| `machine_init` (c10) | `void machine_init(State*, int id, char* name)` |
| `machine_process_event` (c11) | `void machine_process_event(State*, int event)` |
| `machine_dump` (c12) | `void machine_dump(State*)` |
| `main` (c13) | `int main()` |

Shared holes resolved: `?T1`=i32 (state index), `?T2`=ptr i8 (state-name), `?T4`=i32 (event index), `?T5`=ptr i8 (event-name), `?T83`=i32 (printf result), `?T67`=Transition, plus all `[?,?,⊤]` frame-base scratch pointers → `ptr i8` and main's loop counters → i32.

### Claims retracted
- **a2, a5, a16, a17, a18** — used 0-based `param 0`; the interface is 1-based, so they hit the wrong slot (a17/a18 caused `n1`–`n3` on c10); redone correctly.
- **a48** — forcing c8's event arg to `i32` typed `State+72` as int, clashing (`n4`) with the 8-byte accesses there (union).
- **a53** — `struct State` with `u8[32]` payload; rejected (`n5`–`n11`) on sub-field accesses.
- **a54** — `struct State` with `i64` payload members; rejected (`n12`–`n17`) on narrower accesses / sub-fields.
- **a63** — `?T16 = i32`; the value at `State+72` is also used as 8 bytes (`n18`).

### Holes still open
- `?T16` (in `handler_start_timer` and `handler_format_payload`): the 4/8-byte variant value at `State+72`. It cannot be given a single width because the same storage is a union; left open rather than mis-typed.
- `State`'s internal payload layout: certified as a 32-byte union at offset 72, not expressible as a struct field in this type language.
