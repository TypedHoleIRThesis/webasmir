All work is complete: the single function has no open holes, no active nogoods, and `complete` reports `complete`.

## Structs declared (final, active)

| Type | Layout |
|---|---|
| `PairI32` (size 8) | `0: lo: i32; 4: hi: i32` |
| `Colors` (size 8) | `0..7: r,g,b,a,r2,g2,b2,a2: u8` |
| `Code16` (size 16) | `0: lo: i8[8]; 8: hi: i8[8]` |
| `Top` (size 16) | `0: colors: Colors; 8: xy: PairI32` |
| `RecTop` (size 112) | `0: id: i64; 8: name: i8[24]; 32: a: i32; 36: b: i32; 40: c: i32; 44: d: i32; 48: e: i32; 52: f: i32; 56: g: i32; 60: h: i32; 64: k: i32; 68: code: Code16; 84: top: Top; 100: flags: u16; 102: active: u8; 104: ts: i64` |

`?T1 = RecTop`. The read-side interior pointer `v22` (`&records[i].name`, base+8) was typed `ptr i8`, which resolved the `?T72` aggregate web (all print-loop accesses are byte offsets from the name field).

## Final function signature

`#c1 sub_401146() -> i32` — no parameters, returns `i32` (returns constant 0). Scalar holes resolved: `v3: i64`; `v1, v301: u32`; `v4, v6, v72, v19, v222, v302, v303, v304: i32`; `v121, v130, v139, v230, v239: i64`; `?T10, ?T95: i32` (unshown call-result holes). Struct field signedness was chosen from use: color bytes `u8`, flags `u16`, signed division/accumulator ints `i32`, 64-bit scaled products `i64`.

## Retracted claims and why

- **a1/a2** (first `Record` with `i8[16]` code, `u8[4]` color arrays, flat `i32` at 92/96): NOGOODs n1–n8 — accesses at +76, +85..+87, +89..+91 are interior to fields, and the 8-byte store at +92 clashes with `i32`.
- **a5/a6** (`dead @401264`, `dead @40126c`): NOGOOD n9/n10 — E-Dead cannot be proved because the statements are inside a loop (engine encodes only acyclic code).
- **a10/a11** (`Record` with nested `PairI32` directly at 92): NOGOOD n11 — `PairI32` is class agg but the binary uses +92 as int.
- **a12** (`Rec` with `i64` at 92): NOGOOD n12 — field not 8-aligned; a size-8 scalar cannot live at offset 92.
- **a13/a14** (`Rec2` with `i32[2]` at 92): NOGOOD n13/n14 — aggregate class and access +96 inside field.
- **a15** (`Rec5` with `u64` at 92): NOGOOD n15 — same alignment failure.
- **a16/a17** (`Exp` with flat `i32` x,y at 92/96): NOGOOD n16 — 8-byte zero store at +92 still clashes.
- **a18** (draft deletion of @40126c): NOGOOD n17 — same loop-limited E-Dead failure.
- **a19** (`Overlap` with overlapping fields): NOGOOD n18/n19 — the struct checker forbids overlapping fields.
- **a37** (`?T72 = RecTop`): NOGOOD n20–n23 — the view is anchored at `&name` (base+8), so accesses at −8 and +24 land outside/inside `name`.
- **a38** (`type(v22) = ptr RecTop`): NOGOOD n24–n27 — engine does not shift by the interior-pointer offset; resolved instead by typing `v22` as `ptr i8`.
- Parse-error probes (never recorded): `align 4`, `packed struct`, negative field offset.

## Holes still open

None.
