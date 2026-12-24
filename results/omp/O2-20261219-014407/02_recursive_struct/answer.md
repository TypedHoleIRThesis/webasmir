All eight functions are complete, with no open holes and no active contradictions. Here is the recovery summary.

## Structs declared

**`Node`** — size 96, align 8 (allocated by `calloc(1, 96)` in `node_create` and in `main`):

| offset | field | type | evidence |
|---|---|---|---|
| 0 | `name` | `i8[32]` | `strncpy(v, name, 31)`; target of `strcmp` |
| 32 | `kind` | `i32` | compared to 1/2/3; 4-byte stores/loads |
| 36 | `score` | `i32` | 420/493, printed as integer |
| 40 | `weight` | `i64` | `store[8]`, summed by traversals |
| 48 | `parent` | `ptr Node` | walked by `format_path` |
| 56 | `child` | `ptr Node` | first-child link used by all traversals |
| 64 | `last_child` | `ptr Node` | tail-child link in `main`'s insertion |
| 72 | `next` | `ptr Node` | sibling link |
| 80 | `prev_link` | `ptr ptr Node` | stores `&node->next` / `&parent->child` |
| 88 | `found` | `ptr Node` | result of `find_node(v104)` in `main` |

**`Stats`** — size 32, align 8 (stack slot `stack[-344]`, 32 bytes before the `i8` name buffer at `stack[-312]`):

| offset | field | type |
|---|---|---|
| 0 | `count_kind1` | `i32` |
| 4 | `count_kind2` | `i32` |
| 8 | `count_kind3` | `i32` |
| 12 | `pad0` | `i32` |
| 16 | `weight_sum` | `i64` |
| 24 | `max_depth` | `i32` |
| 28 | `pad1` | `i32` |

## Final function signatures

- `main` (`#c1`, `sub_4010d0`) → `i32`
- `collect_stats` (`#c2`, `sub_401600`) `(ptr Node root, i32 depth, ptr Stats stats)` → `i64`
- `node_create` (`#c3`, `sub_401670`) `(ptr i8 name, i32 kind, i64 weight)` → `ptr Node`
- `format_path` (`#c4`, `sub_4016d0`) `(ptr Node node, ptr i8 buf)` → `i32`
- `tree_weight_sum` (`#c5`, `sub_401760`) → `i64` *(claimed arity 2, param 1 `i64`, entry node pointer `?T30 = ptr Node`; the view still displays 0 surfaced params)*
- `print_tree` (`#c6`, `sub_401940`) `(ptr Node node, i32 depth)` → `i32`
- `free_tree` (`#c7`, `sub_401a50`) → `void` *(claimed arity 1 and param 1 `ptr Node`; view displays 0 surfaced params)*
- `find_node` (`#c8`, `sub_401c20`) `(ptr Node node)` → `ptr Node`

Parameter and function names claimed: `root`, `depth`, `stats`, `name`, `kind`, `weight`, `node`, `buf`.

## Claims retracted (and why)

- `a1`/`a2` — initial `Node` with two `i32` fields and `?T1 = Node`: NOGOOD `S-Clash` because the compiler merges kind+score stores into one 8-byte store at `@401243/@4012d1` and `@4012d1` (`i32` accessed as 8 bytes).
- `a3` — `32: kind: i32[2]`: rejected as aggregate vs int, plus `+36` fell inside the field.
- `a4` — `32: kind: i64`: rejected by the 4-byte loads/stores at `+32` and the `+36` access.
- `a5` — overlapping `kind`/`score`/`raw` fields at 32: rejected by `K-Struct` overlap; this stale exploratory claim also caused a later spurious clash (`n10`) until retracted.
- `a6` — `?T17 = i32`: same merged 8-byte store clash.
- `a7`/`a8`/`a9` — exploratory nested `Pair` struct, `Node` with `Pair` at 32, and `?T1 = Node`: draft submit still produced `n9` ("Pair is agg but binary uses it as int") at the merged stores; the expression language lacks member access, aggregate casts, compound literals and string literals, so the store value could not be rewritten as an aggregate. Also confirmed no field declaration can simultaneously satisfy both the 4-byte and 8-byte accesses at offset 32.
- `a62` — `type(param 2 of c5) = ptr Node`: naming `ptr Node` while `?T1` was still open re-triggered the same merged-store conflict (`n11`); retracted and replaced by `?T30 = ptr Node`. After the remaining claims, the engine itself resolved `?T1` to `Node` consistently with no contradiction.

## Holes still open

**None.** `list_holes` reports no open holes, every function reports `complete`, and `list_nogoods` is empty.

Notes on the two merged stores at `@401243`/`@4012d1`: they write `0x1a400000001`, i.e. `kind = 1, score = 420`; the views now render them as plain `store[8](node + 32)` over the two adjacent `i32` fields. Two unused zero lets (`@4013d3`, `@4013d8`) were hidden with `dead` and their otherwise unconstrained holes (`?T7`, `?T8`) typed as `i32` (unsuffixed C literal `0`).
