## Summary

### Structs declared

| Struct | Layout | Evidence |
|---|---|---|
| **Transition** | `{ 0: next: i32; 8: action: ptr void } size 24` | `step` indexes the table at `0x402460` with `state*168 + symbol*24`; loads a 4-byte next-state at +0 and an 8-byte callable pointer at +8 (`call *v3(a0,a1)`), null-checked. `main` walks the same table in 24-byte steps comparing +8 against 1. |
| **Ctx0** | `{ 0: id: i32; 4: name: u8[24]; 28: state: i32; 32: prev_state: i32; 36: transitions: i32; 40: rejected: i32; 44: input_counts: u32[7]; 72: a: i32; 76: b: i32; 82: flag: u8 } size 84` | Matches c1 (0,72,76 as 4-byte ints; 82 as byte) and c3 (byte increment at 82); header matches c8/c9 (`id` printed, `+4` passed as string, state/prev at 28/32, counters at 36/40, 7 counters at 44..72). |
| **Ctx2** | same common header + `{ 72: acc: u64; 80: total: u64; 88: count: u32 } size 96` | c2 accesses 36 (4B), 72/80 (8B), 88 (4B); matches the state-2..4 payload printed by `print_state` as (8,8,4). |
| **Ctx6** | `{ 72: code: i32; 80: a: u64; 88: b: u64; 96: c: u64 } size 104` | c6 hole layout after typing its stored symbol `i32`: 72 is a 4-byte input code, 80/88/96 are 8-byte zeroed fields; `snprintf` writes a 24-byte message at 76. |

Other typed globals/values: `?T104 = i32[8]`, `?T105 = i32[8]` (the two 8-element input sequences at `0x402440`/`0x402420`), `?T106 = ptr Transition`, `?T40 = ptr u8` (state-name strings), `?T64 = ptr void` (action pointer), `?T43 = i32`, `?T49 = i32`, `?T44 = u64`, `?T57 = u64`, `?T72 = i32`, `?T107 = i32`; `main` returns `i32`.

### Final function signatures

- `c1 sub_401156(ctx: ptr Ctx0) -> i32` — complete
- `c2 sub_40117c(ctx: ptr Ctx2) -> u32` — complete
- `c3 sub_4011a2(ctx: ptr Ctx0) -> void` — complete
- `c4 sub_4011a7(ctx: ptr ?T27) -> void` — **open ?T27**
- `c5 sub_4011ce(ctx: ptr ?T28) -> i32` — **open ?T28, ?T29**
- `c6 sub_401202(ctx: ptr Ctx6, symbol: i32) -> void` — complete
- `c7 sub_401259(ctx: ptr ?T36, symbol: i32) -> void` — **open ?T36**
- `c8 print_state(ctx: ptr ?T39) -> void` — **open ?T39**
- `c9 step(ctx: ptr ?T39, symbol: i32) -> void` — **open ?T39**
- `c10 main() -> i32` — **open ?T39**

Names claimed: `main`, `print_state`, `step`; parameters `ctx` (c1–c9) and `symbol` (c6, c7, c9).

### Retracted claims and why

All retractions were trial probes to learn how the checker models overlapping/union bytes:

- `a10` ProbeOverlap (`0:a i32; 0:b i64`) — overlapping fields rejected; unions are not expressible.
- `a11/a12` CtxTry with `72: payload: u8[32]` — binary accesses at 76/80/82/88/92/94 are inside the array field, not separate fields; rejected.
- `a13/a14` C4Try (`80: i16`) — clashed with the 8-byte zero store at 80 (`mov qword [rdi+0x50],0`).
- `a15/a16` CtxVariantC (`80: u64`) — clashed with the 2-byte `0x2000` store at 80.
- `a17/a18/a19` Slot16 / C4N nested-slot attempt — engine treats the 2-byte store at 80 as using the field itself as `int`, class clash with an aggregate nested field.
- `a26/a27/a28` Ctx7 / Ctx7b — Ctx7 failed alignment (`u64` at 76/84, `i32` at 99 not naturally aligned); Ctx7b byte arrays clashed in class (`agg` vs `int` 8-byte stores).
- `a33` `?T29 = i32` — `?T29` is unified with the 8-byte zeroing store at 72 (`mov qword [rdi+0x48],0`); the 4/8-byte ambiguity cannot be a single scalar.

No active nogoods remain.

### Open holes (irreducible under the struct declaration language)

- **?T27 (c4)** — offset 80 is accessed as both 2 bytes (`mov word [rdi+0x50],0x2000`) and 8 bytes (`mov qword [rdi+0x50],0`); no single aligned field type matches both, and overlapping fields are not permitted. This is a union/overlapping-members case.
- **?T28, ?T29 (c5)** — offsets 72 and 88 are each accessed as 4 and 8 bytes (4-byte load/store overlaid by the 8-byte payload clear). Same union ambiguity; `?T29` is the loaded 4-byte value tied to the ambiguous 72 slot.
- **?T36 (c7)** — offsets 76 and 84 are 8-byte int stores and offset 99 a 4-byte store, but 76/84 are not 8-aligned and 99 is not 4-aligned; aligned scalar fields are rejected and byte arrays/aggregates clash in class. This corresponds to the packed/string-copy region ("peer reset" written by qword immediates at 76/84).
- **?T39 (c8, c9, c10)** — the context type is genuinely a union at 72..104: `print_state` reads 72/80 as 4/2 bytes for states 0/1/5 and as 8/8 bytes for states 2–4, with fields 76:4, 82:1, 88:4, 92:2, 94:1. These overlap, so a single non-overlapping struct declaration cannot represent them. `c10` shares the same hole through its calls to `step`/`print_state`.

The remaining functions are complete because their accesses fall into a single non-overlapping layout; the four union/packing sites above cannot be closed without union or packed-struct syntax, which the claim language does not provide.
