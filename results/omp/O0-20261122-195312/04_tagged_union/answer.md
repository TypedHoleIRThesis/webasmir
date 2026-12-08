The binary is fully typed except for one union-member hole that no concrete single type can satisfy. Final state: **no active NOGOODs**, 7 of 10 functions complete.

## Structs declared

**`tagged`** (writer-side view, size 120 = `memset` length and array stride in `main`):
```
struct tagged {
  0:  tag   i32     // discriminant, values 0..5
  4:  hash  i32     // copy of the global 32-bit counter
  8:  stamp i64     // (hash*37)+0x5f5e1000
  16: f16   ?T9     // union payload, multi-width (4/8)
  20: f20   ?T9     // union payload, multi-width (2/4)
  24: f24   i32
  28: f28   i32
  32: f32   i32
  36: f36   i32
  40: f40   i32
  44: f44   u16
  56: f56   i32
}
```

**`tagged_view`** (reader-side view of the same 120 bytes, c8/c9):
```
struct tagged_view {
  0: tag i32; 4: hash i32; 8: stamp i64;
  16: f16 ?T9; 20: f20 ?T9;     // union payload
  24: b24 u8; 25: b25 u8;       // byte-buffer variant (movzx [rax+0x18]/[+0x19])
  40: b40 u8;                   // byte-buffer variant (movzx [rax+0x28])
  44: w44 u16; 56: w56 i32
}
```

## Final signatures
| fn | signature | status |
|---|---|---|
| `init_tagged` | `void(ptr tagged, i32 tag)` | complete |
| `make_i64` | `void(ptr tagged, ?T9 v)` | open `?T9` |
| `make_named` | `void(ptr tagged, ptr i8 name, i32 v)` | complete |
| `make_intvec` | `void(ptr tagged, ?T9 v)` | open `?T9` |
| `make_string` | `void(ptr tagged, ?T9 v, ptr i8 text)` | open `?T9` |
| `make_bytes` | `void(ptr tagged, ?T9 seed, ?T9 count)` | open `?T9` |
| `make_int` | `void(ptr tagged, ?T9 v, ptr u8 unused)` | open `?T9` |
| `hash_tagged` | `u32(ptr tagged_view)` | complete |
| `print_tagged` | `void(ptr tagged_view)` | complete |
| `main` | `i32(void)` | complete |

Named values: `w5` = `last_id` (global counter), `w159` = `total` (sum of hashes). Scalar/pointer holes typed: loop indices `i32`; hash/accumulator intermediates `u32`; `strlen` result and 8-byte varargs `u64`; string/scratch pointers `ptr u8` / `ptr i8`.

## Retracted claims (all from witnessed contradictions)
- **a1/a2** `16: i64` payload + `?T1=tagged`: S-Clash — same slot accessed as 2/4 bytes.
- **a3** overlapping union fields `16:i64,20:i32,...`: K-Struct — overlapping fields forbidden.
- **a4/a5** `16: u8[104]`: S-Clash — agg byte array used as int at `+20..+56`; interior accesses flagged.
- **a6** same-offset duplicate members: K-Struct — even co-located fields may not overlap.
- **a7/a8** `16: payload: ?T6`: payload unknown size leaves `+20..+56` as padding (S-Clash).
- **a9/a10** smallest-width scalars: S-Clash — 8-byte store at `+16` and 4-byte store at `+20` exceed the fields.
- **a11/a12** per-offset `?T6..?T14`: those names collided with pre-existing holes, spuriously unifying them (`i64 accesses 4 bytes` at `+24`).
- **a15** `?T54 = tagged`: S-Clash — c8/c9 read bytes at `+24,+25,+40` that the writer view types as `i32`; replaced by `tagged_view`.

## Open hole
- **`?T9 :: [2/4/8,2/4/8,int]`** — the tagged-union payload value/member. It is stored 8 bytes at `+16` (variant 0), 4 bytes at `+16/+20`, and a u16 length at `+20` (variant 3). No single scalar type satisfies all widths (`u64` violates the 4/2-byte accesses; `i32`/`u16` violate the 8-byte store), and the IR has no union/overlap construct (K-Struct rejects both offsets). It is therefore left open as the union member type; it is the sole reason `make_i64`, `make_intvec`, `make_string`, `make_bytes`, and `make_int` are not complete.
