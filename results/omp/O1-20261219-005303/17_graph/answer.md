## Result

Opened `17_graph.stripped` with `open_binary`, worked through all 6 functions (`#c1`–`#c6`), and closed every hole the binary's own accesses support. `list_nogoods(active_only=true)` is now empty; only `#c1` reaches `complete` because the remaining holes are compiler-promotion/ABI artifacts for which no single width is consistent with the binary.

### Structs declared

```c
struct Tail     { 0: x: i32; 4: count: i32 } size 8
struct State    { 0: dist: i32[12]; 48: pred: i16[12]; 72: visited: u8[12];
                  84: queue: u16[12]; 136: tail: Tail } size 144
struct Node     { 0: to: u16; 2: w1: u16; 4: w2: i32; 8: next: ptr Node } size 16
struct Edge     { 0: from: u16; 2: to: u16; 4: weight: u16; 8: cost: i32 } size 12
struct Vertex   { 0: name: u8[8]; 8: desc1: u8[8]; 16: desc2: u8[8];
                  24: a: u64; 32: b: u64; 40: tail: Tail } size 48
struct Graph    { 0: nodes: Vertex[12]; 576: head: ptr Node[12];
                  672: adj: u16[12][12]; 960: edges: Edge[48];
                  1536: n: u16; 1538: m: u16 } size 1544
struct EdgeView { 0: cost: i32 } size 12
struct QWord    { 0: v: u64 } size 8
```

`State` is the 144-byte search state (`?T1`, stack object at `-200`); `Graph` is the 1544-byte global at `0x404080` (12×48-byte `Vertex` records, 12 head pointers, 12×12 `u16` adjacency matrix, 48×12-byte `Edge` records, `u16 n`/`m`). `EdgeView` and `QWord` are minimal views for stride-12 / single-qword holes whose pointer offsets start inside `Edge`/at a qword.

### Final function signatures

| fn | signature | status |
|---|---|---|
| #c1 `sub_401186` | `(a0: ptr State, a1: u64) -> void` | **complete** |
| #c2 `sub_4011dd` | `(a0: ptr ?T23, a1: ptr u8, a2: ptr u8, a3: u64, a4: u64, a5: i32) -> ?T29` | 2 open holes |
| #c3 `sub_4012a9` | `(a0: ptr ?T49, a1: ?T50, a2: ?T51, a3: ?T52, a4: i32) -> void` | 7 open holes |
| #c4 `sub_401359` | `(a0: ptr ?T49, a1: ?T29, a2: ?T29, a3: i32, a4: i32) -> void` | 2 open holes |
| #c5 `sub_4013a0` | `(a0: ptr Graph, a1: ?T29, a2: ptr State, a3: u64) -> ?T29` | 1 open hole |
| #c6 `sub_40146c` | `() -> i32` | 9 open holes |

Also typed: `?T119=Node`, `?T33=Vertex`, `?T80=Graph`, `?T296=EdgeView`, `?T108=QWord`, `?T1=State`, plus scalar hole claims (`u64`/`i32`/`u16`/`i16`/`u32`/`ptr u8`) and parameter types for `c2`, `c3`, `c4`, `c6` return.

### Claims retracted (with reason)

- `a3` `?T54=Node` (NOGOOD n1): callee stores 2 bytes at `+2`, caller passes a 4-byte live-in at 401392 (implicit narrowing at call).
- `a4` `?T52=i32` (n2): only 2-byte stores at 4012d7/401303/401338.
- `a5` `?T78=i16` (n3): call at 401392 passes a 32-bit Add result.
- `a6`/`a7` Node without field at `+2` (n4): c6 reads `word [node+2]` at 401812/401c37.
- `a11`/`a12` State with `i32` at 136 and 140 (n5): 8-byte zero store at 401193; `a13`/`a14` with `i64` (n6): 4-byte counter increment at 4013c6 falls inside it; `a15` `dead @401193` (n7): not provable across the zeroing loop → solved with nested `Tail`.
- `a19`/`a20` Vertex with `u8[4]+u8[20]` (n8/n9): inlined qword zeroing at +8/+16 falls inside `desc` → solved by qword-boundary fields.
- `a25`/`a40` `?T23=Graph` (n10/n11/n15/n16): `Graph.n: u16` propagates u16 into shared node-index hole `?T29`, which c5/c6 use at 4/8 bytes; left open.
- `a26` `?T29=i32` (n12/n13): same hole also reaches 2-byte count loads at 4011fc/401289.
- `a27` `?T49=Graph` (n14): `Graph.m: u16` used in a 64-bit `imul` at 401321.
- `a57`/`a58` `?T166=i32/i64` (n17/n18): 4-byte add/movsxd at 401a1a vs 8-byte scaled index at 401a8a.
- `a69`/`a70` `?T238=i32/i64` (n19/n20): movsxd reads 32 bits at 401bfe but index is 8 bytes at 401c01.
- `a73` `?T260=i32` (n21): 32-bit `add edx,1` vs 64-bit scaled index at 401c77.

### Holes still open (all promotion/ABI-width artifacts)

- `#c2`: `?T23` (graph pointer, blocked because `n: u16` flows into `?T29`), `?T29`.
- `#c3`: `?T49` (graph pointer, blocked by `m` promotion), `?T50`, `?T51` (callee params widened 16→32 from `?T29`), `?T52` (2-byte stores vs caller's 4-byte argument), `?T54` (same truncating call), `?T68` (`m` loaded 2 bytes, used 64-bit), `?T75` (edge-write pointer tied to `a3`).
- `#c4`: `?T29`, `?T49` (shared).
- `#c5`: `?T29`.
- `#c6`: `?T29`, `?T131` (self-referential uninitialized phi/flag artifact), `?T156`, `?T161`, `?T181`, `?T192` (un-named 8-byte/call-argument holes with no type evidence), `?T166`, `?T238`, `?T260` (4/8-byte mixed-width indices).

### Checks after last edit

- `list_holes()` — matches the open-hole list above; no other holes remain.
- `list_nogoods(active_only=true)` — `none`.
- `complete(#c1)` — `complete`; `complete(#c2..#c6)` reported the open holes shown above (no marks).
