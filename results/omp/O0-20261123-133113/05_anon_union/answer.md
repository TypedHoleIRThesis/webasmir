## Summary

**Struct declared (one data web, `?T4`, shared by c2–c5):**

```c
struct Rec {                 // size 56, align 4
    0:  arr:    i32[8];      // 8×4B, filled i→(i+1)*0x11111111
    32: flags:  u8;          // 1-byte bitfield storage (carry/zero/sign/overflow bits),
                             //   also read as the anonymous-union raw word
    36: count:  i32;         // init 0x400500, +=4 on each operation
    40: value:  i32;         // init 0x7ffff000
    44: name:   i8[12];      // address handed to printf as %s; fills 44..55
};
```
The `u32` first draft for offset 32 was retracted because c3 accesses it with `movzx/mov byte ptr [rdx+0x20]` (1-byte), so the union shadow is 1 byte.

**Final signatures**

| code | final signature |
|---|---|
| c1 `print_int` | `void print_int(ptr i8 fmt, i32 value)` — *a1's hole collapsed to `i32[8]` via web unification; binary accepts* |
| c2 `rec_init` | `void rec_init(ptr Rec r, ptr i8 label)` |
| c3 `rec_add` | `void rec_add(ptr Rec r, i32 dst, i32 src)` |
| c4 `rec_swap_halves` | `void rec_swap_halves(ptr Rec r, i32 idx)` |
| c5 `main` | `i32 main(void)` |

Types also fixed in `main`: `local_96: f64`, `local_24/local_20: u32` (two halves of the double union), byte/word views `?T85=u8`, `?T65=u32`, `?T67=u16`, `?T112=f64` (0x400921fb54442d11), `?T82=f64`, `?T115=ptr Rec`, `?T117=u32`, loops `i32`.

**Retracted claims (record kept):** each retraction was forced by an S-Clash witness:
- offset-32 `u32` field — 1-byte accesses.
- `?T68/?T92/?T116 = u64` — 4-byte vararg uses at `call 0x401050`.
- `?T68/?T92/?T116 = u32` — 8-byte zeros-extension (`movzx … byte`, `shr ax,7`) production.
- `?T68 = i32[2]` — aggregate class where the value is used as int.
- `?T68 = u64/i64` again after unification — same 4-byte clash.

**Completeness:** `print_int`, `rec_init`, `rec_add`, `rec_swap_halves`, `main` — four complete; `main` has **one open hole `?T68`**.

**Why `?T68` is left open:** `?T68`, `?T92`, `?T116` are one web (unified by claims a54/a55). The same IR value is produced by an 8-byte `movzx …→u64` / 64-bit mask chain (`shr ax,7` at 0x40139c/0x4013fa, `movzx eax, byte ptr [rbp-0x30]` at 0x401504) and consumed as a 4-byte integer printf argument (`call 0x401050`) and truncated to 2 bytes (`mov word ptr [rbp-6], ax`). Certified kind is `[4/8, 4/8, int]` — no concrete integer scalar is both 8 and 4 bytes, and any aggregate clashes with the int uses, so every candidate returns a NOGOOD. This looks like a lifter artifact where the source's explicit narrowing cast was folded into the same value; no well-founded type closes it, so it remains open. No active nogoods remain.
