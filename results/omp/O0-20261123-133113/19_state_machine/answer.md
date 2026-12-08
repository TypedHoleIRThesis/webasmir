No active contradictions remain. Work is at a well-founded stopping point — the remaining holes are provably inexpressible or evidence-free.

## Summary

### Structs declared and used
| Struct | Layout | Attached to |
|---|---|---|
| `Transition` | `{0: next:i32; 8: action:ptr void}` size 24 | `?T67` (transition-table entry in `machine_step`) |
| `MachineB` | 104 B: `id:i32; name:char[24]; state:i32; prev:i32; ntrans:i32; naccept:i32; counts:i32[7]; +72 v:i32; +76 u:i32; +80 s:u16; +82 flag:u8` | `?T7`, `?T11`, `?T38` (`action_set_short/pair/inc_flag`) |
| `MachineA` | same prefix, payload `+72 v:i32; +76 text:char[24]` | `?T48` (`action_set_text`) |
| `MachineD` | same prefix, payload `+72 v:i32; +88 r:i32; +92 s:u16; +94 t:u8` | `?T21` (`action_set_triple`) |

The shared machine layout is 104 bytes (from `memset(a0,0,104)`), with the common prefix `id @0`, `char name[24] @4`, `state @28`, `prev @32`, `ntrans @36`, `naccept @40`, per-symbol `int counts[7] @44..71`, and a 32-byte state payload at `72..103`.

### Final signatures
```
state_name        (i32)                     -> ptr i8
symbol_name       (i32)                     -> ptr i8
action_set_short  (ptr MachineB, i32)       -> ptr MachineB
action_set_pair   (ptr MachineB, i32)       -> ptr MachineB
action_set_triple (ptr MachineD, i32)       -> ptr MachineD
action_accumulate (ptr ?T27,    i32)        -> ptr ?T27
action_inc_flag   (ptr MachineB, i32)       -> ptr MachineB
action_store_symbol(ptr ?T42,   ?T43)       -> i32
action_set_text   (ptr MachineA, i32)       -> ptr i8
machine_init      (ptr ?T61, i32, ptr i8)   -> void
machine_step      (ptr ?T61, i32)           -> void
machine_report    (ptr ?T61)                -> void
main              ()                        -> i32
```
`state_name` and `symbol_name` are **complete**; all other functions are blocked only by the holes below.

### Claims retracted (with reason)
- `Machine` (char[32] payload) and its assignment — the engine requires an explicit field at every accessed offset; a blob member leaves +76/+80/+82/+88/+92/+94 as "padding".
- `Machine` (i64/i64/i32/u16/u8 payload) and its assignment — `+72` is accessed as **both 4 and 8 bytes** and `+80` as both 2 and 8 bytes, so the payload is a **union**; no struct layout satisfies both exact-access rules.
- `MachineC`, `MachineC2`, `MachineC3` and `?T27 = …` — `action_accumulate` stores a 64-bit-derived value (`a0->p & 0xffffffff`) through a **4-byte** store at `+88` (witness `4012fc`), an IR value-width mismatch no structure can fix.
- `type(param 2 of action_store_symbol) = i32` — the same location `+72` is written 4 bytes from `a1` and read as 8 bytes by the `v43` sum (witness `401335`), so the web joins 4- and 8-byte accesses.

### Holes left open
- `?T61` (shared by `machine_init`, `machine_step`, `machine_report`, `main`): the union payload — 4/8-byte and 2/8-byte accesses at the same offsets cannot be expressed (no `union` claim form).
- `?T27` (`action_accumulate`), `?T42`/`?T43` (`action_store_symbol`): the same union plus value-width conflict at `+72`.
- The per-function `&stack[0]` artifacts (`?T9, ?T13, ?T23, ?T29, ?T40, ?T44, ?T50, ?T64, ?T66, ?T85, ?T97`): unused frame-address values with no pointee evidence, so no well-founded type.
