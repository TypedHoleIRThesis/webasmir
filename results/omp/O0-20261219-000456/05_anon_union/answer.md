## Summary

**Struct declared**
```
struct State {
    0:  regs: i32[8];   // 8 x 32-bit registers, offsets 0..31
    32: flags: u8;      // 1-byte bitfield storage (c3 byte masks: bit0 carry, bit1 zero, bit2 sign, bit3 cleared)
    36: ip: i32;        // c2 initializes 0x400500; c3/c4 increment by 4
    40: sp: i32;        // c2 initializes 0x7ffff000
    44: name: i8[12];   // char buffer whose address is passed to printf (%s)
} size 56               // memset(..., 0, 56) in c2
```
`?T3 = State`.

**Final function signatures**
| fn | address | signature | status |
|---|---|---|---|
| `#c1` `sub_401156` | @401156 | `void (ptr i8, i32)` | complete |
| `#c2` `sub_4011bd` | @4011bd | `void (ptr State, ptr i8)` | complete |
| `#c3` `sub_401241` | @401241 | `void (ptr State, i32, i32)` | complete |
| `#c4` `sub_401304` | @401304 | `void (ptr State, i32)` | complete |
| `#c5` `sub_401359` | @401359 | `i32 (void)` | not complete: 1 open hole `?T111` |

Other typed values: `v50 i32`, `v66 i32`, `v30 u16`, `v36/v38/v65/v67/v74 u16`, `v269 u8`, `v271 u64`, `v254/v256 i32`, `v175/v180/v185` unresolved; local stack bases `?T61/102/103/132/133 = u32`, `?T63 = u16`, `?T80/104..109 = u8`, `?T69/82 = u8`, `?T110 = i32`, `?T79 = u32`, `?T134/137 = i32`.

**Retracted claims and reasons**
- `?T62 = u16`, `?T111 = u32`, `v175 = u8` (twice): conflicting 1-byte vs 2-byte / 4-byte accesses to the same stack webs (`movzx byte` vs `mov word`/`mov dword`).
- `declare struct Flags {0: word: u32; 0: bytes: u8}`: NOGOOD K-Struct — overlapping fields are rejected; `declare union` and nested-union syntax are not accepted by the claim parser.
- `declare struct State32 {32: flags: u32}` + `?T3 = State32`: NOGOOD — c3 accesses offset 32 with 1-byte moves (`mov byte [rdx+0x20]`).
- `declare struct Flags {0: bits: u8} size 4`, `?T111 = Flags`, `?T111 = u8[4]`: NOGOOD — aggregate class where the binary requires an int-class type; struct-forwarding `State` with `Flags` failed the same way.
- `?T61 = u32` twice: temporarily retracted only as a dependency probe, then re-claimed (local at `&stack[-48]` holds the 32-bit `0xf8eded18` word).

**Open hole**
- `?T111 :: [1/4, 1/4, int]` in `sub_401359`: the storage at `State` offset 32 (`&stack[-88]`) is certified as accessed both as **1-byte bitfield bytes** (`movzx`/`mov byte` at @401530/@40153e/@40154c/@401558, plus c3's masks) and as a **4-byte word** (`mov eax, dword ptr [rbp-0x50]` at @401562, passed to printf at @401584). No scalar type of either size fits (each is contradicted by the other access), arrays/structs clash on class, and the type grammar has no union declaration. Left open rather than inventing a type the binary contradicts. No active nogoods remain.
