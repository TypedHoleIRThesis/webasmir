## Summary

### Structs declared (active)

| Struct | Definition | Basis |
|---|---|---|
| `Grid` | `{ 0: rows: u32; 4: cols: u32; 8: data: u64 (flexible tail, via ?T23) }` size 16 | `grid_create` writes `rows`/`cols` with `store[4]` and allocates `rows*cols*8 + 8`; data elements are accessed at stride 8 with `store[8]`/`load[8,int]` (`?T23`/`?T48 = u64`). |
| `Entry` | `{ 0: hash: u32; 4: len: u32 }` size 8, flexible `name` at +8 | `malloc(strlen+9)`; FNV-1a hash at 0 (`0x811c9dc5`, `0x1000193`), length at 4, string copied at +8 and printed at +8. |
| `Packet47` | `{ 0: magic: u64; 8: crc: u32; 12: data: u8[47]; 59: last: u8 }` size 60 | `malloc(60)`; magic `0x301103c0de` at 0, `crc32(data,48)` at 8, 48-byte payload at 12. The engine rejects a single `u8[48]` field because it flags the interior byte access at +59 (`movzx eax,[rbx+0x3b]`) as an S-Clash, and rejects shorter fields as padding; explicit field boundaries at 12 and 59 are the accepted form. |

Other type facts: byte-buffer/pointer holes `?T3`, `?T16`, `?T74 = u8`, string-literal pointers `?T2/?T4/?T5/?T6/?T7 = ptr u8`, stack words array element `?T75 = ptr u8`, copy chunks `?T11/?T12/?T14` and stack slices `local_88/local_72` = `u8[16]`, `?T48/?T23 = u64`, `?T77 = ptr Entry`, and loop/value holes typed as `i32`/`u32`/`u64`/`ptr u64` (`?T18 = u32`, `?T41 = ptr u64`, `?T84 = i32`, `?T86 = u64`, `?T43/?T46/?T51/?T99 = u64`, `?T24/?T42/?T45 = u64`, `?T1/?T26/?T33/?T62/?T63 = i32`, `?T25 = ptr u64`).

### Final function signatures

- **`main`** (`sub_4010c0`, `#c1`): `int main(void)` — not complete, 2 open holes.
- **`crc32`** (`sub_4016f0`, `#c2`): `u32 crc32(ptr u8 data, u64 len)` — **complete**.
- **`grid_create`** (`sub_401740`, `#c3`): `ptr Grid grid_create(u32 rows, u32 cols)` — **complete**.

### Retracted claims and reasons

- `a10`, `a14` — `struct Packet` with `u8[48]` / `?T10 = Packet`: NOGOOD n1, binary access +59 inside declared field `data`.
- `a12`, `a17` — first `Dict` (`slots: ptr Entry[8]`): NOGOOD n2/n3, count `u32` vs 8-byte slot store at `@401500`, and `ptr[8]` aggregate vs pointer use at `free`.
- `a31`, `a34` — `PacketU8`: NOGOOD n4, +59 padding.
- `a33`, `a35` — `PacketHole`: NOGOOD n5, +59 padding.
- `a39` — first `?T25 = ptr u64`: NOGOOD n6 (latent 32-bit `lea eax` at `@401275`); re-claimed successfully as `a54` after the width holes resolved.
- `a41` — `?T73 = u32`: NOGOOD n7, witness `@401500` 8-byte slot store.
- `a55` — `?T73 = u64`: NOGOOD n8, witnesses `@401427/@4014f8/@4014fc` 4-byte count accesses.
- `a62`, `a63`, `a64`, `a65`, `a66`, `a67` — successive `Dict` layouts (`slots: ptr Entry`, `slots: ?T77`, header-only): NOGOOD n9/n10/n11, all the same count `u32` vs 8-byte dynamic slot store at `@401500`.
- `a68`, `a69`, `a70` — nested-header `DictHeader`/`DictNested`: NOGOOD n12, `DictHeader` aggregate vs int use (`@4014f8`, `@401500`).
- `a71` — `?T13 = u64`: view revealed `?T13` is the stack slot `local_88`, a 16-byte payload slice; corrected to `u8[16]` (`a73`).

All active nogoods: none.

### Holes still open

In `main` only:

- **`?T72`** `[>=8, 4, agg] :> { 0: [4/8, 4/8, int], 4: [4, 4, int] }` — dictionary allocation type.
- **`?T73`** `[4/8, 4/8, int]` — dictionary count/loop variable.

These two are coupled and left open deliberately: the count is defined/used by 4-byte accesses (`load[4]` at `@401427`, increment via `lea eax` at `@4014f8`, `store[4]` at `@4014fc`), while the dynamically indexed slot store `mov qword ptr [r13+r14*8+8], r12` at `@401500` is treated by the engine as an 8-byte access at the object's offset 0. Every concrete struct declaration conflicts at that offset (clash witness `@401500`), and every scalar width for `?T73` conflicts with the other side. The IR also folds the `Entry**` slot root into `v581 + 8*count + 8`, so the access is attributed to the dictionary base rather than the slot pointer; no well-founded claim is available without an unsupported guess.

Final checks run after the last edit: `view(c2)`/`view(c3)` confirm the resolved signatures and param names; `complete(c2)` and `complete(c3)` return complete; `complete(main)` reports only `?T72; ?T73`; `list_nogoods(active)` returns none; `list_claims` confirms the recorded/retracted set above.
