## Summary

### Structs declared
- **Node** (size 48): `0: name: i8[3]`, `4: label: i8[15]`, `24: val: u64`, `32: extra: u64`, `40: kind: u32`
- **Edge** (size 16): `0: to: u16`, `2: weight: u16`, `4: extra: u32`, `8: next: ptr Edge`
- **EdgeRec** (size 12): `0: from: u16`, `2: to: u16`, `4: weight: u16`, `8: dist: u32`
- **Graph** (size 1544): `0: nodes: Node[12]`, `576: heads: ptr Edge[12]`, `672: adj: u16[144]`, `960: recs: EdgeRec[48]`, `1536: n_nodes: u16`, `1538: n_edges: u16`
- **DistState** (size 144): `0: dist: i32[12]`, `48: prev: i16[12]`, `72: visited: u8[12]`, `84: queue: u16[24]`, `132: head: i32`, `136: tail: i32`, `140: count: i32`

### Final signatures
| fn | signature | status |
|---|---|---|
| c1 `add_node` | `(g: ptr Graph, name: ptr i8, label: ptr i8, val: u64, extra: u64, kind: u32) -> u16` | **complete** |
| c2 `add_edge` | `(g: ptr ?T14, from: u16, to: u16, weight: u16, cost: u32) -> void` | 1 open hole (`?T14`) |
| c3 `add_undirected_edge` | `(g: ptr ?T14, u: u16, v: u16, weight: u16, cost: u32) -> void` | 1 open hole (`?T14`) |
| c4 `init_dist` | `(s: ptr DistState, n: u16) -> void` (arity claim 3, 3rd arg never materialized) | 1 open hole (`?T53`) |
| c5 `bfs` | `(g: ptr Graph, start: u16, s: ptr DistState) -> void` | **complete** |
| c6 `dfs` | `(g: ptr Graph, u: u16, s: ptr DistState, depth: i32) -> void` | 1 open hole (`?T116`) |
| c7 `dijkstra` | `(g: ptr Graph, start: u16, s: ptr DistState) -> void` | 2 open holes (`?T124`, `?T161`) |
| c8 `print_path` | `(g: ptr Graph, s: ptr DistState, node: u16) -> void` | 2 open holes (`?T167`, `?T174`) |
| c9 `print_graph` | `(g: ptr Graph) -> void` | 1 open hole (`?T188`) |
| c10 `free_graph` | `(g: ptr Graph) -> void` | 1 open hole (`?T223`) |
| c11 `main` | `() -> i32` | 2 open holes (`?T244`, `?T269`) |

### Retracted claims and why
- **a7 / a25** (`?T1 = Graph`): a7 was retracted only to isolate the `?T14` clash; re-asserted as a25 (active).
- **a8 / a24** (`?T14 = Graph`): NOGOOD — c2's 2-byte `n_edges` load at +1538 is coalesced into SSA web w41 with the computed `EdgeRec*` pointer, so the open layout records pointer kind at 1538; a concrete `u16` field conflicts.
- **a22 / a23** (`GraphB`, `?T14 = GraphB`): NOGOOD — omitting the +1538 field makes it padding while the binary explicitly accesses +1538.
- **a26** (`GraphP` with `ptr EdgeRec` at 1538): NOGOOD — pointer field at 1538 is unaligned/overruns size 1544, confirming no pointer can live there.
- **a48** (`type(v188 of c7) = i16`): NOGOOD — 4-byte dist accesses share the coalesced web.
- **a49** (`type(v188 of c7) = i32`): NOGOOD — 2-byte stack stores share the same web. The `[2/4]` web genuinely mixes widths, so no concrete type fits.

### Holes still open (nothing well-founded to claim)
- **`?T14`** (c2, c3): the graph pointer itself is unambiguously the Graph object, but c2's coalesced load/pointer web at +1538 makes the struct equivalence reject.
- **`?T124`** (c7): coalesced 2-byte/4-byte web (`v188`/`v189`); both `i16` and `i32` are refuted by the binary.
- **Unconstrained `[?,?,⊤]` flag/self-phi webs**: `?T53` (c4), `?T116` (c6), `?T161` (c7), `?T167`/`?T174` (c8), `?T188` (c9), `?T223` (c10), `?T244`/`?T269` (c11). These are loop-condition/register-flag artifacts with no access premises and no C-level type evidence.

Active nogoods: none. `add_node` and `bfs` pass `complete`; all other holes are either machine-refuted (`?T124`) or co-generation artifacts/pointer-coalesced webs (`?T14`, flag self-phis).
