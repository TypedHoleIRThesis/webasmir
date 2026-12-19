All three functions are now **complete**, with no open holes and no active nogoods.

## Structs declared

| Struct | Layout | Evidence |
|---|---|---|
| `PacketX` | `{ 0: magic: u16; 2: version: u8; 3: flags: u8; 4: len: u32; 8: crc: u32; 12: data: ?T91 } size 60` | `malloc(60)` object: 2-byte `0xc0de` at 0, byte stores 2/3, `len=48` at 4, CRC‑32 result at 8, 48 bytes copied at 12..60, bytes read at `data[0]`/`data[47]`. Trailing flexible byte member (took its stride‑1 hole type before resolving it to `u8`). |
| `Matrix` | `{ 0: rows: u32; 4: cols: u32; 8: data: ?T34 } size 8` | `calloc(1, 8 + rows*cols*8)`: u32 rows at 0, u32 cols at 4, stride‑8 u64 element array from +8. |
| `Entry` | `{ 0: hash: u32; 4: len: u32; 8: str: ?T26 } size 8` | `malloc(strlen+9)`: FNV‑1a `u32` hash at 0, `u32` length at 4, NUL‑terminated byte string at +8 (`memcpy`, `strcmp`, `%s`). |
| `Table` | `{ 0: count: u32; 4: cap: u32; 8: items: ?T106 } size 8` | `calloc(1, 72)`: `count` at 0, `cap=8` at 4, array of 8‑byte `Entry*` slots from +8. |

## Final signatures

- `crc32(data: ptr u8, len: u64) -> u32` — standard CRC‑32: init `0xffffffff`, `v13 ^= byte`, reflected poly `0xedb88320`, final `~v21`. Holes: `?T1=u8`, `?T3=u32`, `?T6=i32`, `?T11=u32`.
- `make_matrix(rows: u32, cols: u32) -> ptr Matrix` — allocates dimensions + u64 data array, `exit(1)` on failure.
- `main() -> i32` — fills a 48‑byte payload, builds/CRCs a `PacketX`, multiplies two `Matrix`es and prints them, builds a `Table` of six FNV‑hashed `Entry` strings, prints and frees everything. Key hole types: `?T12/?T13 = u32`, `?T34/?T59 = u64`, `?T42` resolved indirectly to `u64`, `?T54/?T56/?T35/?T90/?T114 = u64`, `?T97/?T101 = u32`, `?T108 = i32`, `?T106 = ptr Entry`, `?T53 = ptr u8`, `?T62 = Matrix`, `?T26/?T91 = u8`, loop counters `u32`/`i32`, string literals `ptr u8`, stack chunk locals `u8[16]`, one‑past slot `ptr u8`, return `i32`.

## Retractions (recorded, never deleted)

- **Packet, size 12 / `u8[0]`** (a9,a10): NOGOOD n1 — size 12 could not cover the binary's byte access at +59.
- **Packet, size 60 / `u8[48]`** (a11,a12): NOGOOD n2 — fixed array field `data` clashed with the byte access at +59 ("inside field data"); replaced by the flexible stride‑1 member form `PacketX` (a13,a14), and a11 later retracted as unused.
- **`?T42 = u64`** (a23): NOGOOD n3 — 4‑byte access at 4013fc (`mov eax,eax`).
- **`?T42 = u32`** (a29): NOGOOD n5 — conflicted with 8‑byte element stores/loads once `?T34/?T59 = u64`.
- **`?T42 = Word64`** (a32,a33): NOGOOD n6 — aggregate used as integer (add/jne/mul). After the surrounding holes settled, `?T42` resolved to `u64` with no clash.
- **`?T34/?T59 = u64`** (a20,a21): temporarily retracted to isolate the `?T42` width conflict; re-claimed as a30/a31.
- **Table with concrete `ptr Entry` at 8** (a38): NOGOOD n7 (K‑Struct) — fields ended at 16 > size 8; re-declared using the hole reference `?T106` (a39).
- **`?T45 = ptr u64`** (a44): NOGOOD n8 — conflicted via the same 4‑byte access at 4013fc; later re-claimed as a62 once the ambiguity resolved.

## Holes still open

None — `list_holes` reports **no open holes**, and all three functions pass `complete`.
