## Summary

### Struct declarations (all accepted, no active NOGOODs)

| Struct | Layout | Size |
|---|---|---|
| `Vertex` | `0: name u8[4]; 4: desc u8[16]; 24: a u64; 32: b u64; 40: c u32` | 48 |
| `AdjNode` | `0: dst u16; 2: w1 u16; 4: w2 u32; 8: next ptr AdjNode` | 16 |
| `Edge` | `0: from u16; 2: to u16; 4: a u16; 8: w u32` | 12 |
| `DState` | `0: dist i32[12]; 48: prev u16[12]; 72: visited u8[12]; 84: queue u16[24]; 132: head u32; 136: tail u32; 140: count u32` | 144 |
| `Graph` | `0: v Vertex[12]; 576: adj ptr AdjNode[12]; 672: matrix u16[144]; 960: edges Edge[48]; 1536: nv u16; 1538: ne u16` | 1544 |

Non-aggregate scalars claimed: `?T2/?T3=ptr u8`, `?T4=u32`, `?T16=i32`, `?T17=u32`, `?T38=u32`, `?T45=DState`, `?T46/?T48=u16`, `?T66/?T71=u32`, `?T72=u16`, `?T103=u32`, `?T122=u64`, `?T130=i32`, `?T152=i32`, `?T129/?T131=u16`, `?T170=ptr Graph`, `?T171=u16`, `?T173=u32`, `?T184=ptr u8`, `?T236=i32`, `?T237=u32`, `?T261=ptr u8`, `?T271=i32`, `?T279=u32`, `?T192/?T198/?T202/?T222/?T242/?T256/?T284=u16`, `?T219/?T233=u64`, plus all stack-frame/flag pseudo values (`?T5,?T18,?T44,?T47,?T56,?T59,?T104,?T121,?T125,?T168,?T172,?T175,?T182,?T196,?T232,?T235,?T254 = u8`).

Aggregate holes mapped: `?T1/?T15/?T58/?T102/?T124/?T191/?T221 = Graph`, `?T6 = Vertex`, `?T45 = DState`, `?T78/?T147/?T223/?T246 = AdjNode`.

### Final signatures
- `graph_add_vertex(c1) (ptr Graph, ptr u8, ptr u8, u32) → ?T12` — *ABI web merges a1/a2 into ptr Graph; ret = index web, open*
- `graph_add_arc(c2) (ptr Graph, ?T12, ?T12, i32, u32) → void`
- `graph_add_edge(c3) (ptr Graph, ?T12, ?T12, i32, u32) → void`
- `init_state(c4) (ptr DState, u16) → void`
- `bfs(c5) (ptr Graph, ?T12, ptr DState) → void`
- `dfs_visit(c6) (ptr Graph, ?T12, ptr DState, u32) → void`
- `dijkstra(c7) (ptr Graph, ?T12, ptr DState) → void`
- `print_path(c8) (ptr Graph, ptr DState, u16) → void`
- `print_graph(c9) (ptr Graph) → void`
- `free_graph(c10) (ptr Graph) → void`
- `main(c11) () → i32`

### Complete functions
`init_state`, `print_path`, `print_graph`, `free_graph` (verified via `complete`).

### Retracted claims
- `a15 ?T12=u16`, `a16 ?T12=i32`, `a97 ?T12=u64` — the index web carries 2-byte stores, 32-bit arithmetic and 8-byte widened/pointer uses, so no single width fits.
- `a14`, `a96 ?T19=AdjNode` and `a54 ?T35=Edge` — `graph_add_arc` stores the wide index web into the u16 endpoint fields, contradicting `u16`.
- `a53 ?T140=i32` — merged web has both 4-byte dist read and 8-byte widened counter.
- `a87 type(param 3 c1)=u32`, `a89 type(param 3 c2)=i32`, `a90 type(param 4 c2)=u32` — parameter type claims collapse through the merged ABI web and clashed with pointer/int class uses.

### Holes still open (not certifiable)
- `?T12` in `graph_add_vertex, graph_add_arc, graph_add_edge, bfs, dfs_visit, dijkstra, main` (merged 2/4/8-byte vertex-index web).
- `?T19`, `?T35` in `graph_add_arc` (same merged index web written into u16 endpoint fields).
- `?T140` in `dijkstra` (merged count/dist value web).

I also filed a tool report: the engine's ABI premises merge all live-in registers into every parameter's web, which prevents individually typing parameters and is the root cause of the untypeable index web.
