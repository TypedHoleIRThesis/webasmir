I've resolved every claim the binary's evidence supports. The remaining holes all belong to a single cross-function packed-bitfield web that the engine's type language cannot express. Here is the final state.

## Final signatures

| fn | final signature |
|----|-----------------|
| `c1 make_entry` | `make_entry(a0: u64, a1: i32, a2: i32, a3: i32) -> ?T40` |
| `c2 print_record` | `print_record(a0: ptr i8, a1: ptr ?T61) -> void` |
| `c3 set_fields` | `set_fields(a0: ptr ?T66, a1: u32, a2: i32, a3: u32, a4: i32, a5: u32) -> void` |
| `c4 pack_record` | `pack_record(a0: ptr ?T119, a1: u32, a2: u16, a3: ptr ?T66) -> void` |
| `c5 main` | `main() -> i32` |

## What the program is

`main` exercises three packed/bitfield objects:
- an 8‑byte packed word built by `make_entry` (bits 0–7 flags, bits 12–51 an address derived from `a0>>12`);
- a 12‑byte record filled by `set_fields` (bitfields: 4+12 bits at 0, 7+3 bits at 2, flag bit at 3, `u32` at 4, 5‑bit at 8), stored as four 12‑byte elements;
- a 27‑byte serialized record produced by `pack_record` (1/4/2/1/8‑byte fields at 0/1/5/7/8, five `u16` at 16..24, 1‑byte checksum at 26).

## Claims that stand (types recovered)

- c1: `a0: u64`, `a1..a3: i32`; all eight 1‑byte packed-bit temporaries `u8`; frame address `?T5 = void` (and likewise `?T62`, `?T72`, `?T122`, `?T163`).
- c2: `a0: ptr i8` (format string).
- c3: `a1: u32, a2: i32, a3: u32, a4: i32, a5: u32`.
- c4: `a1: u32, a2: u16`; checksum accumulator `v120/v112/v123: u8`, flag `v5: u8`, `v77/v80: u32`, loop index `u32`.
- c5: loop indices `v295/v312/v317: u32`, `v300/v322/v324: u32`; `v314: u32`; `v327,v329,v331,v326,v328,v330,v337: u8`; `v333,v332,v334: u16`; `v335: u32` (0xfeedface); the six 27‑byte-blob/8‑byte-block load values `?T192=u32, ?T193=u16, ?T195=u8, ?T197=u64, ?T198=u8, ?T231=u16, ?T233=u16`; `ret = i32`.

## Structs

None stand. I attempted and retracted:
- `Packed3` / `Packed3b` (plain or byte-array fields) — rejected: the engine requires each observed 1‑ and 2‑byte access to coincide *exactly* with a field (no sub-field access, no spanning, class `int` required).
- `Packed27` — rejected: fields at `+1` (u32) and `+5` (u16) are not naturally aligned; the binary is a `__attribute__((packed))` struct and the declaration language enforces natural alignment.
- `Bits8`/`R8` — rejected: structs are class `agg`, but the 8‑byte word is used as class `int`.
- `PU` — rejected: overlapping (union) fields are forbidden.

## Retracted claims (with reasons)

`a2,a3,a5,a6,a20,a21,a22,a23,a24,a25,a26,a27,a28,a30,a33,a34,a35,a41,a76,a77,a78` — all because of the same three engine limits: (1) an integer hole whose uses span 4 and 8 bytes (or 1/2/8) has **no** representable type — `u64` clashes with the 4‑byte use, `u32` with the 8‑byte use, a struct with the `int` class; (2) shared data webs require one type able to serve 1‑, 2‑, 4‑ and 8‑byte accesses at the same offset, which only bitfields/unions could do; (3) packed/unaligned and union layouts are not expressible.

## Holes still open (all one unrepresentable bitfield web)

- c1: `?T40` [4/8 int]
- c2: `?T61` [1/8], `?T63` [1/8]
- c3: `?T66` (offsets 0:[1/2], 2:[1/2], 3, 4:u32, 8), `?T96` [4/8]
- c4: `?T66`, `?T119` (packed; 8:[8], 16..24:[2]), `?T130` [4/8]
- c5: `?T40`, `?T61`, `?T66`, `?T119`, `?T165`, `?T168`, `?T169`, `?T204` [2/8], `?T235` [4/8]

No active nogoods remain. Completion is blocked only by these holes, which arise from packed bitfields/unions the typed-IR engine cannot certify or express.
