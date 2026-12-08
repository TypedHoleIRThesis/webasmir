All 11 functions are complete, with no open holes and no active contradictions.

## Recovered structs

```c
#define MAXV 12

struct Vertex {                 // 48 B, 8-aligned
    char name[3];               // 0
    char code[15];              // 4
    double x, y;                // 24, 32  (8-byte, class ⊤ in the binary)
    int population;             // 40      (0x1ba8140, 0x2719c40, … in main)
};

struct EdgeNode {               // 16 B, calloc(1,16)
    u16 to;                     // 0
    u16 cost;                   // 2   (u16 relaxation cost)
    u32 weight;                 // 4
    struct EdgeNode *next;      // 8
};

struct EdgeRec {                // 12 B, graph->edges[]
    u16 from, to, cost;         // 0, 2, 4
    u32 weight;                 // 8
};

struct Graph {                  // 1544 B @ 0x4050a0
    struct Vertex      nodes[12];   // 0
    struct EdgeNode   *adj[12];     // 576   (+(i+72)*8)
    u16                matrix[144]; // 672   [from*12+to]
    struct EdgeRec     edges[48];   // 960   (guard: n_edges < 48)
    u16                n_nodes;     // 1536
    u16                n_edges;     // 1538
};

struct Search {                 // 144 B traversal state
    i32 dist[12];               // 0     INF = 1000000
    u16 prev[12];               // 48    (i+24)*2
    u8  visited[12];            // 72
    u16 queue[24];              // 84
    i32 head, tail, count;      // 132, 136, 140
};

struct Qword { u32 lo, hi; };   // 8 B carrier used only for one dead merge
```

## Final signatures

| fn | signature |
|---|---|
| c1 `add_vertex` | `u16 add_vertex(Graph *g, u8 *name, u8 *code, i32 population)` |
| c2 `add_directed_edge` | `void add_directed_edge(Graph *g, u16 from, u16 to, u16 cost, u32 weight)` |
| c3 `add_edge` | `void add_edge(Graph *g, u16 u, u16 v, u16 cost, u32 weight)` (both directions; reverse gets cost+10, weight+25) |
| c4 `init_search` | `void init_search(Search *s, u16 n)` |
| c5 `bfs` | `void bfs(Graph *g, u16 start, Search *s)` |
| c6 `dfs` | `void dfs(Graph *g, u16 start, Search *s, i32 depth)` |
| c7 `dijkstra` | `void dijkstra(Graph *g, u16 start, Search *s)` |
| c8 `print_path` | `void print_path(Graph *g, Search *s, u16 target)` |
| c9 `print_graph` | `void print_graph(Graph *g)` |
| c10 `free_graph` | `void free_graph(Graph *g)` |
| c11 `main` | `i32 main(void)` |

## Retracted claims (all witnesses read)

| claim | reason |
|---|---|
| `?T12 = u16` | S-Clash n1/n2 — the index web is used in 4- and 8-byte arithmetic/casts |
| `?T12 = u64` | S-Clash n3/n4 — same web is also stored through 2-byte stores |
| `type(v60 of c1) = u16` | n5/n6 — same mixed-width register web |
| `?T140 = u64` | n7 — the dead merge also includes a 4-byte `dist` read |
| `?T140 = u32` | n8 — it also includes 16→64-zero-extended `n_nodes` loads |
| `type(v111 of c7) = i32` | n9 — register-web merges the 4-byte `dist` load with the count loads |

`?T12` (vertex-id web) and `?T140` (a dead merge of a `dist` load with zero-extended count loads) are register webs whose members are accessed at 2/4/8 bytes; no scalar satisfies all widths. `?T12` resolved automatically once `Graph`/`EdgeNode` field widths were fixed. `?T140` was closed with the 8-byte two-word carrier `Qword` (accepted: reads 4 B at +0, 8 B overall); it is an artefact of the lift, not a real source type.

## Holes still open
None — every function returns `complete`, `list_holes` is empty, and `list_nogoods` reports no active contradictions.
