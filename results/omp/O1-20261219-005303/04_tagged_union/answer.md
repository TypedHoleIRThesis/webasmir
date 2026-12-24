## Summary

### Structs declared
- `RecordHeader { 0: tag: u32; 4: id: u32; 8: stamp: u64 } size 16`
  - Supported by `hash_record` (`load[4]` at +0, `load[4]` at +4, `load[8]` at +8) and `record_init` (`store[4]` tag at +0, `store[4]` id at +4, `store[8]` timestamp at +8). The tagged payload begins at +16 in every variant.

### Function signatures (final)
- `hash_record(rec: ptr ?T1) -> u32`
- `record_init(rec: ptr ?T1, tag: u32) -> void`
- `main() -> i32`

### Claims accepted (highlights)
- Scalars: `?T2=u32` (tag), `?T3=u32` (hash), `?T52=u32`, `?T63=u32` (tag arg), `?T66=u32`, `?T64=ptr u64`, `?T71=u32`, `?T109=u64` (strlen), `?T125=u32` (accumulator), `ret(main)=i32`.
- Byte-pointer/array holes: `?T5`, `?T23`, `?T35`, `?T113 = u8`; `?T85=u8[16]`, `?T108=u8[24]`, `?T118=u8[16]`, `?T110=u8`.
- Loop counters: `?T82`, `?T83`, `?T114 = i32`.
- Variant payload initialisers/fields: `?T76=u64` (`0xdeadbeefcafe1234`), `?T77=u64`, `?T78..?T81=i32`, `?T99=u32`, `?T100..?T106=i32`, `?T107=u16`, `?T111=i32`, `?T112=u32`, `?T117=i32`, `?T119=u32`, `?T120..?T123=i32`.
- Type equalities: `?T126 = ?T124` (the loop sentinel `&stack[-24]` is compared with `ptr ?T124`), `?T1 = ?T62` (both are the same record object type).
- Names: `c1="hash_record"`, `c2="record_init"`, `c3="main"`; params `rec`, `rec`, `tag`.

### Claims retracted
None. No NOGOOD was produced; one attempted claim (`?T129 = i32`) was rejected as parsing/unknown-hole syntax and was replaced by `type(ret of c3) = i32`.

### Holes still open (and why)
1. **`?T1`** — the tagged-union record type. The engine requires exact field widths and rejects overlapping struct fields, while the union variants demonstrably overlap with incompatible widths:
   - +16: 4-byte and 8-byte accesses
   - +20: 1-, 2- and 4-byte accesses
   - +24: 1- and 4-byte accesses
   - +40: 1- and 4-byte accesses
   No single non-overlapping struct declaration can satisfy these, so `?T1` is left open rather than guessed.
2. **`?T22`** — the union slot at +20, loaded as 2 bytes (tag 3 length), 4 bytes (tag 4 length) and 1 byte (tag 5 first character); a single scalar type cannot match all three widths.
3. **`?T124`** — the interior pointer type for `v18 = record+16`: its accesses include negative offsets (`-16`, `-12`, `-8`) back into the record header, which a C struct with non-negative field offsets cannot express, and its payload offsets have the same union width conflicts.

Observed variant payloads (evidence only, not claimable as defs because they overlap): tag0 `u64` at +16; tag1 8-byte field +16, four 32-bit zeros, `u8[16]` at +40, `u32` at +56; tag2 seven `i32` at +16..+40 and `u16` at +44; tag3 `i32` +16, `u16` length +20, byte string +22; tag4 `i32` +16, `u32` length +20, `u8[24]` +24; tag5 `i32` +16, NUL-terminated string +20.

Final completion status: `hash_record` — 2 open holes (`?T1`, `?T22`); `record_init` — 1 open hole (`?T1`); `main` — 2 open holes (`?T1`, `?T124`). No active nogoods.
