All seven functions are complete with no open holes and no active NOGOODs.

## Structs declared

```c
struct Cell  { uint8_t ch; uint8_t kind; uint16_t val; };            // size 4
struct Grid  {                                                       // size 1084
    uint8_t  name[16];      // +0    title, memset/strncpy'd in init_grid
    Cell     cells[64];     // +16   8x8 cell records
    int32_t  mat[3][8][8];  // +272  3 slices of 8x8, summed / convolved
    int32_t  weights[3][3]; // +1040  convolution kernel (8 at [1][1])
    uint8_t  mask[8];       // +1076  one bitmask byte per row
};
struct Tensor {                                                      // size 968
    uint16_t d0, d1, d2, d3;            // +0,+2,+4,+6  (set to 2,3,4,5)
    int64_t  data[2][3][4][5];          // +8   strides 60,20,5,1
};
struct Strings {                                                     // size 216
    uint8_t  text[6][32];   // +0    snprintf rows
    int32_t  lens[6];       // +192  strlen of each row
};
```

The three globals in `main` are therefore `Grid` at `0x404060`, `Tensor` at `0x4044a0`, and `Strings` at `0x404880` (with `0x404860 = &Tensor.data[119]`).

## Final function signatures

| fn | address | signature |
|---|---|---|
| `init_grid` (c1) | 0x401166 | `void init_grid(Grid *g, char *title)` |
| `sum_rows` (c2) | 0x4013e6 | `int32_t sum_rows(int32_t *rows, int32_t nrows)` |
| `convolve` (c3) | 0x401443 | `void convolve(Grid *g, int32_t slice, int32_t *out)` |
| `init_tensor` (c4) | 0x401571 | `void init_tensor(Tensor *t)` |
| `tensor_sum` (c5) | 0x4016ac | `int64_t tensor_sum(Tensor *t)` |
| `make_strings` (c6) | 0x40174d | `void make_strings(Strings *s)` |
| `main` (c7) | 0x4017de | `int32_t main(void)` |

Other holes closed: all loop counters / offsets as `i32`; `v45`/`v66` (`?T21`/`?T31`) as `u8` cell fields; `?T32` as `i32`; `?T129` as `i64` (operand of the signed 64-bit division sequence); `?T154` as `i64` sum; `?T78`/`?T225` as `i32` returns; the three anonymous 4-byte stack slots read in `main` (`?T207`–`?T209`) as `i32` (the printed corners of the `convolve` 8x8 output); the two unused stack-address locals (`?T3`, `?T124`) as `ptr u8`; the printf character `v27` as `i32` (C variadic promotion).

## Retractions

- **a31** `declare struct Tensor { 0: dims: u16[4]; 8: data: i64[2][3][4][5] }` — NOGOOD n1–n4: the binary does scalar 2-byte accesses at offsets 0, 2, 4, 6 (witnesses `mov word ptr [rax],2`, `[rax+2]`, `[rax+4]`, `[rax+6]`), which conflict with a `u16[4]` array field ("inside field dims"). Replaced by a33 with four individual `u16` fields.
- **a32** `?T123 = Tensor` — retracted only because it depended on a31; reissued as a34 against the corrected declaration (accepted).

## Holes still open

None — `list_holes` reports no open holes; every function passes `complete`.
