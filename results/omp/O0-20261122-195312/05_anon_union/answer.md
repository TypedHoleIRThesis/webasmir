I've completed the recovery. Final state:

## Struct declared
```c
struct Frame {                 // size 56 (memset in init_frame certifies 56)
    0:  a      : i32[8];       // 8-element int array (offsets 0..28)
    32: flags  : u8;           // carry/zero/sign bitset (bit0/1/2), bit3 cleared
    36: count  : i32;          // starts 0x400500, +4 per operation
    40: max    : i32;          // 0x7ffff000
};
?T4 = Frame
```
This one type closes the whole `?T4` data web shared by `init_frame`, `add_elems` and `swap_halves` (all accesses—4-byte array indexing, byte flag at +32, dwords at +36/+40—agree).

## Final signatures
| fn | signature |
|---|---|
| c1 | `void print_int(char *fmt, i32 value)` |
| c2 | `void init_frame(Frame *f, char *label)` — memset 56, fills `a[i]=(i+1)*0x11111111`, sets count/max |
| c3 | `void add_elems(Frame *f, i32 i, i32 j)` — `f->a[i] += f->a[j]`, sets carry/zero/sign flags, count+=4 |
| c4 | `void swap_halves(Frame *f, i32 i)` — swaps the two u16 halves of `f->a[i]`, count+=4 |
| c5 | `i32 main(void)` |

main also uses three punned stack cells (the anon-union theme): a 4-byte float word, a 2-byte half, and byte/word aliases, modelled as `u8[4]`, `u8[2]`, `u8`, plus `i64`/`i32` cells for the 8-byte and double-half slots.

## Claims retracted (with reasons)
- **a4** `param 1 of c1 = i32` — param indices are 1-based; this hit the 8-byte `a0` (NOGOOD n1). Re-issued as a5 (ptr i8) + a6 (a1 = i32).
- **a34/a39/a40/a71** width guesses for `v83`/`v166` — each integer width was contradicted (see below).
- **a48/a49** scalar i32/u16 for the punned 4-/2-byte cells — replaced by `u8[4]`/`u8[2]` (a60/a61).
- **a53/a54** scalar i32 for `?T115`/`?T117` — byte-aliasing clash; `?T117` re-issued as `u8[4]` (a65), `?T115` as i32 (a64) once the overlapping cell was a byte array.
- **a62/a63** retracted for isolation, then re-issued correctly (a64/a65).
- **a66** `?T97 = u8[8]` — class clash (agg vs int), NOGOOD n11.
- **a67/a72** `?T68 = u32/u16` — conflicting widths, NOGOOD n12/n14/n15.

## Holes still open (main only)
`?T68`, `?T92`, `?T97`, `?T116` — all four are **multi-width temporaries** such as `(u64)load[2]` that are then stored as a 16-bit word or truncated to 32 bits. The checker demands contradictory widths (u64→“accesses 4 bytes”, u32→“accesses 8 bytes”, u16→both 4 and 8, arrays→agg-vs-int), so no single C integer type is consistent. I left them open rather than assert an unsupported type and reported the tool behavior for QA.

All of `print_int`, `init_frame`, `add_elems`, `swap_halves` report **complete**; `main` is complete except for those four inherently ambiguous temporaries, and there are no active contradictions.
