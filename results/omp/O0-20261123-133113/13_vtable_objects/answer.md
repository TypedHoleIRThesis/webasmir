All 22 functions now report **complete**, with no open holes and no active nogoods. Summary:

## Structs declared
| struct | layout | size |
|---|---|---|
| `Shape` | `0: vptr: ptr void; 8: id: i32; 12: name: char[12]` | 24 |
| `Point` | `0: x: f64; 8: y: f64` | 16 |
| `Circle` | Shape prefix + `24: radius: f64` | 32 |
| `Rectangle` | Shape prefix + `24: width: f64; 32: height: f64` | 40 |
| `Triangle` | Shape prefix + `24: a: f64; 32: b: f64; 40: c: f64` | 48 |
| `Polygon` | Shape prefix + `24: count: i32; 32: pts: Point[8]` | 160 |
| `VTable` | `0,8,16,24,32,40: slot: ptr void` | 48 |
| `Obj` | `0: vptr: ptr void; 8: id: i32; 12: name: char[12]; 24: raw: u8[8]; 32: b: f64; 40: c: f64` | 48 |

`Obj` is the type of the shared constructor data web: the binary stores both a 4‑byte int (polygon count, `40197c`) and 8‑byte doubles (radius/width/sides, `401828/401887/4018f9/401915`) at +24. The only representation the engine accepts for that multiply-width slot is raw bytes `u8[8]`; +32/+40 are the double slots.

## Final signatures
- `c1 sub_401196(ptr Circle) -> f64` — circle area (π·r²)
- `c2 sub_4011cc(ptr Circle) -> f64` — circumference (2π·r)
- `c3 sub_4011f5(ptr Circle) -> ptr Circle` — radius scaling
- `c4 sub_40121c(ptr Circle, ptr char, u64) -> i32` — to-string (snprintf)
- `c5 sub_40125d(ptr Triangle) -> void`
- `c6 sub_40128f(ptr Rectangle) -> f64`
- `c7 sub_4012c5(ptr Rectangle) -> ptr Rectangle` — width/height scaling
- `c8 sub_40130b(ptr Rectangle, ptr char, u64) -> i32` — to-string
- `c9 sub_401361(ptr Polygon) -> f64` — perimeter
- `c10 sub_401474(ptr Polygon) -> f64` — area (shoelace, 0.5 factor)
- `c11 sub_4015c7(ptr Polygon) -> i32` — scale all points, returns count
- `c12 sub_401663(ptr Polygon, ptr char, u64) -> i32` — to-string
- `c13 sub_40169d(ptr Triangle) -> f64`
- `c14 sub_4016fb(ptr Triangle, ptr char, u64) -> i32` — to-string
- `c15 sub_40175e(ptr void) -> void` — destructor (`free`)
- `c16 sub_401779(ptr Obj, ptr void /*vtable*/, ptr char /*name*/) -> void` — base ctor
- `c17 sub_4017ea(ptr char) -> void` — Circle ctor (calloc 32)
- `c18 sub_401844(ptr char) -> void` — Rectangle ctor (calloc 40)
- `c19 sub_4018b1(ptr char) -> void` — Triangle ctor (calloc 48)
- `c20 sub_401931(ptr f64 /*xy pairs*/, u8[8] /*count, web-forced*/, ptr char) -> void` — Polygon ctor (calloc 160)
- `c21 sub_401a12(ptr (ptr Shape), u64) -> void` — array driver (virtual slot calls)
- `c22 sub_401b39() -> i32` — `main`

## Retracted claims and why
- `a105 ?T117 = Polygon` — field at 24 declared `i32`, but constructors write 8‑byte doubles there (`movsd [rax+0x18]`); also +40 fell inside `pts`.
- `a106 ?T117 = Triangle` — field 24 `f64` conflicts with the 4‑byte polygon count store (`40197c`).
- `a107/a108 Object` (no +24 field) — the binary accesses +24, so it cannot be padding.
- `a111 param 2 of c20 = i32` — value web unifies the count with the +24 slot, which is also written 8‑byte by the Circle/Rectangle/Triangle ctors.
- `a120 ?T155 = i32` — used as an 8‑byte scaled index (`401a4c`); corrected to `i64`.
- `a128/a129/a130 ?T167/?T170/?T185 = i32` — used as 8‑byte scaled indices (`401c1c` etc.); corrected to `i64`.

## Holes still open
None — `list_holes` reports "no open holes".

Note: `?T125` (polygon count parameter) is rendered as `u8[8]` because the engine's value web ties it to the +24 storage slot; the signedness/semantics of the count are int, but the layout web forces the byte-array representation.
