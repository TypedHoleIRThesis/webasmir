All 19 functions were analyzed; 18 are `complete`. The only remaining hole is `?T116`, which is genuinely ambiguous in the binary (the polymorphic offset-24 field is accessed as a 4-byte polygon count and as an 8-byte shape parameter), so I left it open.

## Structs declared

```c
struct Vtable {            // size 48, all 8-byte pointer slots
    0:  type_name: ptr i8; // %s type name
    8:  method8:  ptr void;// perimeter-like virtual
    16: method16: ptr void;// area-like virtual
    24: method24: ptr void;// scale virtual
    32: method32: ptr void;// to_string(obj, buf, size)
    40: method40: ptr void;// destroy virtual
};

struct Shape {             // size 24: common header observed via obj array element
    0:  vptr: ptr Vtable;
    8:  id:   i32;
    12: name: i8[12];
};

struct Circle {            // size 32
    0: vptr: ptr Vtable; 8: id: i32; 12: name: i8[12]; 24: r: i64;
};

struct Rect {              // size 40
    0: vptr: ptr Vtable; 8: id: i32; 12: name: i8[12];
    24: w: i64; 32: h: i64;
};

struct Box3 {              // size 48
    0: vptr: ptr Vtable; 8: id: i32; 12: name: i8[12];
    24: a: i64; 32: b: i64; 40: c: i64;
};

struct Polygon {           // size 160
    0: vptr: ptr Vtable; 8: id: i32; 12: name: i8[12]; 24: count: i32;
    32: c0: i64; 40: c1: i64; 48: c2: i64; 56: c3: i64;
    64: c4: i64; 72: c5: i64; 80: c6: i64; 88: c7: i64;
    96: c8: i64; 104: c9: i64; 112: c10: i64; 120: c11: i64;
    128: c12: i64; 136: c13: i64; 144: c14: i64; 152: c15: i64;
};

struct Point { 0: x: i64; 8: y: i64 } size 16; // declared, but superseded/unused:
// the binary's interior-pointer hole unified the +0 coordinate scalar with the
// element type, so Polygon uses explicit i64 coordinate slots instead.

struct DynObject {         // size 48: polymorphic object seen via pointer array
    0:  vptr: ptr Vtable;
    8:  id: i32;
    12: name: i8[12];
    24: payload: ?T116;    // 4-byte count OR 8-byte shape parameter
    32: p32: i64;
    40: p40: i64;
};

struct DynObjCtor2 {       // size 48: constructor-visible layout of ?T109
    0:  vptr: ptr Vtable;
    8:  id: i32;
    12: name_lo: i8[8];    // zeroed by 8-byte store at +12 / strncpy source
    20: name_hi: i32;      // zeroed by 4-byte store at +20
    24: payload: ?T116;
    32: p32: i64;
    40: p40: i64;
};

struct ObjSlot { 0: obj: ptr ?T148 } size 8; // object-pointer array slot
```

## Final function signatures

| fn | address | signature |
|---|---|---|
| c1 | sub_401186 | `(a0: ptr Circle) -> i64` |
| c2 | sub_4011b4 | `(a0: ptr Circle) -> i64` |
| c3 | sub_4011db | `(a0: ptr Circle, a1: i64) -> i64` |
| c4 | sub_401200 | `(a0: ptr Rect) -> i64` |
| c5 | sub_401228 | `(a0: ptr Rect) -> i64` |
| c6 | sub_401234 | `(a0: ptr Rect, a1: i64) -> i64` |
| c7 | sub_401276 | `(a0: ptr Polygon) -> i64` |
| c8 | sub_4012f6 | `(a0: ptr Polygon) -> i64` |
| c9 | sub_4013af | `(a0: ptr Polygon, a1: i64) -> i32` |
| c10 | sub_401415 | `(a0: ptr void) -> void` (free wrapper) |
| c11 | sub_401423 | `(a0: ptr Circle, a1: ptr i8, a2: u64) -> void` |
| c12 | sub_401455 | `(a0: ptr Rect, a1: ptr i8, a2: u64) -> void` |
| c13 | sub_40148a | `(a0: ptr Polygon, a1: ptr i8, a2: u64) -> void` |
| c14 | sub_4014bc | `(a0: ptr Box3, a1: ptr i8, a2: u64) -> void` |
| c15 | sub_4014f4 | `(a0: ptr DynObjCtor2, a1: ptr Vtable, a2: ptr i8) -> ptr DynObjCtor2` (base constructor) |
| c16 | sub_401535 | `(a0: ptr i64, a1: ?T116, a2: ptr i8) -> void` (polygon constructor; **incomplete, 1 hole**) |
| c17 | sub_4015b1 | `(a0: ptr ObjSlot, a1: i64) -> void` |
| c18 | sub_401671 | `(a0: ptr Box3) -> i64` |
| c19 | sub_4016ca | `() -> i32` (main) |

## Retracted claims (and why)

- `?T40 = Point`, `?T57 = Point`, `?T82 = Point` (a2–a4): NOGOOD n1–n3 — the interior-pointer hole unified its offset-0 coordinate scalar with the aggregate element type, so assigning `Point` made an aggregate used as an `int` at `4012b9`.
- `?T148 = Object` (a10): NOGOOD n4 — single `i64` at +24 conflicts with the 4-byte polygon-count access (`401879`).
- `?T148 = Shape` (a11): NOGOOD n5–n7 — size 24 does not cover derived fields at +24..+48.
- `?T38 = Polygon` with `pts: Point[8]` (a13): NOGOOD n8 — embedded point aggregate used as int.
- `Polygon` with `coords: i64[16]` (a27) and its assignment (a28, a30): NOGOOD n9 — array field at +32 was taken as the pointer element type and used as int; solved by explicit scalar `i64` coordinate fields.
- `?T116 = i32` (a81): NOGOOD n10 — unified with shared offset-24 field that also sees 8-byte stores in main (`4016ed`, `401723`, `401794`).
- `?T116 = i64` (a103): NOGOOD n13 — unified field also sees 4-byte accesses (`401561`, `401565`, `401879`). Left open.
- `?T123 = ptr ?T148` (a92): superseded (did not close the hole); replaced by `ObjSlot` declaration + assignment.
- `?T109 = DynObject` (a97): NOGOOD n11 — 4-byte store at +20 lies inside `name:i8[12]`; superseded by `DynObjCtor2`.
- `DynObjCtor` with `name_lo: i64` at +12 (a98): NOGOOD n12 — field at +12 not 8-aligned; replaced by `i8[8]` at 12 + `i32` at 20.

## Holes still open

- `?T116 :: [4/8, 4/8, int]` in `sub_401535` only. It is the shared payload type at object offset +24: a 4-byte `int` polygon count in one derived class and an 8-byte `i64` dimension in the others, merged because the constructor returns a common object pointer. No single scalar or struct type can satisfy both 4-byte and 8-byte integer accesses, so both `i32` and `i64` are refuted by the binary; it is left open rather than claimed falsely. No other open holes and no active NOGOODs remain.
