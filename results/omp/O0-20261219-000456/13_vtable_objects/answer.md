Recovery finished — every function is `complete`, there are no open holes and no active NOGOODs.

## Structs declared

- `VTable` (size 48): `0: name: ptr i8; 8: area: ptr void; 16: perim: ptr void; 24: scale: ptr void; 32: fmt: ptr void; 40: dtor: ptr void`
- `Object` (size 24): `0: vtable: ptr VTable; 8: id: i32; 12: name: i8[12]`
- `Circle` (size 32): `0: vtable: ptr VTable; 8: id: i32; 12: name: i8[12]; 24: radius: i64`
- `Rect` (size 40): `0: vtable: ptr VTable; 8: id: i32; 12: name: i8[12]; 24: w: i64; 32: h: i64`
- `Shape48` (size 48): `0: vtable: ptr VTable; 8: id: i32; 12: name: i8[12]; 24: w: i64; 32: h: i64; 40: r: i64`
- `Point` (size 16): `0: x: i64; 8: y: i64`
- `Polygon` (size 160): common header, `24: count: i32`, and explicit `i64` coordinate fields at 16-byte stride from 32 through 152
- `Half` (size 8): `0: lo: i32; 4: hi: i32` — used to model the 8-byte slot at offset 24 that the binary writes as 8 bytes in the dimension constructors and as a 4-byte count in the Polygon constructor
- `GenericObj2` (size 48): common header + `24: f24: Half; 32: f32: i64; 40: f40: i64` — the single aggregate type forced by the merged allocation/init pointer web

## Function signatures (final)

- `isqrt(a0: i64) -> i64`
- `circle_area(a0: ptr Circle) -> i64`
- `circle_perimeter(a0: ptr Circle) -> i64`
- `circle_scale(a0: ptr Circle, a1: i64) -> ptr Circle`
- `circle_format(a0: ptr Circle, a1: ptr i8, a2: u64) -> i32`
- `rect_area(a0: ptr Shape48) -> i64`
- `rect_perimeter(a0: ptr Rect) -> i64`
- `rect_scale(a0: ptr Rect, a1: i64) -> ptr Rect`
- `rect_format(a0: ptr Rect, a1: ptr i8, a2: u64) -> i32`
- `polygon_area(a0: ptr Polygon) -> i64`
- `polygon_perimeter(a0: ptr Polygon) -> i64`
- `polygon_scale(a0: ptr Polygon, a1: i64) -> i32`
- `polygon_format(a0: ptr Polygon, a1: ptr i8, a2: u64) -> i32`
- `shape48_area(a0: ptr Shape48) -> i64`
- `shape48_format(a0: ptr Shape48, a1: ptr i8, a2: u64) -> i32`
- `object_destroy(a0: ptr void) -> void`
- `object_init(a0: ptr GenericObj2, a1: ptr VTable, a2: ptr i8) -> void`
- `circle_new(a0: Half, a1: ptr i8) -> void`
- `rect_new(a0: Half, a1: i64, a2: ptr i8) -> void`
- `shape48_new(a0: Half, a1: i64, a2: i64, a3: ptr i8) -> void`
- `polygon_new(a0: ptr Point, a1: Half, a2: ptr i8) -> void`
- `print_objects(a0: ptr ptr Object, a1: i64) -> void`
- `main() -> i32`

(Note: `Half` in the constructors is the engine’s resolution of the shared value web whose uses are 8-byte stores in c18–c20 and a 4-byte store in c21.)

## Retracted claims and reasons

- `a44` — `Polygon` with `32: pts: Point[8]`: NOGOOD n1, raw `+40` access fell inside the array field. Replaced with explicit coordinate fields so `+32`/`+40` are field boundaries.
- `a59` — `?T208 = Polygon`, retracted with `a44` and re-claimed against the fixed declaration.
- `a78` — `?T154 = i64`: NOGOOD n2, binary performs a 4-byte store at `401a1f`.
- `a82`, `a83`, `a84`, `a85` — per-parameter attempts on the shared `?T154` web: NOGOOD n3/n4, the shared web cannot be a single scalar because its members are used at both 4 and 8 bytes.
- `a86` — `type(v39 of sub_40189f) = ptr Circle`: NOGOOD n5/n6/n7, `?T147` is one shared allocation pointer web, so it cannot be `Circle` (c19/c20 access `+32`/`+40`, c21 writes 4 bytes at `+24`).
- `a88` — `?T147 = GenericObj` with `24: i64`: NOGOOD n8, conflicts with the 4-byte store at `401a1f`. Resolved with the nested `Half` representation.

## Holes still open

None. All holes are closed and all 23 functions are complete.
