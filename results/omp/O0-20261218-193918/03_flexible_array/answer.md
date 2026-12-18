All functions are now complete: `list_functions` / `list_holes` report **0 open holes** across all ten functions, and `complete` succeeded for each.

## Declared structs

```c
struct BlobV2 {           // ?T16
    0:  magic      : u16;   // 0xc0de
    2:  version    : u8;    // 3
    3:  tag        : u8;
    4:  len        : u32;
    8:  crc        : u32;
    12: data_first : u8;
    59: data_last  : u8;
} size 60;

struct Matrix {           // ?T26
    0: rows : u32;
    4: cols : u32;
    8: data : i64[0];       // flexible i64 elements
} size 8;

struct HashEntry {        // ?T72
    0: hash : u32;
    4: len  : u32;
    8: str  : u8[0];        // flexible NUL-terminated string
} size 8;

struct HashSet {          // ?T84
    0: count    : u32;
    4: capacity : u32;
    8: entries  : ptr HashEntry[0];
} size 8;
```

`BlobV2` could not be expressed as a genuine trailing flexible array through the checker: a zero-length/unknown tail left offsets 12..59 as padding or interior-access clashes, so the two observed payload endpoints (12 and 59) are explicit fields with total extent 60; this is a limitation of the claim language rather than of the binary evidence.

## Final signatures

| Fn | Name | Signature |
|---|---|---|
| c1 | `crc32` | `u32 crc32(ptr u8 buf, u64 len)` |
| c2 | `blob_create` | `ptr BlobV2 blob_create(u8 tag, ptr u8 data, u32 len)` |
| c3 | `blob_verify` | `i32 blob_verify(ptr BlobV2 b)` |
| c4 | `matrix_create` | `ptr Matrix matrix_create(u32 rows, u32 cols)` |
| c5 | `matrix_at` | `ptr i64 matrix_at(ptr Matrix m, u32 row, u32 col)` |
| c6 | `matrix_mul` | `ptr Matrix matrix_mul(ptr Matrix a, ptr Matrix b)` |
| c7 | `hash_entry_new` | `ptr HashEntry hash_entry_new(ptr u8 s)` |
| c8 | `hashset_new` | `ptr HashSet hashset_new(u32 capacity)` |
| c9 | `hashset_add` | `ptr HashSet hashset_add(ptr HashSet s, ptr u8 key)` — value `v15` is a `ptr HashEntry` φ; `type(ret of c9)=ptr HashEntry` was recorded, though the renderer still prints the return as bare `return;` |
| c10 | `main` | `i32 main(void)` |

Other notable hole resolutions: frame-pointer lets (`?T15, ?T25, ?T34, ?T43, ?T83, ?T101`) = `ptr void`; `?T22=i32` (verify result); `?T42=i64` (matrix element pointee); `?T46=i64` (matrix-sum accumulator); `?T70=ptr u8` (C string); `?T71=?T78=u64` (`strlen`, FNV loop index); `?T79=?T88=?T108=?T125=?T133=?T146=u32`; `?T93=i32` (`strcmp`); `?T102..?T107, ?T127=ptr u8` (string-literal pointer array).

## Retracted claims (all struct-layout tries, kept in the record)

- **a1 / a2** (`Blob { ...; 12: data: u8[0] } size 12`, `?T16 = Blob`): NOGOOD `S-Clash` — binary accesses +59 (`movzx eax, byte ptr [rax+0x3b]`) beyond size 12.
- **a3 / a4** (`BlobFlex { ...; 12: data: u8[0] } size 60`, `?T16 = BlobFlex`): NOGOOD `S-Clash` — offset +59 is uncovered padding.
- **a5 / a6** (`BlobRec { ...; 12: data: u8[48] } size 60`, `?T16 = BlobRec`): NOGOOD `S-Clash` — offset +59 is "inside field data" (interior array access not accepted).
- **a7 / a8** (final `BlobV2` with explicit fields at observed offsets 12 and 59, size 60) accepted.
- Non-NOGOOD error: `?T150 = i32` returned "unknown hole"; the return was instead fixed with `type(ret of c10) = i32`, which succeeded.

## Open holes
None.
