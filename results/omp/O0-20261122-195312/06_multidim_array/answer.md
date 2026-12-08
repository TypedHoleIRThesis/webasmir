All seven functions are complete, with zero open holes and no contradictions (no NOGOODs, no retractions).

## Structs declared

```c
struct Item {                 // 4 bytes, align 2 — element of Grid.items
    u8  val;                  // 0   (i*j % 6 + 1)
    u8  cls;                  // 1   (0 / 1 / 2 from |i| vs 3)
    u16 code;                 // 2   (i - j + 10*val)
};

struct Grid {                 // 1084 bytes, align 4 — global @0x404080
    i8   name[16];            // 0     (strncpy 15 bytes)
    Item items[64];           // 16    (v320 = a0+((i*8+j)+4)*4)
    i32  cube[3][8][8];       // 272   (768 bytes)
    f32  w[3][3];             // 1040  (0.5f / 0.0625f constants)
    u8   mask[8];             // 1076  (bit set when item.val != 0)
};

struct Stats {                // 968 bytes, align 8 — global @0x4044c0
    u16 a, b, c, d;           // 0,2,4,6 (values 2,3,4,5)
    u64 vals[120];            // 8     ([2][3][4][5] = 120, sum/7 stored)
};

struct StrTab {               // 216 bytes — global @0x4048a0
    i8  names[6][32];         // 0     (snprintf "%..." 32-byte slots)
    i32 lens[6];              // 192   (strlen results)
};
```

## Final signatures

| fn | signature |
|----|-----------|
| `init_grid` (c1, 0x401166) | `void init_grid(struct Grid *a0, char *a1)` |
| `sum_rows` (c2, 0x4013ea) | `int sum_rows(int (*a0)[8], int a1)` |
| `stencil_grid` (c3, 0x401447) | `void stencil_grid(struct Grid *a0, int a1, int (*a2)[8])` |
| `init_stats` (c4, 0x401598) | `void init_stats(struct Stats *a0)` |
| `sum_stats` (c5, 0x4016c5) | `void sum_stats(struct Stats *a0)` |
| `init_strtab` (c6, 0x401788) | `void init_strtab(struct StrTab *a0)` |
| `main` (c7, 0x401818) | `int main(void)` |

## Key inference evidence
- **Grid/Item**: `memset(a0,0,1084)` bounds the object; the `ptr#d2` element web showed `{0:1B,1:1B,2:2B}` → `Item`; `cube` and `w` offsets/sizes fit exactly to 1084.
- **Stats**: `ptr#d10` layout (four u16 at 0..7) plus the `store[8]` at `a0 + idx*8 + 8`, `idx` spanning `[2][3][4][5]` = 120 → `u64 vals[120]`; c5's `load[8]` sum then resolved to `a0->vals[...]` under the `ptr Stats` binding.
- **Double arithmetic**: the 256-bit masked words are WebIR's encoding of `movsd` double ops (`v105 = 0x401c000000000000` = 7.0), which fixed `?T92/?T110..?T112 = f64` and `?T168 = f64` (confirmed by `movsd xmm5, qword ptr [rip+…]`).

## Retracted claims
None.

## Holes still open
None — every function reports `complete`, and `list_nogoods` is empty.

One low-confidence choice worth flagging: `?T178` (the 8-byte `stack[-296]` variadic argument printed by main) was typed `f64`; it is a genuine `⊤` in the IR, so this reflects the `movsd`/8-byte-print convention rather than a certified type.
