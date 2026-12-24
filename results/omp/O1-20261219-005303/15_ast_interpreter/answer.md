## Summary

Opened `15_ast_interpreter.stripped` and recovered what the binary supports. **No active nogoods remain**; 9 of 14 functions are `complete`.

### Structs declared (active)

| Struct | Definition | Evidence |
|---|---|---|
| `Node` | `{ 0: kind: u32; 4: uid: u32; 8: a: i64; 16: b: i64; 24: c: i64; 56: nargs: u8; 72: count: u8 } size 80` | `calloc(1,80)` in `node_new`; kind/id 4-byte fields; byte counts at +56/+72; +8/+16/+24 are variant payload words (int op/tag, name bytes, child pointers, literal value/length) so represented as 8-byte integer words. |
| `Val` | `{ 0: kind: u32; 4: pad: u32; 8: val: i64; 16: aux: i64 } size 24` | 24-byte value record: tag at +0 (0=num,1=bool,2=string,3=undefined), payload at +8, len/aux at +16; 16-byte copy of `{tag,pad,value}` in `eval`; entries place it after a 16-byte name. Declared but **not mapped** to `?T1` (see below). |
| `Entry` | `{ 0: name: u8[16]; 16: value: Val } size 40` | `scope_lookup` walks stride 40, `strcmp`/`strncpy(...,15)` at entry+0, returns entry+16 as value slot. |
| `Scope` | `{ 0: entries: Entry[16]; 640: count: u32; 644: steps: u32 } size 648` | count capped at 16 in `scope_lookup`; step counter incremented in `eval`; main zeroes 648 bytes (81 qwords). |
| `EnvSlot` | `{ 0: lo: ptr Node; 8: hi: ptr Node; 16: aux: ptr Node } size 24` | `?T86`: `scope_lookup` returns entry+16; `eval` reads a 16-byte block at +0 and a word at +16. |

### Final signatures

| Function | Signature | Complete |
|---|---|---|
| `value_truthy` (c1) | `(ptr ?T1) -> ptr#d3 ptr#d2 Node` *(pointer-web rendering; semantically truthiness)* | no (open `?T1`) |
| `node_count` (c2) | `(ptr Node) -> i32` | yes |
| `node_free` (c3) | `(ptr Node) -> void` | yes |
| `node_new` (c4) | `(u32) -> ptr Node` | yes |
| `make_string` (c5) | `(ptr u8) -> ptr Node` | yes |
| `make_assign` (c6) | `(ptr u8, ptr Node) -> ptr Node` | yes |
| `make_call` (c7) | `(ptr u8, ptr Node) -> ptr Node` | yes |
| `make_ident` (c8) | `(ptr u8) -> ptr Node` | yes |
| `print_value` (c9) | `(ptr ?T1) -> void` | no (open `?T1`) |
| `print_node` (c10) | `(ptr Node, i32) -> i32` | yes |
| `value_undefined` (c11) | `(ptr ?T1) -> void` | no (open `?T1`, `?T71`) |
| `scope_lookup` (c12) | `(ptr Scope, ptr u8) -> ptr EnvSlot` | yes |
| `eval` (c13) | `(ptr ?T1, ptr Node, ptr Scope) -> void` | no (open `?T1`, `?T96`, `?T97`, `?T101`) |
| `main` (c14) | `() -> i32` | no (open `?T1`) |

Scalar holes resolved: `?T5=i32`, `?T25=?T31=i32`, `?T40/?T41/?T43/?T45=ptr u8`, `?T48=ptr u8`, `?T49=?T50=?T55=?T61=i32`, `?T68=?T69=?T70=i32`, `?T73=ptr u8`, `?T75=?T76=i32`, `?T80=u64`, `?T98=i64`, `?T104/?T105/?T106=?T110=i32`, `?T116=?T120=u64`, `?T119=ptr Node`, `?T121=u64`, `?T122=?T123=u32`, `?T124=?T125=i32`, `?T99=ptr Node`, `?T3=i64`, `?T95=ptr ?T3` (resolved once `?T3` fixed), and `type(ret of main)=i32`.

### Claims retracted and why

- **a1/a2, a3/a5, a6/a7, a11/a12, a13/a14, a15/a16, a20, a65** — successive attempts to declare/map `Node` and `Val`/`?T1` and `?T86`:
  - `Node` initially declared with `ptr Node` fields at +8/+16/+24 triggered `S-Clash` (`n1,n2,n3,n4,n6,n7`) when accesses treated those offsets as 4-byte ints (node tags/op codes) and stored `strlen` values.
  - Per-offset overlapping fields were rejected by `K-Struct` (**a8**, `n5`), and omitting accessed offsets as padding was rejected (**a9**, `n8–n10`).
  - Byte-array fields/whole-object byte blob matched offset boundaries poorly (`n13/n14`, plus the same pointer/int web clash `n11/n12`). Final `Node` uses 8-byte integer payload words, which is consistent with the binary's accesses unless other union holes are forced.
  - Mapping `?T1=Val` consistently produced `S-Clash` (**a5, a7, a14, a16, a20, a65**; `n15,n16,n21,n22`): the 16-byte copy from a `Node` literal propagates pointer-class webs into Val offsets 0/8 while `value_truthy` reads 4-byte tags/flags there. Also retried after resolving `?T3`, still contradictory.
  - Mapping `?T86=Val` produced the same conflict (**a24**, `n17,n18`); replacing it with `EnvSlot` worked (`a59/a60`).
- **a47 (`?T96=i64`) and a61 (`?T97=i64`)** — both produced `S-Clash` (`n19,n20`): fixing those 8-byte cell holes connects to `Node`'s variant payload webs, where pointer-class uses clash with 4-byte/int uses (`node+8` op/tag stores, `node+24` strlen, op-name table index). Left open.
- **a6** also served only as a union-field experiment and was retracted with the Val rework.

### Holes still open (binary contradicts a single concrete type)

- **`?T1`** (`value_truthy`, `print_value`, `value_undefined`, `eval`, `main`) — 24-byte value record; pointer-class web from the `{tag,pad,value}` copy vs 4-byte tag/flag reads.
- **`?T71`** (`value_undefined`) — compiler-generated 16-byte constant temporary `{0,0,3,...}` copied into Val+0; not a well-founded source struct.
- **`?T96`** (`eval`) — 8-byte string length word, but resolving it as `i64` triggered `S-Clash` through the merged node/value webs.
- **`?T97`** (`eval`) — 8-byte integer cell; same `S-Clash`.
- **`?T101`** (`eval`) — 8-byte cell whose binary uses are explicitly `int/ptr` mixed; left open as the evidence is ambiguous.

Stopped after every well-founded scalar/struct claim was made and all remaining holes either lack support or are explicitly contradicted by the binary's merged union webs.
