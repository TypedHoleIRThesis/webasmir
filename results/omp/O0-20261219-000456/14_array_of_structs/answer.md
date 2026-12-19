All eight functions are complete and no holes remain.

## Structs declared
- `Elem` (size 40, align 4): `i32 f0..f8` at offsets 0,4,8,12,16,20,24,28,32; `i16 f9` at 36; `i8 f10,f11` at 38,39. Likely source-level array element (stride 40 in c1/c4/c6).
- `Stats` (size 136, align 8): 17 `i64` fields `s0..s16` at offsets 0..128. Used as the out-parameter of c4/c5 and printed by c7; c4 also uses a matching stack temporary.
- Buffer type: `i32[100]` (400 bytes, counter at element 99) for the c2/c3/c8 work array.

## Final signatures
- `sub_401166(a0: ptr Elem, a1: i64) -> void`
- `sub_401384(a0: ptr Elem, a1: i64, a2: ptr i32[100]) -> void`
- `sub_40158e(a0: ptr i32[100], a1: i32) -> void`
- `sub_4016ce(a0: ptr Stats, a1: ptr Elem, a2: i64) -> void`
- `sub_401b19(a0: ptr Stats, a1: i64, a2..a22: i64) -> void`
- `sub_401d40(a0: ptr Elem, a1: i64, a2: ptr i8) -> void`
- `sub_401edb(a0: ptr Stats, a1: ptr i8) -> void`
- `sub_401fa5() -> i32`

## Retracted claims
- `a51`, `a52`, `a93`, `a94`, `a97`, `a102`, `a136`, `a137`: exploratory miss-typings of stack/companion holes (wrongly tried scalar/Stats/ptr where a companion was an `i64` field type, or buffer was `i8[48]` / counter `i32`).
- `a54`: same exploratory `?T358 = Stats` attempt (removed the inferred Stats local display).
- `a104`: `arity c5 = 2` was rejected with `NOGOOD S-Clash-Arity` — the binary certifies ≥23 live-in parameters, so all 21 extra parameters were typed `i64` instead.

## Open holes
None (`list_holes` reports no open holes); `list_nogoods` reports no active contradictions.
