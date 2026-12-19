## Recovered types

### Struct declarations (active claims)

**`Bits`** — 12 bytes, align 4 (the element type of the 4-element array at `stack[-88]`; passed to `set_bits` and `encode_record`):
```c
struct Bits {                 // size 12, align 4 (packed bitfield records)
    /* +0 */ ?T72  w0;        // 1- and 2-byte accesses (bitfield word: low 4 bits + 12 bits)
    /* +2 */ ?T89  w1;        // 1- and 2-byte accesses (bitfield word: 7 + 3 bits)
    /* +3 */ u8    b3;        // flag byte (bit 2 set by set_bits, tested by encode_record)
    /* +4 */ i32   f;         // 4-byte integer, stored from a5, read as a3->f
    /* +8 */ u8    g;         // low 5 bits used
};
```
`w0`/`w1` are typed by the mixed-width value holes `?T72`/`?T89` (see open holes).

**`OutH`** — 27-byte packed record at `stack[-120]` (written by `encode_record`, read/dumped by `main`):
```c
struct OutH {                 // size 27, packed, base align 8 (u64 at +8)
    /* +0  */ u8   tag;       // set to 2
    /* +1  */ u32  id;        // unaligned 4-byte field, typed via a1 of sub_4013da
    /* +5  */ u16  code;      // unaligned 2-byte field, typed via a2 of sub_4013da
    /* +7  */ u8   flags;     // 1 or 129 (bit2 of Bits byte +3)
    /* +8  */ u64  timestamp; // Bits.f * 1000000000 + code
    /* +16 */ u16  b;         // Bits word at +0 >> 4
    /* +18 */ u16  c;         // Bits byte at +2 & 127
    /* +20 */ u16  d;         // Bits word at +2 >> 7 (3-bit field)
    /* +22 */ u16  g;         // Bits u8 at +8 & 31
    /* +24 */ u16  scaled;    // a*100 where a = Bits low nibble
    /* +26 */ u8   checksum;  // byte sum: h = (byte + 31*h) & 0xff over 26 bytes
};
```
(The unaligned `+1` u32 and `+5` u16 fields had to be declared using the corresponding scalar value holes/parameter holes, because natural-alignment struct checks reject literal unaligned `u32`/`u16` fields.)

**`Word`** — 8-byte wrapper for the pointed-to object in `show_packed`:
```c
struct Word { u64? w; };      // size 8; field w at +0 is the mixed-width hole ?T60
```

**`Quad`** — 8-byte wrapper for the bitfield word at `stack[-128]`:
```c
struct Quad { ?T194 w; };     // size 8; field w at +0 is the mixed-width hole ?T194
```

### Final function signatures

| function | name | signature |
|---|---|---|
| `sub_401146` | `pack_word` | `u64 pack_word(u64 a0, i32 a1, i32 a2, i32 a3)` |
| `sub_401238` | `show_packed` | `void show_packed(ptr u8 a0, ptr Word a1)` |
| `sub_40130a` | `set_bits` | `void set_bits(ptr Bits a0, u32 a1, u32 a2, u32 a3, u32 a4, i32 a5)` |
| `sub_4013da` | `encode_record` | `void encode_record(ptr OutH a0, u32 a1, u16 a2, ptr Bits a3)` |
| `sub_40153d` | `main` | `i32 main(void)` |

`pack_word` is complete (no open holes); it builds a 64-bit word: low byte flags (bit0=1, bit1=a1!=0, bit2=a2!=0, bit7=a3!=0), bits 12..51 from `a0>>12`, high byte bit7=a2!=0, plus constant bits 8..11 = 10 (0b1010).

### Claims retracted (and why)

- `a1` — first `Summary` struct (natural-aligned fields at +1/+5) → K-Struct nogoods n1/n2 (unaligned fields).
- `a2`, `a3` — experimental align-1 wrappers `U32P`/`U16P`; superseded (and `U16P` clashed class `agg` vs int use, n3).
- `a4`, `a5` — `OutP` and `?T109 = OutP`; aggregated wrapper clashed with integer use of `a2` (n3).
- `a6`, `a7` — `OutArr` (`u8[4]`/`u8[2]` fields) and `?T109 = OutArr`; `u8[2]` class `agg` clashed with int use (n4).
- `a29` — `?T59 = u64`; contradicted by 1-byte loads at +0 (n5).
- `a62` — `?T161 = u32`; contradicted by an 8-byte use (n6).
- `a63` — `?T161 = u64`; contradicted by a 4-byte shl use (n7).
- `a64` — `?T188 = u64`; contradicted by 2-byte accesses (n8).
- `a65` — `?T89 = u16`; contradicted by 1-byte accesses (n9).

(All nogoods cleared; `list_nogoods` shows none active.)

### Holes still open (mixed-width webs, not well-foundedly claimable)

- `show_packed`: `?T60` `[1/8]` — 8-byte storage word at `+0` read as both 8 bytes and 1 byte. No single scalar/field type satisfies both widths; wrapped by `Word.w` but the value hole remains.
- `set_bits`: `?T89` `[1/2]` — bitfield storage word at `+2` accessed as both 1 and 2 bytes.
- `encode_record`: `?T72` `[1/2]` — bitfield storage word at `+0` accessed as both 1 and 2 bytes.
- `main`:
  - `?T157` `[>=9,4,agg]` — layout identical to `Bits` (pointer `ptr#d6` stepping by 12 over the 4-element array); cannot be bound to `Bits` because the mixed-width field holes cannot resolve the 1-vs-2-byte pointer accesses.
  - `?T161` `[4/8]` — `v127` is used in both 4-byte (`shl eax,6`) and 8-byte (call) contexts; neither `u32` nor `u64` is consistent.
  - `?T194` `[2/8]` — value of the 8-byte local at `stack[-128]` read as both 2-byte words and an 8-byte word; no scalar type fits.

These remaining holes are exactly the bitfield/mixed-width storage views produced by the packed-bitfield source; the claim language has no bitfield-width or union view to express the same location at multiple widths, so they are left open rather than mis-typed.
