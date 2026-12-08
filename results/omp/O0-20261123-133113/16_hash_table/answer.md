All functions have been analyzed. Final state:

## Structs declared

**`hash_entry`** (size 40, flexible key copied at offset 40 by `calloc(1,len+41)`):
```
0:  next      ptr hash_entry   chain link
8:  hash      u32              FNV-1a bucket hash
12: key_len   u16              stored with a 2-byte store
16: count     u32              occurrence counter (+1 on duplicate insert)
24: value     f64              double accumulated (float add) in insert, printed in main
32: flag      u8               byte stored by insert / read with movzx in main
```
**`hash_table`** (size 32, memset in init):
```
0:  buckets        ptr ptr hash_entry   calloc(size,8)
8:  size           u32                  bucket count, doubled on resize
12: n_entries      u32                  ±1 on insert/delete
16: n_resizes      u32                  +1 per resize
20: n_collisions   u32                  +1 when inserting into a non-empty bucket
24: n_searches     u64                  chain steps charged by find
```
**`bucket_stat`** (size 8, c8's qsort array): `0: count u32; 4: index u32`

## Final signatures
| fn | name | signature |
|---|---|---|
| c1 | `hash` | `u32 hash(u8 *key, u64 len)` (FNV-1a: 0x811c9dc5, ×0x1000193, xor>>15) |
| c2 | `hash_table_init` | `void (hash_table*, u32 size)` |
| c3 | `hash_entry_create` | `hash_entry* (u8 *key, u32 hash)` — return hole open |
| c4 | `hash_table_resize` | `void (hash_table*)` |
| c5 | `hash_table_find` | `hash_entry* (hash_table*, u8 *key)` — entry hole open |
| c6 | `hash_table_insert` | `void (hash_table*, u8 *key, u8 flag)` (+ hidden xmm0 double arg) |
| c7 | `hash_table_delete` | `i32 (hash_table*, u8 *key)` |
| c8 | `hash_table_report` | `void (hash_table*)` |
| c9 | `hash_table_print` | `void (hash_table*)` |
| c10 | `hash_table_free` | `void (hash_table*)` |
| c11 | `main` | `i32 ()` |

## Retractions (all recorded, reasons preserved)
- a1/a3, a5/a6, a7/a8, a10/a11, a12→a64: five attempts to bind `?T16 = hash_entry` with field 32 as `u8`, `u32`, `u8[4]`, or omitted. Every variant returns a NOGOOD because the **same SSA value** is certified 1 byte (`mov byte [rax+0x20], dl`, `movzx`) *and* 4 bytes (the integer argument at `call 0x4014bf` @401bf1) — no single field width satisfies both.
- a9/a13: `type(param 3 of c6)` as `u8`/`u32` fail against the identical conflicting witnesses.
- a56: `type(param 4 of c6)=f64` maps to the key pointer in the ABI model; the hidden xmm0 double cannot be named.

## Holes still open
- `?T16` (hash_entry in c3/c5/c6/c11) and `?T47` (insert's flag argument in c6): the engine's value web certifies contradictory widths, so I left them open rather than assert a contradicted type. Consequently c3, c5, c6, c11 are not "complete".
- `?T147`/main's return is displayed as resolved despite `type(ret of c11)=i32`.
- Note: c6 provably receives a hidden double (xmm0) argument used to accumulate `entry->value`; it is not representable in the parameter list, and main's `?T134`–`?T139` were typed `f64` as that double's computation.
- 8 of 11 functions are complete; no active NOGOODs remain.
