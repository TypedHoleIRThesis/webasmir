## Recovered types

The binary is a 7-entry state-machine table (`Transition[7]` per state, stride 168 bytes from `0x402460`), driven by `sub_401420`, with handlers and printing in `sub_401560`. The shared state object is 104 bytes; the bytes at offsets 72..103 are an untagged state-dependent payload (the engine cannot express C unions, so the different payload views were typed as separate nested views).

### Structs declared (active)

```c
struct Transition {
    0:  next:     i32;   // next-state index
    8:  callback: ptr void; // called as fn(machine, input)
} size 24;

struct HalfA { 0: a: i32; 4: b: i32 } size 8;
struct HalfB { 0: c: u16; 2: d: u8; 3: pad: u8[5] } size 8;
struct P16   { 0: lo: HalfA; 8: hi: HalfB } size 16;

struct Dword92     { 0: v: u16; 2: b: u8; 3: pad: u8 } size 4;
struct Unaligned4  { 0: b: u8[4] } size 4;   // 4-byte store at offset 99 (not 4-aligned)
struct Tail16 {
    0:  a:   i32;
    4:  d92: Dword92;   // u16 @92 / u8 @94 overlay vs 4-byte word @92
    8:  e96: u16;
    10: f98: u8;
    11: g99: Unaligned4;
    15: h103: u8;
} size 16;

struct MachineN {
    0:  id:         i32;
    28: state:      i32;
    32: prev_state: i32;
    36: steps:      i32;
    40: skipped:    i32;
    44: counts:     i32[7];
    72: lo:         HalfA;   // state 1/2 & 3/4 view of 72..79
    80: hi:         HalfB;   // state 1/2 & 3/4 view of 80..87
    88: f88:        i32;
    92: f92:        u16;
    94: f94:        u8;
} size 104;

struct MachineViewA {      // sub_4012e0's state-1/2 payload view
    0: id: i32; 72: a: i32; 76: b: i32; 82: c: u8;
} size 104;

struct MachineView5 {      // sub_401350/sub_4013a0 view
    72: p: P16;
    88: tail: Tail16;
} size 104;
```

### Final signatures

| function | signature | status |
|---|---|---|
| `sub_401070` (#c1) | `i32 ()` | open holes (below) |
| `sub_4012e0` (#c2) | `void (ptr MachineViewA)` | complete |
| `sub_401310` (#c3) | `void (ptr MachineN)` | complete |
| `sub_401340` (#c4) | `void (ptr MachineN)` | complete |
| `sub_401350` (#c5) | `void (ptr MachineView5)` | complete |
| `sub_401370` (#c6) | `void (ptr ?T47)` | open holes |
| `sub_4013a0` (#c7) | `void (ptr MachineView5, i32)` | complete |
| `sub_4013e0` (#c8) | `void (ptr ?T54, i32)` | open holes |
| `sub_401420` (#c9) | `void (ptr MachineN, i32)` | complete |
| `sub_401560` (#c10) | `i32 (ptr MachineN)` | complete |

Key value types claimed: `?T17 = MachineN`; `?T22 = Transition`; `?T20/?T72 = ptr void` (callbacks); `?T75/?T80 = ptr i8` (state/input name tables); `?T1/?T18 = ptr i32` (input sequences); `?T21,i32`, `?T57,i32`, `?T58,i32`, `?T15/?T16 = i32`, `?T51/?T55 = i32`, `?T52 = u64`, `?T79 = u64`, `?T66 = i64`, `?T53 = i32`; returns of #c1/#c10 `i32`.

### Retractions

- `?T19 = StateEntry` / `?T19 = StateEntryB` — the 168-byte-stride traversal pointer is dereferenced at **-160** (`mov rdx,[rsi-0xa0]`), i.e. offset `+8` of the previous element; the engine does not normalize the interior offset and struct fields cannot have negative offsets.
- Overlap probe `OverlapTest` — K-Struct: fields may not overlap.
- `?T17 = {Machine}` variants — payload offsets were seen as padding, then single-size payload fields clashed with the 4- vs 8-byte views at 72/80.
- `?T25 = MachineN` -> `MachineViewA` — `HalfA` aggregate at 72 clashed with c2's 4-byte int store at 72.
- `?T47 = MachineView5`, `?T48 = i32/P16/u8[16]`, and the c8 `MachineView8*` / `Msg16*` / `?T54` attempts — all blocked by 16-byte stores the engine requires to be **class int** at offsets that also carry 4-byte views; `i128`/`u128` are class `agg`.

### Holes still open (3 functions; no active contradictions)

- **#c1 `sub_401070`**: `?T2`–`?T14` (13 unused `let` constants at `mov` immediates, values 0/1/2, with no size or use evidence in the view) and `?T19` (interior/one-past-end pointer to the 168-byte state table with `-160` access).
- **#c6 `sub_401370`**: `?T47` (parameter struct) and `?T48` (value hole) — both carry a `[4/16, int]` union of a 4-byte read and a 16-byte `movups` zero store at offset 72 (and similarly at 88); the language has no type that is both 16 bytes and class `int`.
- **#c8 `sub_4013e0`**: `?T54` (parameter struct) — offset 76 is a 16-byte constant store (`"peer reset"` bytes) with class `int`, while every 16-byte type available (`i128`, `u128`, structs, arrays) is class `agg`.

Checks run after the last edits: `complete` returned “complete” for `sub_4012e0, sub_401310, sub_401340, sub_401350, sub_4013a0, sub_401420, sub_401560` and reported only the holes above for `sub_401070, sub_401370, sub_4013e0`; `list_nogoods(active_only=true)` returned `none`.
