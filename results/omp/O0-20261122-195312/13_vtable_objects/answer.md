All 22 functions are now complete (0 open holes) with no active NOGOODs. Final report:

## Structs declared

| Struct | Layout | Origin |
|---|---|---|
| `VTable` | `{0: f0..40: f5 : ptr void}` size 48 | c21 calls slots +8/+16/+32, c22 slots +24/+40 |
| `Shape` | `{0: vptr: ptr VTable; 8: id: i32; 12: name: i8[12]}` size 24 | c16 stores vptr, id, memsets/strncpy name |
| `Circle` | `Shape` + `{24: radius: f64}` size 32 | c17 `calloc(1,32)`, c1 `pi·r²`, c2 `2πr` |
| `Rect` | `Shape` + `{24: w: f64; 32: h: f64}` size 40 | c18 `calloc(1,40)`; c6 `2(w+h)`, c7 scales w,h |
| `Box3` | `Shape` + `{24: x; 32: y; 40: z : f64}` size 48 | c19 `calloc(1,48)`; c13 reads z, c5 reads y |
| `Point` | `{0: x: f64; 8: y: f64}` size 16 | c9/c10/c11 `(i+2)*16` elements with +0/+8 |
| `Vec` | `Shape` + `{24: n: i32; 32: items: Point[8]}` size 160 | c20 `calloc(1,160)`, count ≤ 8, 16-byte pairs |
| `ObjHdr2` | `{0: vptr; 8: id; 12: name; 24: payload: i32[2]; 32: d1: i64; 40: d2: i64}` size 48 | shared constructor web `?T117` (see retractions) |

(`Obj`/`ObjHdr` were exploratory declarations, superseded by `ObjHdr2`; they were never assigned to a hole and cause no contradiction.)

## Final signatures

```
main                void→i32  main(void)
process_objects     void     process_objects(ptr ptr Shape, i64)
shape_init          void     shape_init(ptr ObjHdr2, ptr VTable, ptr i8)
new_circle          void     new_circle(ptr i8)
new_rect            void     new_rect(ptr i8)
new_box             void     new_box(ptr i8)
new_vec             void     new_vec(ptr f64, i32[2], ptr i8)
shape_destroy       void     shape_destroy(ptr void)
circle_area         f64      (ptr Circle)
circle_perimeter    f64      (ptr Circle)
circle_scale        ptr Circle  (ptr Circle)   [factor in xmm0]
circle_print        i32      (ptr Circle, ptr i8, u64)
rect_perimeter      f64      (ptr Rect)
rect_scale          ptr Rect    (ptr Rect)     [factor in xmm0]
rect_print          i32      (ptr Rect, ptr i8, u64)
box_helper          void     (ptr Box3)
box_measure         f64      (ptr Box3)
box_print           i32      (ptr Box3, ptr i8, u64)
vec_cross_sum       f64      (ptr Vec)
vec_path_length     f64      (ptr Vec)
vec_scale           i32      (ptr Vec)         [factor in xmm0]
vec_print           i32      (ptr Vec, ptr i8, u64)
```

## Retracted claims

- **a3** `?T117 = Shape` — NOGOOD n1–n3: derived constructors access +24..+48 through the same web; Shape (24 B) too small.
- **a5** `?T117 = Obj` (i64 at 24) — NOGOOD n4: c20's `mov dword [rax+0x18]`, a 4-byte store vs an 8-byte field.
- **a29** `type(param 2 of c20) = i32` — NOGOOD n5: the count value flows into the +24 payload, also written as 8-byte doubles.
- **a134** `?T125 = i32` — NOGOOD n6: same 4-vs-8-byte clash at +24.
- **a133** `?T117 = ObjHdr` — retracted deliberately (not contradictory) to try the `i32[2]` payload that yielded `ObjHdr2`.

## Still open

None. The only structural compromise is the polymorphic constructor web `?T117`, which the binary forces to be written as a 4-byte int count (c20) and as 8-byte doubles (c17–c19) at the same +24 offset; since no union type exists in the claim language, it is modelled as an `i32[2]` payload (`ObjHdr2`). Consequently `new_vec`'s second parameter is typed `i32[2]` rather than plain `int` — the engine will not accept `i32` there without re-opening that contradiction.
