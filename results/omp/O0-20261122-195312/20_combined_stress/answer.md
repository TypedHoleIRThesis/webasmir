## Summary

I recovered the types of `20_combined_stress.stripped` through the asmwebir IR. No active NOGOODs remain.

### Structs declared
```
struct ListNode { 0: next: ptr ListNode; 8: prev: ptr ListNode } size 16
struct Node     { 0: kind: u16; 2: sub: u16; 16: a: u16; 18: b: u16; 20: c: u16;
                  24: links: ListNode; 40: refs: i32; 48: parent: ptr Node;
                  56: first_child: ptr Node; 64: next_sibling: ptr Node;
                  72: grid: u8[18] } size 96          // calloc(1,96)
struct Item     { 0: id: u32; 4: name: char[20]; 24: x: u16; 26: y: u16; 28: z: u16;
                  32: value: u64; 40: flags: u16; 42: code: char[4]; 48: tag: u32;
                  56: links: ListNode; 88: handler: u64 } size 96   // partial; ?T18 left open
struct BSTNode  { 0: key: u32; 8: item: ptr ?T18; 16: left: ptr BSTNode;
                  24: right: ptr BSTNode; 32: depth: u32 } size 40
struct Stats    { 16: next_id: u32; 20: count: u32 } size 32
struct VHeader  { 0: len: u16; 2: kind: u16 } size 4
```
Hole mappings: `?T1`,`?T3`,`?T91` = ListNode; `?T11` = Node; `?T85` = BSTNode; `?T13` = Stats; `?T110` = VHeader; `?T92`,`?T202`,`?T36` alias `?T18`.

### Final signatures
| fn | signature |
|---|---|
| c1 | `list_init(head: ptr ListNode) -> void` |
| c2 | `list_insert_before(pos: ptr ListNode, node: ptr ListNode) -> void` |
| c3 | `list_remove(node: ptr ListNode) -> void` |
| c4 | `node_create(name: ptr u8, a: u16, b: u16, c: u16) -> ptr Node` |
| c5 | `node_add_child(parent: ptr Node, child: ptr Node) -> ptr Node` |
| c6 | `item_create(stats: ptr Stats, name: ptr u8, kind: u32, value: u64) -> ptr ?T18` |
| c7 | `container_add_item` (3 args; void) |
| c8 | `container_remove_item(from: ptr Node, to: ptr Node, item: ptr ?T18) -> void` |
| c9 | `variant_create(data: ptr u8, len: u16, kind: u16) -> ptr Node` |
| c10 | `bst_insert(root: ptr BSTNode, item: ptr ?T18, depth: u32) -> ptr BSTNode` |
| c11 | `bst_find(root: ptr BSTNode, key: u32) -> ptr ?T18` |
| c12 | `bst_print_inorder(root: ptr BSTNode) -> void` ✅ complete |
| c13 | `bst_free(root: ptr BSTNode) -> void` ✅ complete |
| c14 | `node_total(node: ptr Node) -> i32` |
| c15 | `print_item(item: ptr ?T94, depth: u32) -> void` |
| c16 | `print_node_tree(node: ptr Node, depth: u32) -> void` ✅ complete |
| c17 | `eval_variant(item: ptr ?T18) -> i32` |
| c18 | `node_free(node: ptr Node) -> void` |
| c19 | `main() -> i32` |

### Key findings
- The first 16 bytes of `Node` are a union: a 16-byte name for tree nodes, but for the tag-3 variant blob they are `u16 len`/`u16 kind` (see `variant_create`). Hence the `kind/sub` fields at 0/2.
- `Node` is a 96-byte container with an embedded `ListNode` at +24 and a 3×6 byte grid at +72; `Item` is a separate 96-byte record whose embedded `ListNode` sits at +56.
- `Item+48` is a tag selecting how `Item+72..83` is interpreted.

### Retracted claims (and why)
- **Item as a flat struct** (several tries: `u32`@80, `ptr`@88, `u8[12]` raw, padding, byte-granular) — NOGOODs n1–n18: `Item+72…83` is a genuine C **union**: a tag-3 8-byte payload pointer versus tag0 u16/u16/byte/6-byte string, tag1 u16s, tag2 u32 and a byte array; `+80` is read/written as both 2 and 4 bytes. No flat field set can express that.
- **`?T12 = ptr Node`** (twice) — NOGOOD n24/n25/n28/n29: the value web merges Node-typed values with the integer grid indices, so declaring it as `ptr Node` clashes with the u16 accesses on Node. Left open.
- **`?T94 = ?T18`** — NOGOOD n26/n27: `print_item` reads `Item+72` at 2/4 bytes, conflicting with `?T18`'s 8-byte pointer view (same union).
- **`BSTNode` with `ptr Item`** — NOGOOD n19–n23: forced resolution of the unrepresentable Item union; re-declared with `ptr ?T18` (open hole) instead.
- **`Node` 72-byte version** — retracted (not a NOGOOD) to add the `grid: u8[18]` at +72 and size 96, matching `calloc(1,96)` and the 3×6 byte accesses in `container_add_item`/`container_remove_item`/`print_node_tree`.

### Holes still open (well-founded claims exhausted)
- `?T18` (Item) and `?T94` (print view): the tag-discriminated union cannot be expressed by the claim language.
- `?T12`: blocked by value-web unification.
- `?T113`, `?T143`, `?T196`, `?T215`: uninitialized/artifact values with no type evidence.
- Unused stack-frame temporaries `?T2, ?T4, ?T5, ?T10, ?T17, ?T34, ?T58, ?T80, ?T89, ?T96, ?T133`: `&stack[0]` values never dereferenced — no type evidence, so I left them open rather than guess.

Three functions (`bst_print_inorder`, `bst_free`, `print_node_tree`) are fully complete; the rest are blocked only by the Item union or by those untyped/unevidenced temporaries.
