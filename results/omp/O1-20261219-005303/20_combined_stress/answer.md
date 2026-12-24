Recovered the types of `20_combined_stress.stripped` using `asmwebir`. Ten of eleven functions are complete; `node_append` and `item_new` retain one unresolvable hole (`?T7`) because the item id is genuinely accessed at both 1-byte and 4-byte sizes.

## Structs declared and bound

- **`Link`** (active): `{ 0: next: ptr Link; 8: prev: ptr Link } size 16` — the intrusive doubly-linked node at node+24 and item+56.
- **`Token`** (active, bound to `?T102` in `print_node`): `{ 0: a: u16; 2: b: u16; 4: data: u8[8] } size 12` — the `malloc(12)` token payload and the kind-3 item's +72 pointee.
- **`Entry`** (active, `?T84 = Entry`): `{ 0: key: ?T7; 8: item: ptr Opaque; 16: left: ptr Entry; 24: right: ptr Entry; 32: depth: i32 } size 40` — the 40-byte BST/tree node from `calloc(1,40)`.
- **`Pool`** (active, `?T106 = Pool`): `{ 16: next_id: ?T7; 20: total: i32 } size 24` — the root object holding the id counter and total counter.
- **`Node`** (declared but not bound): `{ 0: name: u8[16]; 16: a: u16; 18: b: u16; 20: c: u16; 24: items: Link; 40: count: i32; 48: parent: ptr Node; 56: first: ptr Node; 64: next: ptr Node; 72: tags: u8[24] } size 96` — the recovered 96-byte graph-node layout (name, three u16 values, list sentinel, count, parent/child/sibling pointers, 4×6 tag grid).

Because of web unification, two holes could not be bound to concrete declarations and were bound to opaque named types instead:
- **`?T2 = Opaque`** — the 96-byte item has union-like, overlapping accesses: offset 0 read as both 1 and 4 bytes, offset 42 a 4-byte magic at 2-byte alignment, offsets 72..83 toggled between an embedded `Token`, a `Token*`, a `Node*`, and mixed byte/word/dword writes, offset 80 mixed 1/2/4-byte, offset 88 code addresses stored as 8-byte qwords. No non-overlapping C struct declaration satisfies all accesses, and the engine rejects overlapping fields, unaligned scalars, and opaque/partial fields.
- **`?T1 = NodeBlob`** — this shared web hole contains both the 96-byte node allocation (`calloc(1,96)`) and the 12-byte token allocation (`malloc(12)`); the checker rejects every concrete size (both "size 96 but only 12 allocated" and mixed field accesses). `NodeBlob` records the type name as opaque.

## Final function signatures

| # | Name | Signature | Status |
|---|---|---|---|
| c1 | `node_append` | `void (ptr NodeBlob a0, ptr Opaque a1)` | 1 hole: `?T7` |
| c2 | `node_sum` | `i32 (ptr NodeBlob a0)` | complete |
| c3 | `eval_tokens` | `i32 (ptr Opaque a0)` | complete |
| c4 | `bst_insert` | `ptr Entry (ptr Entry a0, ptr Opaque a1, i32 a2)` | complete |
| c5 | `bst_print` | `void (ptr Entry a0)` | complete |
| c6 | `print_node` | `i32 (ptr NodeBlob a0, i32 a1)` | complete |
| c7 | `bst_free` | `void (ptr Entry a0)` | complete |
| c8 | `node_free` | `void (ptr NodeBlob a0)` | complete |
| c9 | `item_new` | `ptr Opaque (ptr Pool a0, ptr u8 a1, i32 a2, u64 a3)` | 1 hole: `?T7` |
| c10 | `node_new` | `ptr NodeBlob (ptr u8 a0, u16 a1, u16 a2, u16 a3)` | complete |
| c11 | `main` | `i32 ()` | complete |

## Claims retracted (and why)

- `?T20 = u8` (a1) — also the 8-byte token payload; conflicted with the 8-byte store at token+4.
- `?T7 = i32` (a4, a38, a70) — the id is also byte-read in `main` at `401cf6` (`movzx ecx, byte ptr [rbx]`), so a 4-byte scalar clashes; remains open.
- `?T1 = Node` (a8) and `?T1 = Obj` (a31/a32) — `?T1` is shared with the 12-byte token allocation and token field accesses, so concrete 96-byte struct/size checks fail.
- `Item` / `Item2` declarations and bindings (a9-a11, a14/a15, a27/a28) — overlapping/mixed-size accesses, unaligned magic at +42, code-pointer at +88, and opaque fields cannot be expressed.
- `type(v201 of main) = ptr Token` (a18), `?T102 = Token` via v201 (a24/a25), `type(v32 ...) = ptr Token` (a19), `type(v43...) = ptr u8` (a20) — these merged the Token web with the shared Node web and forced Node accesses through the 12-byte Token.
- `type(param 1 of node_append) = ptr ItemHead` (a40) and `ItemHead` decl (a39) — binding the shared item pointee to the prefix struct leaked pointer/class constraints across the web.
- `Entry.key = i32`, `Pool.next_id = i32` (a34/a35/a65/a66) — both are the same type variable as the mixed-size item id.
- Probe-only claims: `Probe`, `Probe2`/`Probe3`, `?T14 = bogus` (a12, a13, parser tests).
- `type(v150 of main) = ptr ItemView` (a69) — did not decouple the byte access.
- Earlier re-bindings `?T2 = Opaque` (a16 retracted during experiments, later re-claimed as a29) were superseded.

## Holes still open

- `?T7 :: [1/4, 1/4, int]` in `node_append` and `item_new` — the item id / BST key / pool next_id type. It is read/written as a 4-byte int in the graph construction and as a 1-byte tag compare in `main` (`0x401cf6`), i.e. a type-punned field that cannot be represented by a single scalar type in the claim language. Left open rather than making an unsupported claim.
