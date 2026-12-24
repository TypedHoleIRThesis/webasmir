All six functions are now `complete`; no holes remain open. Summary:

## Structs declared
- **`Arena`** (size 40, align 8) — bump allocator used by `sub_4011a6` / allocated in `main`:
  `0: buf: ptr u8; 8: cap: u64; 16: off: u64; 24: peak: u64; 32: used: u32`
  Evidence: `calloc(1,40)`, `buf=calloc(1,1024)`, aligned-offset bump with capacity check against offset 8, peak at 24, counter at 32.
- **`Queue`** (size 72, align 8) — ring buffer used by `sub_4011e0/401238/4012c5/401410`:
  `0: data: ptr u8; 8: elem_size: u64; 16: cap: u64; 24: head: u64; 32: count: u64; 40: pushes: u64; 48: evictions: u64; 56: evict_fn: u64; 64: ctx: ptr void`
  Evidence: `calloc(1,72)`, `calloc(count, elem_size)`, head advance `(head+1)%cap`, push at `(head+count)%cap`, push/evict counters, callback address stored in `main` and indirectly called.

## Final function signatures
- `sub_4011a6(a0: ptr Arena, a1: u64, a2: u64) -> ptr void` — generic bump allocator (returns `void*` because the block is reinterpreted as four unrelated layouts at the call sites)
- `sub_4011e0(a0: u64, a1: u64) -> ptr Queue` — queue constructor (`new_queue(count, elem_size)`)
- `sub_401238(a0: ptr Queue, a1: ptr void) -> void` — push an element
- `sub_4012c5(a0: ptr Queue, a1: ptr void) -> i32` — pop into buffer, returns success flag
- `sub_401410(a0: ptr Queue, a1: ptr void, a2: ptr void) -> void` — iterate live elements calling a callback `(elem, index, ctx)`
- `sub_401469() -> i32` — entry point (`main`)

## Retracted claims
None — every claim was accepted; no `NOGOOD` witnesses were produced.

## Holes still open
None (`list_holes` → “no open holes”). The generic allocation hole `?T9` was closed as `void` (a `void*` block), matching the fact that `main` writes four incompatible layouts through it (u16/u8, 2×u32+u8, 2×u16+u32, and a 32-byte string buffer); the three stack-cell holes were closed as `u64`, `u64`, and `u16`, and all remaining scalar holes were assigned by their cast/store widths.
