All 11 functions are complete and no holes remain open. Here's the final summary.

## Structs declared

**`Arena`** (size 40) — used by the bump allocator
| offset | field | type | evidence |
|---|---|---|---|
| 0 | `buf` | `ptr u8` | `calloc(1,a0)` result; byte-offset arithmetic in c9 |
| 8 | `capacity` | `u64` | stored from c8's arg, compared to `used+size` |
| 16 | `used` | `u64` | aligned current offset in c9 |
| 24 | `high_water` | `u64` | max of `used` |
| 32 | `allocs` | `u32` | `store[4]` counter incremented per allocation |

**`Queue`** (size 72) — generic ring buffer
| offset | field | type | evidence |
|---|---|---|---|
| 0 | `buf` | `ptr u8` | `calloc(a1,a0)` result; freed in c6 |
| 8 | `elem_size` | `u64` | c1 arg a0; used as memcpy size and stride |
| 16 | `capacity` | `u64` | c1 arg a1; compared with `count` |
| 24 | `head` | `u64` | advanced modulo capacity on eviction |
| 32 | `count` | `u64` | compared to capacity; returned by c5 |
| 40 | `total_in` | `u64` | incremented per push |
| 48 | `total_evict` | `u64` | incremented on overflow eviction |
| 56 | `on_overflow` | `u64` | stored with 8‑byte code immediate `0x401624` (class int); invoked via `*on_overflow(...)` |
| 64 | `ctx` | `ptr void` | receives `&stack[-108]` in main; passed to callback |

## Final function signatures

```c
sub_4011b6(a0: u64, a1: u64)                          -> ptr Queue   // c1 queue_create
sub_40123b(a0: ptr Queue, a1: u64)                    -> ptr u8      // c2 slot_at (ptr to elem bytes)
sub_401286(a0: ptr Queue, a1: ptr void)               -> void        // c3 push (memcpy elem_size)
sub_4013a2(a0: ptr Queue, a1: ptr void)               -> i32         // c4 pop, returns 0/1
sub_40143e(a0: ptr Queue)                             -> u64         // c5 count
sub_401450(a0: ptr Queue)                             -> void        // c6 destroy
sub_40147a(a0: ptr Queue, a1: ptr void, a2: ptr void) -> void        // c7 for_each callback
sub_4014d6(a0: u64)                                   -> ptr Arena   // c8 arena_create
sub_401549(a0: ptr Arena, a1: u64, a2: u64)           -> ptr void    // c9 arena_alloc(size, align)
sub_4015fa(a0: ptr Arena)                             -> void        // c10 arena_destroy
sub_4017fd()                                          -> i32         // c11 main
```

## Claim retracted
- **`a6`** — original `Queue` declaration with `56: on_overflow: ptr void`. NOGOOD `n1` (S-Clash) cited witness `401856: mov qword ptr [rax + 0x38], 0x401624`: the binary stores that slot with an 8‑byte **int**-class immediate, contradicting a pointer-class field. Retracted and re-issued as `a8` with `56: on_overflow: u64` (the slot is still invoked through the loaded value in c3). No active nogoods remain.

## Holes still open
**None.** `list_holes` reports `no open holes`. Cross-cutting annotations closed the generic holes: `?T4`/`?T24`/`?T9`/`?T21`/`?T32` as byte/void generic pointees, `?T8 = ptr u8`, and the queue/arena pointers unified as `?T3 = Queue`, `?T23 = Arena`.

## Checks run after last edit
- `list_holes` (whole binary) → `no open holes`.
- `list_nogoods(active_only=true)` → `none`.
- `complete` on c1…c11 → all returned `complete`.
- Final `view` of all 11 functions rendered with the `Arena`/`Queue` field names and scalar types above.
