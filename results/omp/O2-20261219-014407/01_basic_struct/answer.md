## Summary

**Struct declared** (`a10`):
```c
struct Item {                    // size 112, stride of the 4-element stack array
    0:   id:   i64;              // store/load[8], value i*1000+1000
    8:   name: i8[24];           // strncpy(...,23), printed as %s
    32:  a:    i32;              // 4-byte, accumulated by sum_a
    36:  b:    i32;              // 4-byte, = 2*a, accumulated by sum_b
    40:  c:    i32;              // 4-byte, = i*i*1000, accumulated by sum_c
    56:  x:    i32;              // initialized 1000, then scaled /1000
    60:  y:    i32;
    64:  z:    i32;
    68:  tag:  i8[16];           // strncpy(...,15), printed as %s
    84:  c1_r: u8;  85: c1_g: u8;  86: c1_b: u8;  87: c1_a: u8;   // byte writes, value 255 at 87
    88:  c2_r: u8;  89: c2_g: u8;  90: c2_b: u8;  91: c2_a: u8;   // byte writes, value 255 at 91
    92:  p:    i32;              // 4-byte store, read as int in print loop
    96:  q:    i32;              // 4-byte store, read as int
    100: r:    u16;              // store/load[2]
    102: s:    u8;               // store[1]
    104: t:    i64;              // store/load[8], value i*250+500
};
```

**Final signature**: `fn main() -> i32` (0 params, returns 0; named `main`), `type(ret of c1) = i32`.

**Other accepted claims**: `?T1=i64`, `?T2=i32`, `?T3=i32`, `?T4=i32`, `?T5=i64`, `?T6=i32`, `?T8=i32`, `?T9=i32`, `?T12=u64`, `?T13=u8`, `?T33=i32`, `?T53=i32`, `?T58=i32`, `?T69=i32`, `?T70=i64`, `?T81=i64`; names `main`, `w5="i"`, `w6="sum_b"`, `w9="sum_a"`, `w10="sum_c"`.

**Claims retracted (why)**
- `a1`, `a2`, `a3`, `a5`, `a6` — first struct/binding attempts; rejected because the compiler-merged zero stores (16 bytes at 76, 8 bytes at 92) and loop-hoisted negative displacements did not match flat fields.
- `a4` — experimental nested `Pair`; replaced by the source-faithful flat `p`/`q` fields.
- `a7`, `a8` — `dead @40116f` (redundant 8-byte zero store at 92); E-Dead cannot be proved because the binary's CFG has loops (only acyclic code is encoded).
- `a9` — experimental loop `unwrap`; not proved (outside the rewrite library).

**Holes still open** (verified with `complete main`: 4 open holes, `list_nogoods` active: none):
- `?T7` — the 112-byte array-element aggregate at `&stack[-504]`. Its content is `struct Item`, but the engine keys layout on each SSA pointer's raw displacement: the loop-hoisted pointer `v155 = v357 + 112` is used with `-80` and `-56` (physically fields 32 and 56), which no struct can declare (negative field offsets are rejected), and the merged zero stores are 16/8 bytes wide while their real leaves are at 84–91 and 92/96. Binding `?T7 = Item` is therefore NOGOOD.
- `?T68` — the same data viewed through `&stack[-496] = Item + 8` (the address of `name`). Its layout is the Item layout shifted by 8 (`-8, 24, 28, 32, 48, 52, 56, 76, 84, 92, 94, 96`) plus raw loop-hoisted offsets `-35,-34,-33,-24`; no struct declaration can express the negative base shift, so it cannot be bound to `Item` or a shifted struct.
- `?T10`, `?T91` — class-`⊤` holes not attached to any displayed value and with no premise-level evidence; left open.

**Verification run after last edit**: `list_nogoods(active_only=true)` → `none`; `list_holes()` → only `?T7, ?T10, ?T68, ?T91`; `complete main` → `not complete: 4 open hole(s): ?T7; ?T10; ?T68; ?T91`; draft `D2` closed without record.
