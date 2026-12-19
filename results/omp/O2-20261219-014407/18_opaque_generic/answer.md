Done. Four of five functions are `complete` (`ring_foreach`, `arena_alloc`, `ring_create`, `ring_push`); `main` retains two open holes.

## Structs declared (active)
- `Ring` size 72 — `{ 0: data: ptr u8; 8: elem_size: u64; 16: cap: u64; 24: head: u64; 32: count: u64; 40: pushes: u64; 48: wraps: u64; 56: cb: u64; 64: ctx: ptr u8 }` — bound to `?T1`, shared by all five functions.
- `Arena` size 40 — `{ 0: data: ptr u8; 8: cap: u64; 16: used: u64; 24: high: u64; 32: count: u32 }` — bound to `?T2`.
- `Str16` size 16 — `{ 0: chunk: u64; 8: word: u32; 12: term: u8 }` — bound to `?T69` (the arena-allocation return type, written with 8/4/1-byte string stores).
- `Tag4` size 4 — `{ 0: code: u16; 3: flags: u8 }` — bound to `?T70`.
- Type holes bound to arrays: `?T13 = u64[2]` (16-byte stack slot), `?T14 = u32[4]` (16-byte zero store + 4-byte store).

## Final function signatures
- `#c1 main() -> i32`
- `#c2 ring_foreach(a0: ptr Ring, a1: u64, a2: ptr u8) -> void` (a1 is an indirect-call target, a2 callback context)
- `#c3 arena_alloc(a0: ptr Arena, a1: u64, a2: u64) -> ptr Str16` (size, align)
- `#c4 ring_create(a0: u64, a1: u64) -> ptr Ring` (elem_size, count)
- `#c5 ring_push(a0: ptr Ring, a1: ptr u64[2]) -> void` (generic item pointer; only a 16-byte store is observed through its web)

Scalar holes were typed from their explicit casts/uses: loop counters `u64`/`i32`, masked tags `u32`, cast results `u16/u8/u32`, `strlen` result `u64`, capacity/head/count/context `u64`, plus `type(ret of main) = i32`. Function names `main`, `ring_foreach`, `arena_alloc`, `ring_create`, `ring_push` were claimed.

## Retracted claims
- `a39 ?T71=Small20` — NOGOOD n1: field `u32` at +0 vs 8-byte merged store `@4013e1 mov qword ptr [rcx],rdi`.
- `a41 ?T72=Packed8` — NOGOOD n2: field `u16` at +0 vs 8-byte merged store `@4013f2 mov qword ptr [r8],rdi`.
- `a45 ?T71=Small20b` — n3/n4: field `u64` at +0 vs 4-byte reads `@40142e [rcx]`, `@40142a [rcx+4]` inside the field.
- `a47 ?T72=Packed8b` — n5/n6: field `u64` vs 2-byte reads `@401425 [r8]`, `@40141f [r8+2]`.
- `a49 ?T71=Small20c`, `a51 ?T72=Packed8c` — n7–n10: array fields are class `agg` while the 8-byte stores are class `int`, and suboffset access inside array field rejected.
- `a54 Small20d`, `a55 ?T71=Small20d`, `a56 Packed8d`, `a57 ?T72=Packed8d` — n11–n18: overlapping fields rejected (`K-Struct`).
- `a65 ?T71=Small20e`, `a68 ?T72=Packed8e` — n19/n20: nested structs resolved the 4-byte/2-byte subfield reads correctly, but the 8-byte stores still clash as class `int` vs class `agg`.
- `a70 ?T71=Small20g` — n21/n22: leaving offsets 0/4 as padding rejected (binary accesses padding).
- `a38/a40/a44/a46/a48/a50/a63/a64/a66/a67/a69` — unused experimental declarations cleaned up after their bindings were retracted.
- Draft `D3` attempts to rewrite `@4013e1` were rejected: the C-expression parser accepts only scalar expressions (no aggregate/compound literals), and `replace` is limited to let/store/return, so the merged 8-byte store cannot be split and the `printf` call statement at `@40143a` cannot have its 4-/2-byte load arguments rewritten.

## Holes still open (main only)
- `?T71 :: [>=17, 8, agg] :> { 0: [4/8,4/8,int], 4: [4,4,⊤], 16: [1,1,int] }`
- `?T72 :: [>=8, 8, agg] :> { 0: [2/8,2/8,int], 2: [2,2,⊤] }`

Both are exactly the compiler-merged initialization stores (`@4013e1` for two u32 fields at 0/4, `@4013f2` for u16 fields at 0/2) against later narrower loads at the same offsets. The binary certifies both the 8-byte store and the narrower loads, so no single non-overlapping struct field can match the engine's exact-width/class rule; the only consistent readings would require either concentrated/compound-literal aggregate store types or splitting the merged store, neither expressible in the current claim/draft language. No active nogoods remain.
