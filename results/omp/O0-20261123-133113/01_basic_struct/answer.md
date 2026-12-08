The model is now consistent: **no active NOGOODs**. Here is the recovery report.

## Structs declared

**`InnerB`** (size 32, align 4) — the 32-byte sub-object initialized by `sub_401407`:
```c
struct InnerB {
  0:   name: i8[16];   // strncpy(a0,a1,15); memset(...,32)
  16:  a: i32;         // store[4] a0+16
  20:  b: i32;         // store[4] a0+20
  24:  c: i32;         // store[4] a0+24
  28:  d: i32;         // store[4] a0+28, literal 5
};
```

**`Item`** (size 112, align 8) — the element of the 4-element array at `stack[-488]`, built by `sub_4014b2`:
```c
struct Item {
  0:   id: i64;        // certified [8,8,int]
  8:   name: i8[24];   // strncpy(&a0->name, a2, 23)
  32:  v1: i64;        // certified [8,8]
  40:  v2: i32;        // certified [4,4]
  44:  v3a: i32;       // 8-byte store at 44 is unaligned -> two 4-byte fields
  48:  v3b: i32;
  52:  v4: i32;        // certified [4,4]
  56:  v5a: i32;       // 8-byte store/load at 56
  60:  v5b: i32;
  64:  v6: i32;        // certified [4,4]
  68:  inner: InnerB;  // 68..99 = exactly the 32 bytes memset by init_inner(Item+68)
  100: flags: u16;     // certified [2,2]
  102: tag: u8;        // certified [1,1,int]
  104: value: f64;     // built from IEEE-double constants 0x3fe0…, 0x3fd0…
};
```
The nesting of `InnerB` at +68 follows from the stride-112 arithmetic in `main`: `stack[-420] = stack[-488]+68`, `stack[-456]=+32`, `stack[-440]=+48`.

## Hole assignments kept
- `?T93 = Item` (init_item's destination), `?T115 = Item` (print_item / sub_4015f8), `?T84 = i8` (the `char` buffer filled by `snprintf(&stack[-536],24,…)` and copied by `strncpy`).
- `type(param 3 of c5) = u8` (gets literal 128); the four byte-blend results in c5 and the three `(u8)` casts in main are `u8`.

## Final signatures
| fn | signature |
|---|---|
| c1 `sub_401156` | `void sub_401156(void)` |
| c2 `sub_4011a8` | `void sub_4011a8(void)` |
| c3 `sub_401236` | `void sub_401236(void)` |
| c4 `sub_4012a9` | `void sub_4012a9(void)` |
| c5 **`blend_byte`** | `?T187 blend_byte(?T22 a0, ?T23 a1, u8 a2)` (return/externs 4-byte) |
| c6 **`init_inner`** | `void init_inner(?T83 *a0, i8 *a1, ?T22 a2)` (4-byte `a2`) |
| c7 **`init_item`** | `void init_item(Item *a0, i64 a1, i8 *a2)` |
| c8 `sub_4015f8` | `void sub_4015f8(Item *a0)` |
| c9 **`print_item`** | `void print_item(Item *a0)` |
| c10 **`main`** | `i32 main(void)` (`return 0`; display still shows `ptr#d17 i8` from the conflated return-register web) |

## Claims retracted, and why
- `a2` — first `Item`: field at +44 was i64, rejected (`K-Struct`: +44 not 8-aligned).
- `a9` (`param 2 of c5 = i32`), `a18`, `a19`, `a26`, `a28`, `a41` — integer typings on values of the shared ABI value web; each unmasked an `S-Clash` (“pointer is [8,8,ptr] but accesses 4 bytes”).
- `a25` (`v17 of c6 = i32`), `a29` (`ret of c5 = i32`) — no-op claims that later contributed to `S-Clash` labels; retracting them cleared n23/n24.
- `a4/a36/a40` (`?T83 = InnerB`) — binding `init_inner`'s pointer to `InnerB` while `init_item`'s pointer is `Item` is rejected: the engine unifies both pointer live-ins and collides with the binary's `InnerB.a = (int)pointer` truncation.
- `a3`,`a31`,`a32`,`a34`,`a35`,`a37` — superseded / conflicting re-declarations while rebuilding the clean ordering.

## Holes left open (well-founded stop)
- Recurring blocker: the source truncates pointer-derived values into the 4-byte fields `Item.v2` and `InnerB.a` (`mov dword …,edx`). The engine models the source value as an 8-byte pointer, so any int/pointer refinement around those fields yields `S-Clash`; I therefore left those holes open rather than assert contradicted types.
- Remaining counts: c1 3, c2 7, c3 6, c4 5, c5 11, c6 4 (`?T22`, `?T83`, `?T85`, `?T86`), c7 9, c8 1, c9 2, c10 30. Most are stack-frame-base pointers (no layout), the 256-bit conversion temporaries, and the phantom sub-object view `?T167` (= Item+48, fields at Item 56/64, not a real declared type). No function reaches `complete` because of these irreducible holes.
