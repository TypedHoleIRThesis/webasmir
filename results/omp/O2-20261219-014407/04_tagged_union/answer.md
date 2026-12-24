## Summary

**Declared struct**
- `struct Record { 0: tag: i32; 4: id: i32; 8: stamp: u64 } size 120` — 16-byte header of the stride-120 record objects; payload union begins at +16 (104 bytes, cleared by `record_init`) and cannot be represented by a single non-overlapping struct because it is a tagged union.

**Final function signatures**
- `main() -> i32`
- `record_hash(rec: ptr#d11 ?T34) -> u32`  (param named `rec`)
- `record_init(rec: ptr#d1 Record, tag: i32) -> u64`  (params named `rec`, `tag`)

**Claims recorded**
- `?T1 = Record`
- Scalar types: `?T2=u64`, `?T3=u32`, `?T5=u8`, `?T6=i32`, `?T108=i32`, `?T110=i32`, `?T111=i32`, `?T118/u64` (ret of `record_init`), `?T119/i32` (ret of `main`), `?T23=u64`, `?T27=i32`, `?T31=u32`, `?T35=u32` (hash ret), `?T39=i32`, `?T44=i32`, `?T54=?T72=?T96=u8`, `?T80=?T81=i32`, `?T25=u8`, `?T109=u64`
- Constant initializers: `?T15=i32`, `?T16=u64`, `?T17=u64`, `?T18/19/20/22=i32`, `?T26=u64`, `?T32=i32`
- Byte buffers/locals: `?T4=u8[8]`, `?T11=u8[17]`, `?T21=u8[24]`, `?T24=u8[24]`, `?T33=u8[18]`, `?T36=Record`
- Names: functions `main`, `record_hash`, `record_init`; parameters `rec`, `rec`, `tag`

**Claim attempts contradicted**
- None recorded as claims were contradicted (`list_nogoods active_only` → `none`). The overlapping/union probes were done only in private drafts, which were discarded without submission: a duplicate-offset struct was rejected (`K-Struct: fields overlap`), a concrete payload struct failed width witnesses (4 vs 8 bytes at +16, 1/2 vs 4 bytes at +20), and a header-only struct failed missing-field witnesses.

**Holes still open (irreducible with the claim language)**
- `main`: `?T30` (interior pointer view of the union payload; offset 0 is read as 4 and 8 bytes, offset 4 as 2 and 4 bytes), `?T34` (record-base view of the same union: +16 is 4/8 bytes, +20 is 1/2/4 bytes).
- `record_hash`: `?T34` (shared union web), `?T41` (a merged load web from the union field at +20 accessed as 1, 2 and 4 bytes).

These webs aggregate different union members at the same offsets. The claim language supports only non-overlapping structs and rejects a field whose width differs from any access, so no well-founded single type exists for them; declaring them would only produce `T-Err` witnesses.

**Verification after last edit**
- `complete` on `record_init` → `complete`.
- `complete` on `main` / `record_hash` → only the three irreducible union holes above remain open.
- `list_holes` shows only `?T30`, `?T34`, `?T41`.
- `list_nogoods(active_only=true)` → `none`.
