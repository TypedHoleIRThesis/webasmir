All functions are complete with no open holes.

## Summary

**Structs declared (3):**

| Struct | Layout | Size |
|---|---|---|
| `Cell` | `0: flag: u8; 1: kind: u8; 2: score: i16` | 4 |
| `State` | `0: name: u8[16]; 16: grid: Cell[64]; 272: cube: i32[192]; 1040: kernel: i32[9]; 1076: mask: u8[8]` | 1084 |
| `Scores` | `0: dim0: u16; 2: dim1: u16; 4: dim2: u16; 6: dim3: u16; 8: data: i64[120]` | 968 |
| `Labels` | `0: text: u8[192]; 192: len: i32[6]` | 216 |

(That's four structs total: `Cell`, `State`, `Scores`, `Labels`.)

**Final function signatures:**
- `c1 sub_401166(ptr State, ptr u8) -> void`
- `c2 sub_4013e2(ptr i32, i32) -> i32`
- `c3 sub_40143f(ptr State, i32, ptr i32) -> void`
- `c4 sub_40156d(ptr Scores) -> void`
- `c5 sub_4016b1(ptr Scores) -> i64`
- `c6 sub_401752(ptr Labels) -> void`
- `c7 sub_4017e2() -> i32` (entry/main)

**Claims retracted:**
- `a2` (State) — typo: mask field 16 bytes overflowed size 1084; re-claimed as `a3` with `u8[8]`.
- `a4` (Scores) — declared the four dimension values as one `u16[4]` array field; binary accesses offsets 0,2,4,6 individually, so re-claimed as four scalar `u16` fields (`a16`).
- `a7`, `a10`, `a11`, `a13`, `a14` — parameter numbering is 1-based (`param 1` = `a0`); re-claimed with correct indices (`a17`–`a23`).

**Type claims made:** struct assignments (`?T5 = Cell`, `?T124 = Scores`), param/return types for all seven functions, and `i32`/`i64` for the remaining integer holes (loop counters, accumulators, the kernel initializer `?T69`, the ternary `?T194`, and the three stack output-matrix elements `?T205`–`?T207`). `?T129` (v79) was typed `i64` from the signed 64-bit division and sign correction.

**Holes still open:** none. All functions report `complete`.
