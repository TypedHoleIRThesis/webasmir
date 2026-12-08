Done. Here is the final result.

## Structs declared

```c
struct Rec {            // 40 bytes, the element of the array-of-structs
    int32_t  x0, x1, x2, x3, x4, x5, x6;   // offsets 0,4,8,12,16,20,24
    float    weight;                        // offset 28 (stores 0x3f800000/0xbf800000 = ±1.0f)
    int32_t  score;                         // offset 32
    uint16_t code;                          // offset 36
    uint8_t  tag;                           // offset 38
    uint8_t  flag;                          // offset 39
} size 40;

struct SoA {            // 400 bytes, the struct-of-arrays transform
    int32_t  a0[12];   // 0
    int32_t  a1[12];   // 48
    int32_t  a2[12];   // 96
    int32_t  a3[12];   // 144
    int32_t  a4[12];   // 192
    int32_t  a5[12];   // 240
    int32_t  a6[12];   // 288
    int32_t  score[12];// 336
    uint8_t  tag[12];  // 384
    int32_t  count;    // 396
} size 400;

struct Result {         // 136 bytes, 17 f64 output fields
    double f0..f16;     // offsets 0,8,...,128
} size 136;
```

Evidence: `Rec` is written by `sub_401166` at 40-byte stride (store[4] at 0/4/8/12/16/20/24/32, store[2] at 36, store[1] at 38/39) and qsorted with element size 40; `SoA` is memset to 400 and filled/scattered by the field-array indices shown above; `Result` is written by `sub_401814`/`sub_401c97` as 17 consecutive 8-byte stores (double constants such as `0x3fe0000000000000` = 0.5 confirm f64).

## Final signatures

| fn | signature |
|---|---|
| c1 `sub_401166` | `void sub_401166(uint64_t *a0, uint64_t a1)` — 1 hole left (`?T3`) |
| c2 `sub_4014ce` | `void sub_4014ce(uint64_t *a0, uint64_t a1, struct SoA *a2)` |
| c3 `sub_4016f4` | `void sub_4016f4(struct SoA *a0)` |
| c4 `sub_401814` | `void sub_401814(struct Result *a0, uint64_t *a1, uint64_t a2)` |
| c5 `sub_401c97` | `void sub_401c97(struct Result *a0, double a1 … double a22)` (22 doubles = 17 output fields + loop temporaries) |
| c6 `sub_401e60` | `void sub_401e60(uint64_t *a0, uint64_t a1, uint8_t *a2)` |
| c7 `sub_40202e` | `void sub_40202e(double *a0, uint8_t *a1)` |
| c8 `sub_402122` | `int32_t sub_402122(void)` (main) |

The `uint64_t *a0/a1` record parameters are the engine's certified view: the same pointer web is exercised by `sub_402122`'s `rep movsq` (8-byte elements, stride 8) as well as by the 40-byte record addressing done through computed pointers typed `Rec *`.

## Claims retracted (all recorded, none deleted)

- **a8 `?T1 = Rec`** — NOGOOD n1: `rep movsq` at 0x402539 accesses 8 bytes at offset 0, incompatible with `Rec.x0` being 4 bytes. Replaced by `?T1 = u64` (a9), the qword-copy alias.
- **a11 `v384 = i32`** — NOGOOD n2: v384 is spilled/used as a qword (`mov qword ptr [rbp-0x10]`, 64-bit `sub`/`js`).
- **a21 `v384 = i64`** — NOGOOD n3: the same value is truncated into dword/word/byte stores (0x4011ad/0x40145f/0x4014b4). A single scalar type cannot satisfy both, so v384 stays open.
- **a19 `param 1 of c7 = f64`** — c7's `a0` is itself `ptr ?T299`; claiming the pointer as f64 wrongly unified the `Result` field web with the pointee variable. Replaced by `?T299 = f64` (a22), which fixed the pointee instead.

## Open hole

Only **`?T3` in `sub_401166`** remains. Its kind is `[4/8,4/8,int]` and the binary genuinely presents both an 8-byte witness (`mov qword [rbp-0x10]`, 64-bit arithmetic) and 4/2/1-byte witnesses (truncating stores into `Rec`); the two NOGOODs above show no scalar type in the IR can satisfy both, so it is left open rather than over-claimed. All other 7 functions report **complete** with no active NOGOODs.
