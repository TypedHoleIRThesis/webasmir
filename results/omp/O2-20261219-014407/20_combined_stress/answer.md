Recovered types via the `asmwebir` tool (all changes are claims; active NOGOOD set is empty, and `bst_insert`, `bst_walk`, `bst_free` report `complete`).

## Structs declared

| struct | layout | mapped hole |
|---|---|---|
| `ListHead` | `{0: next: ptr ListHead; 8: prev: ptr ListHead}` size 16 | used as link fields (group +24/+32, item +56/+64) |
| `Pair` | `{0: a: u16; 2: b: u16}` size 4 | `?T129 = Pair` |
| `Item` | `{0: id: i32; 4: name: u8[20]; 24: f1: u16; 26: f2: u16; 28: f3: u16; 32: value: u64; 40: f4: u16; 42: cur: u8[4]; 48: kind: i32; 56: next: ptr ListHead; 64: prev: ptr ListHead; 72: payload: ptr ?T4; 88: fn: ptr u8}` size 96 | `?T14 = Item` |
| `BSTNode` | `{0: key: i32; 8: item: ptr Item; 16: left: ptr BSTNode; 24: right: ptr BSTNode; 32: depth: i32}` size 40 | `?T6 = BSTNode` |
| `Registry` | `{0: head: u64[2]; 16: next_id: ?T8; 20: count: i32}` size 32 | `?T2 = Registry` |
| `Header16` | `{0: raw: u64[2]}` size 16 | `?T1 = Header16` |
| `Slots` | `{0: pad: u8[72]; 72: slot: u8}` size 73 | `?T11 = Slots` |
| `Group` | `{0: len: ?T29; 4: code: ?T33; 16: a: u16; 18: b: u16; 20: c: u16; 24: next: ptr ListHead; 32: prev: ptr ListHead; 40: count: i32; 48: parent: ptr Group; 56: first: ptr Group; 64: sibling: ptr Group}` size 96 | declared but **unmapped** (see open holes) |

## Scalar/pointer hole claims
`?T7=i32`, `?T18=i32`, `?T34=i32`, `?T3=i32`, `?T10=i32`, `?T19=i32`, `?T20=i32`, `?T38=i32`, `?T119=i32`, `?T120=i32`, `?T121=i32`, `?T132=i32`, `?T126=u16`, `?T99=u16`, `?T100=u16`, `?T101=u16`, `?T104=i32`, `?T105=u64`, `?T98=ptr i8`, `?T103=ptr i8`, `?T17=ptr i8`, `?T107=ptr u8`, `?T135=ptr u8`, `?T9=ptr u8`, `type(v26 of c6)=ptr ?T4`, plus return types: `ret(c1)=i32`, `ret(c8)=i32`, `ret(c9)=i32`.

## Final signatures

```
main() -> i32
group_add_item(group: ptr ?T4, item: ptr ?T5) -> ?T8
group_sum(group: ptr ?T4) -> i32
expr_eval(item: ptr ?T5) -> i32
bst_insert(node: ptr BSTNode, item: ptr Item, depth: i32) -> ptr BSTNode
group_new(name: ptr i8, a1: u16, a2: u16, a3: u16) -> ptr ?T4
item_new(reg: ptr Registry, name: ptr i8, kind: i32, value: u64) -> ptr ?T5
bst_walk(node: ptr BSTNode) -> i32
group_print(group: ptr ?T4, depth: i32) -> i32
group_free(group: ptr ?T4) -> void
bst_free(node: ptr BSTNode) -> void
```

Completion check: `bst_insert`, `bst_walk`, `bst_free` = `complete`; the rest remain incomplete only because of the open holes below.

## Retracted claims and why
- `a4`,`a5` — first `Item` declaration + `?T5=Item`: failed (`id` has a 1-byte read vs 4-byte write; payload overlaps at +76/+77/+78/+80/+81).
- `a6` — union-style overlapping `Item`: rejected (`fields overlap`, unaligned int fields at +42/+77/+81).
- `a11`,`a12` — `Registry` with `next_id:i32`: `i32` propagated into Item offset 0 and clashed with the 1-byte read (`n18`); re-declared `next_id` as `?T8` (`a13`,`a14`).
- `a43` — `?T33=u8`: same web is also written as an 8-byte qword at offset 4 (`n19`).
- `a48` — `?T29=u16`: same location is also written as 4 bytes (`n20`).
- `a50`,`a51` — `?T4=Group` and per-value typing of `v98`: `?T4` web also contains the 12-byte `malloc` expression object (`n21`,`n22`; a 96-byte struct cannot cover it).
- `a52` — `type(v222 of c1)=ptr void`: accepted but erased the Group structure by propagating `void` to the whole `?T4` pointee web; not source-supported, so retracted.
- `a81` — `arity c2=3`: no effect (callee reads only two params; the third call-site register is dead).

## Holes still open
- `?T4` (and `?T29`): the web merges the 96-byte `Group` nodes with the 12-byte expression buffer (`malloc(12)`), and offset 0 is read as 2 bytes vs written as 4 bytes; cannot be one struct/scalar.
- `?T5`: `Item` payload is a variant/union with overlapping unaligned accesses (+42, +76..+81) and offset 0 read 1B vs written 4B; a C `struct` cannot express it (and the engine has no `union`/packed declaration), so `Item` is mapped only to `?T14`.
- `?T33`: byte-sequence access at offset 4 (stride 1) vs 8-byte qword store at offset 4; no scalar fits.
- `?T8`: 1-byte read (`@4013a9`) vs 4-byte id write; no scalar fits.
- `?T125`: only definition in `group_print` (signed div/mod expression, unused in the view) with no binary constraints; left open rather than guessed.
