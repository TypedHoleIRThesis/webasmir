All type-recovery work is done. Here is the summary.

## Structs declared

| struct | layout | evidence |
|---|---|---|
| `Cell` | `{0: a: u8; 1: b: u8; 2: c: u16}`, size 4 | `store[1]` at +0/+1, `store[2]` at +2, stride 4 in c1 |
| `Obj` | `{0: name: u8[16]; 16: cells: Cell[64]; 272: m3: i32[192]; 1040: f: f32[9]; 1076: mask: u8[8]}`, size 1084 | `memset(a0,0,1084)`, `strncpy(...,15)`, `(r*8+c+4)*4`, `(…+68)*4`, `(…+260)*4`, `mask[v308]`; global `0x404080` |
| `Mat` | `{0: hdr: u16[4]; 8: vals: u64[120]}`, size 968 | c4 writes 2,3,4,5 at 0/2/4/6, then `store[8]` at `8 + (r*60+r2*20+r3*5+c)*8`; global `0x4044c0` |
| `Strs` | `{0: text: u8[192]; 192: len: i32[6]}`, size 216 | c6 `snprintf(a0+i*32,32)` for i<6, `strlen` stored at `(i+48)*4`; global `0x4048a0` |
| `Raw8` | `{0: v: u64}`, size 8 | c7 8-byte aggregate at `stack[-296]` |

## Final signatures

- `c1 init_obj(a0: ptr Obj, a1: ptr u8) -> void`  ✔ complete
- `c2 sum_rows(a0: ptr i32, a1: i32) -> i32`  ✔ complete
- `c3 mul_blocks(a0: ptr Obj, a1: i32, a2: ptr i32) -> void`  — 1 residual hole
- `c4 fill_mat(a0: ptr Mat) -> void`  — 3 residual holes
- `c5 sum_mat(a0: ptr Mat) -> void`  ✔ complete
- `c6 fill_strings(a0: ptr Strs) -> void`  ✔ complete
- `c7 main() -> i32`  ✔ complete

## Claims retracted (with reason)
- **a6** — `?T1 = Obj` contradicted (a0 is a pointer, witness `memset@401187`); replaced by `?T1 = ptr Obj`.
- **a19** — `?T32 = u16` contradicted (witness `401283 movzx edx,al` / `4012a7 mov word [rax+2],dx`: the value is a 4-byte widened load, the store truncates); replaced by `?T32 = u32`.

No active contradictions remain (`list_nogoods` empty).

## Holes left open
- `mul_blocks`: `?T92`
- `fill_mat`: `?T110`, `?T111`, `?T112`

These four are compiler-generated **256-bit widening temporaries** (masked with 128/256-bit constants, `u256 ⟨Conv(256->128, …)⟩` in the IR) that feed a truncated `(u32)`/`(u64)` result. No C type in the claim grammar (`i8…u64`, `f32/f64`, pointers, arrays, structs) fits them, so I left them open rather than assert an unsupported width.
