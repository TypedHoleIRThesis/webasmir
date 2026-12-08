## Summary

I recovered the binary at `12_bitfields_packed.stripped` (5 functions, no symbols). All active NOGOODs are cleared (`list_nogoods` → none).

### Recovered data structures (layouts proven by access patterns)

The program is built around two aggregates. The engine's type language cannot *declare* either, because both violate its structural rules (natural alignment, no overlapping fields, `int` vs `agg` class):

**Bitfield struct (12 bytes, align 4)** — `?T66`, used by `set_bits`, `to_packed`, `main`; array stride 12 confirmed on the stack (`&stack[-88..-52]`):
- bytes 0–3: bitfield unit — 4-bit field @bit0, 12-bit @bit4 (signed: caller passes `0xffffff03`), 7-bit @bit16, 3-bit @bit23 (signed: `0xfffffffe`), 1-bit flag @bit26 (set via `|= 4` on byte +3)
- offset 4: `i32` full member (confirmed `i32` via accesses)
- offset 8: 5-bit field in a new int unit

**Packed struct (`__attribute__((packed))`, 27 bytes)** — `?T119`, built by `to_packed` after `memset(…,27)`:
- `0: u8`, `1: i32` (misaligned, value `0xaabbccdd`), `5: i16` (`7`), `7: u8` (`1`/`129`), `8: i64` (`f*1e9 + a2`), `16..24: u16×5`, `26: u8` (checksum)
- Offsets 1, 5 and 7 became typed in the open layout (`1: i32, 5: i16, 7: u8, 26: u8`).

### Final function signatures

```
pack_bits     (u64 value, i32, i32, i32)          -> ?T40        # 8-byte bitfield aggregate
inspect_value (ptr u8, ptr ?T61)                  -> void
set_bits      (ptr ?T66, i32, i32, i32, i32, i32) -> void
to_packed     (ptr ?T119, i32, i16, ptr ?T66)     -> void
main          ()                                  -> i32
```

Claimed: all parameter types above, `main`'s return `i32`, dozens of `u8`/`u16`/`u32` temporaries (masked/shifted byte and word values), and function names (`pack_bits`, `inspect_value`, `set_bits`, `to_packed`, `main`), plus `?T165 = ?T66` and `?T63 = ?T61`.

### Claims retracted (and why)

- **`Bits` declarations (a1,a2,a5,a6,a7,a83,a84)** — bitfield storage overlaps: 1-byte writes inside 2-byte units and byte +3 inside the +2 unit. The engine forbids overlapping members and sub-field accesses (NOGOODs n4–n10, n22–n23).
- **`Packed` declarations/bindings (a3,a4,a8,a36,a37,a68,a69)** — scalars at +1/+5 violate natural alignment; byte-array members are class `agg` but the binary uses them as `int`; forwarding through `?T192/?T193` left the members as holes (NOGOODs n2,n3,n11,n19,n20).
- **`?T40 = u64` (a9), `?T96 = u64` (a28), `?T61 = u64` (a82)** — the aggregate/blob is accessed at smaller sub-byte offsets (n12, n13, n21).
- **`?T168/?T169/?T235` as `u64` then `u32` (a55,a56,a57,a59,a61)** — genuinely ambiguous `[4/8]`: widening makes it 8 bytes, but `printf` treats it as 4 bytes; no consistent width (n14–n18). Left open.

### Holes still open

- `?T66` — 12-byte bitfield struct (full layout recovered above).
- `?T119` — 27-byte packed struct (fields 1/5/7/26 typed; 8 and 16–24 still open).
- `?T40`, `?T6` — 8-byte bitfield aggregate (returned by `pack_bits`, and its stack slot pointee).
- `?T61` — 1/8-byte union-like blob read as `u64` and as a byte.
- `?T96`, `?T130` — `(u64)` cast of a 2-byte load, ambiguous width.
- `?T168`, `?T235` — `[4/8]` `printf`-argument width ambiguity.
- `?T204` — `[2/8]` sub-field of the anonymous 8-byte bitfield value in `main`.
- `?T8` — an unconstrained value in `pack_bits` with no premises.

No function reaches `complete`, but every remaining hole is one the engine's type language cannot express (packed layout, overlapping bitfields) or is genuinely width-ambiguous; nothing well-founded is left to claim.
