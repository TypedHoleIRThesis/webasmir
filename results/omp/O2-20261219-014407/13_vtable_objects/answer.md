All 19 functions are complete; no open holes and no active NOGOODs remain.

## Structs declared

```c
struct VTable  { 0: type_name: ptr i8; 8/16/24/32/40: method pointers (ptr void) } size 48
struct Obj     { 0: vptr: ptr VTable; 8: id: i32; 12: name: i8[12]; 24: a: i64; 32: b: i64; 40: c: i64 } size 48
struct Point   { 0: x: i64; 8: y: i64 } size 16
struct Polygon { 0: vptr: ptr VTable; 8: id: i32; 12: name: i8[12]; 24: count: i32; 32: pts: Point } size 160
struct PolyHdr { 0: vptr: ptr VTable; 8: id: i32; 12: name: i8[12]; 24: count: i32 } size 32
```

- `Obj` is the layout of the three scalar vtable classes (one/two/three signed 64-bit values at 24/32/40; division-by-1000 magic uses signed shifts).
- `Polygon` is the 160-byte factory allocation (header + 8 points of 16 bytes); `PolyHdr` is its header prefix and is the self type of the polygon value/scale methods, whose point storage is modelled as `i64` coordinates addressed with 16-byte stride (`Point` cannot be used there because the 8-byte coordinate loads collide with the aggregate kind).
- The heterogeneous 5-pointer stack array was exposed as `ptr void[5]`.

## Final signatures (as displayed; return-type claims noted where the lifted body has no value-return statement)

| fn | signature |
|---|---|
| c1 sub_4010a0 | `() -> i32` |
| c2 sub_401390 | `(ptr Obj) -> void` [ret claim i64] |
| c3 sub_4013c0 | `(ptr Obj) -> void` [ret claim i64] |
| c4 sub_4013f0 | `(ptr Obj, i64) -> void` |
| c5 sub_401420 | `(ptr Obj) -> void` [ret claim i64] |
| c6 sub_401450 | `(ptr Obj) -> void` [ret claim i64] |
| c7 sub_401460 | `(ptr Obj, i64) -> void` |
| c8 sub_4014b0 | `(ptr PolyHdr) -> i64` |
| c9 sub_401530 | `(ptr PolyHdr) -> i64` |
| c10 sub_4015c0 | `(ptr PolyHdr, i64) -> i32` |
| c11 sub_401630 | `(ptr Obj) -> void` [ret claim i64] |
| c12 sub_401690 | `(ptr void) -> void` (free) |
| c13 sub_4016a0 | `(ptr Obj, ptr i8, u64) -> void` |
| c14 sub_4016d0 | `(ptr Obj, ptr i8, u64) -> void` |
| c15 sub_401710 | `(ptr Polygon, ptr i8, u64) -> void` |
| c16 sub_401740 | `(ptr Obj, ptr i8, u64) -> void` |
| c17 sub_401780 | `(ptr Obj, ptr VTable, ptr i8) -> ptr Obj` |
| c18 sub_4017d0 | `(ptr Point, i32, ptr i8) -> void` [ret claim ptr Polygon] |
| c19 sub_401840 | `(ptr void[5]) -> void` |

`VTable` type assignment `?T119 = VTable`, and the virtual-call result holes in c19 were typed `i64`.

## Retracted claims (and why)

- **a5–a10** — first `Polygon` declaration with `pts: Point[8]` and its assignments: S-Clash “`Point[8]` is class agg but the binary uses it as int” (witness `4015ef`, `4014f1`, `401570`).
- **a13, a15** — `?T66 = Polygon` (point/array variant): S-Clash between the polygon layout and scalar `Obj` at offset 24/32 via the array-element web; also had to re-model arrays as void pointers.
- **a16** — `?T5 = Obj`: 4-byte count access at offset 24 (`401250`) contradicts `i64` field.
- **a19** — `?T5 = AnyObj` (i32 at 24): 8-byte access at offset 24 (`401220`) contradicts `i32`.
- **a20** — overlapping-field declaration rejected by K-Struct (fields overlap).
- **a74** — `?T31 = Polygon` (with `pts: Point`): forced `Point` through the shared virtual-slot call web into the slot-8/16 return holes in c19 and clashed with i64/`Point` padding (n14–n16); replaced with `PolyHdr` for the polygon self type.
- **a32–a38** — probe typings (`ptr Point`, `ptr Polygon`, `ptr Tiny`) used only to probe access widths; all retracted.
- **a2, a3** — earlier `Obj` declaration/assignment, retracted while re-declaring `Obj` (re-issued as a17/a21).
- **a18, a36** — exploratory unused `AnyObj`/`Tiny` declarations, retracted.

## Holes still open

None. All functions report `complete`.
