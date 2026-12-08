All ten functions are complete, with no open holes and no active contradictions.

## Structs declared

| Struct | Layout | Size | Evidence |
|---|---|---|---|
| `Packet` | `0: magic: u16; 2: version: u8; 3: kind: u8; 4: len: u32; 8: crc: u32; 12: data: u8[47]; 59: data_last: u8` | 60 | `c2` mallocs `len+12`, writes `0xc0de`, 3, kind, len, `memcpy` payload @12, crc @8; `c3` validates magic/crc; `c10` builds a 48-byte payload and reads bytes @12 and @59. |
| `Matrix` | `0: rows: u32; 4: cols: u32; 8: data: u64[0]` | 8 | `c4` callocs `(rows*cols+1)*8`; `c5` computes `&m[(col + cols*row) + 1]`; `c6` loads/stores 8-byte elements at +8. |
| `Str` | `0: hash: u32; 4: len: u32; 8: chars: i8[0]` | 8 | `c7` FNV-hashes a C string, mallocs `strlen+9`, `memcpy` @8, stores len @4, hash @0; `c9` `strcmp` on `(p+8)`. |
| `Table` | `0: count: u32; 4: cap: u32; 8: entries: ptr Str[0]` | 8 | `c8` callocs `(n+1)*8`, stores n @4; `c9` scans/inserts `Str*` at `+8`; `c10` frees each entry then the table. |

## Final signatures
- `c1` `sub_4011a6(ptr u8, u64) -> u32` — CRC-32 (table-less, polynomial `0xedb88320`)
- `c2` `sub_401219(u8, ptr u8, u32) -> ptr Packet` — packet builder
- `c3` `sub_4012b4(ptr Packet) -> i32` — packet verifier
- `c4` `sub_401307(u32, u32) -> ptr Matrix` — matrix allocator
- `c5` `sub_401362(ptr Matrix, u32, u32) -> ptr u64` — matrix element address
- `c6` `sub_40139b(ptr Matrix, ptr Matrix) -> ptr Matrix` — matrix multiply
- `c7` `sub_4014a3(ptr i8) -> ptr Str` — string interning (FNV-1a)
- `c8` `sub_40155f(u32) -> ptr Table` — table allocator
- `c9` `sub_4015a7(ptr Table, ptr i8) -> void` — lookup-or-insert
- `c10` `sub_40164c() -> i32` — driver (`main`), returns 0

## Retractions (5)
- `a1` (Packet size 12 with `u8[0]`) and `a5` (`?T17 = Packet`) — NOGOOD: binary accesses `+59`, outside size 12.
- `a9` (Packet size 60 with `u8[48]`) and `a10` (`?T17`) — NOGOOD: the engine rejects a byte access *interior* to an array field, so the 48-byte payload had to be split so that `+59` is a field boundary.
- `a11`/`a12` — probe struct at exact offsets, superseded by the redeclared `Packet`.
- `a16` (`?T2 = u32`) — NOGOOD: the length argument is an 8-byte live-in; corrected to `u64` (`a17`).

## Holes still open
None. (`?T117` in `c10` had no visible value use and was given `u32`; all `&stack[0]` frame-base artifacts were typed `ptr u8`.)

**Note:** the true source almost certainly declares `Packet.payload` as a flexible `u8[]` array (allocation is `len + 12` for runtime `len`). The IR has no flexible-array syntax and its clash checker forbids interior byte accesses to an array field, so the layout is expressed as `data: u8[47]; data_last: u8`, which is byte-for-byte equivalent for the only observed length (48). Likewise `Matrix.data`/`Table.entries`/`Str.chars` are declared as zero-length trailing arrays at their header sizes.
