## Summary

I recovered the types of `11_intrusive_list.stripped` (`c1 = sub_401090`, `c2 = sub_401770`). `c2` is complete; `c1` has 3 open holes that the engine's pointer-relative struct checker cannot satisfy.

### Structs declared (active)
```c
struct Link {            // 16 bytes, align 8  (a1)
    0: next: ptr Link;
    8: prev: ptr Link;
};
struct Node {            // 72 bytes, align 8  (a4)
    0:  id: i32;
    4:  name: i8[16];
    20: state: i32;
    24: link1: Link;
    40: link2: Link;
    56: priority: i32;
    64: time: u64;
};
```
Evidence: `calloc(1,72)` @40178e; stores at +0/+20/+24/+32/+40/+48/+56, strncpy 15 bytes at +4, 8-byte load/store at +64; sentinels are two 16-byte {next,prev} pairs in a 64-byte head area at `stack[-408]..stack[-344]`.

### Holes closed (besides the struct bindings)
- `?T34 = Node`, `?T59 = Node` (node-base views), `?T54 = Link`, `?T61 = Link`, `?T3 = Link` (list-link views)
- `?T1 = u64` (timestamp accumulator), `?T5 = i32` (processed counter), `?T16 = i32` (build index, cast to u32), `?T18 = u32`, `?T20 = u64` (8-byte fill pattern), `?T25 = u32`, `?T29 = u32`, `?T33 = u32`, `?T38 = u32`
- `?T48/?T49/?T51/?T52/?T53 = i32` (printf loop counts), `?T45 = ptr void` (indirect callback)
- `?T6/?T7/?T11/?T12/?T10/?T15 = i32` (zero temporaries in scheduler-init blocks), `?T8/?T13 = u64` (initial deadline constants 1030/1055), `?T9/?T14 = ptr void` (callback constant 0x401740)
- `c2` params: `a1 = i32`, `a2 = ptr i8`, `a3 = i32`; `c2` return stays the link pointer web.

### Final signatures
- `sub_401090() -> i32` (returns 0)
- `sub_401770(a0: ptr [node-web pointer], a1: i32, a2: ptr i8, a3: i32) -> ptr [node-web pointer]` (a0 is the 4-sentinel head array base; the 72-byte node link; complete)

### Retracted claims and reasons
- `a3 ?T2 = Link` — NOGOOD n1–n3: the binary accesses −40/−8/−4 relative to the link pointer (Entry's data/len/idx); a base-anchored `Link` has no such fields.
- `a5 ?T3 = Node` — NOGOOD n4–n8: at binding time the engine compared pointer-relative offsets (−40, −20, −16, −8, +8) directly against Node's base-anchored fields (link2's pointer is at Node+40, not Node+0).
- `a8` (Entry w/ `link: Link`) and `a9 ?T17 = Entry` — NOGOOD n11–n13: the engine treats the 16-byte `movups` zeroing at +0/+16/+32 as a 16-byte leaf-field access (rejecting u32/i8[16] fields at those offsets), and the store `@4012cd` `(v7+56)-16` is checked as Entry at −16, which no base-anchored struct can contain. Later draft experiments confirmed a nested-struct layout clears the field-type errors, but the −16 access is intrinsic to the loop's next-element pointer.
- `a10 ?T2 = Link` — NOGOOD n14: unifying the Entry-list link with the Node list's `Link` makes container-relative −8 conflict (Node's 8-byte `link1.prev` vs Entry's 4-byte `len`).
- `a12 ?T2 = LinkE` — NOGOOD n15–n17: same negative-offset padding problem; the Entry container must be bound first.
- `a13` overlapping-field Entry — K-Struct n18: fields `raw` and `idx` overlap.
- `a11` LinkE declaration — unused once the Entry binding was abandoned.

### Open holes (c1 only; `c1` not complete)
- `?T17` (the 56-byte stack entry base type): cannot be bound to a struct because the loop next-element pointer `v340 = v7+56` is dereferenced at `v340-16` (@4012cd), which the engine checks as a −16 offset of the bound element type; no non-negative-offset struct can satisfy it. Also, the compiler's 16-byte `movups` zeroing at +0/+16/+32 asks for a 16-byte-wide leaf field, which the claim type grammar has no scalar for.
- `?T2` (the Entry-list link pointer, `{0: ptr, ...}`, container offsets −40/−8/−4): blocked because its container `?T17` cannot be bound, so the negative offsets stay flagged as padding.
- `?T4` (the scheduler-link pointer, container offsets −8, +16): blocked because the link pointer points at the middle of the 48-byte stack job (job+8); binding `Job` (draft-tested) anchors at the pointer and rejects −8 and the 16-byte zeroing stores, and there is no separate hole for the job-base pointer to bind the container as `?T34 = Node` did for the heap nodes.

Everything else in the binary is claimed and consistent; no active NOGOODs remain.
