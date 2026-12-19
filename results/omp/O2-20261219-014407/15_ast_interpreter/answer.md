## Result

I recovered and verified the source-level types to the extent the binary certifies them. Final checks run after the last edit:
- `complete` on all 12 functions: **8 complete**, 4 incomplete only because of the holes listed below.
- `list_nogoods`: **none active**.
- `list_holes` / `list_functions`: state shown below.

### Structs declared (active)
| Struct | Size | Layout |
|---|---|---|
| `NodeA` | 80 | `0: kind: i32; 4: id: i32; 8: a: ptr NodeA; 16: b: ptr NodeA; 24: c: ptr NodeA; 32: d: ptr NodeA; 40: e: ptr NodeA; 56: n1: u8; 72: n2: u8` (`?T1 = NodeA`) |
| `NodeB` | 80 | same layout (`?T65 = NodeB`) — the evaluator-side node type; the engine refuses to equate `?T1` and `?T65` |
| `Env` | 648 | `0: data: u8[640]; 640: count: i32; 644: depth: i32` (`?T87 = Env`, `?T2 = Env`) |
| `ValHead` | 16 | `0: tag: i32; 4: pad: i32; 8: val: i64` (`?T101 = ValHead`) |
| `Entry` | 40 | `0: name: u8[16]; 16: head: ValHead; 32: aux: i64` (`?T102 = Entry`) |
| `Value` | 24 | `0: tag: ?*sub_401c30.&stack-176 (open); 8: val: i64; 16: aux: i64` (`?T95 = Value`) |
| `Cell64` | 8 | `0: v: u64` (`?T122`, `?T124`, `?T144`) |

Other resolved type holes: `?T120 = i64`, `?T121 = u64`, `?T123 = u64`, `?T67 = ptr u8`, `?T88 = ptr u8`, and numerous i32 counters/indices/tags (`?T3, ?T5, ?T6, ?T7, ?T8, ?T9, ?T14, ?T22, ?T29, ?T43, ?T49, ?T55, ?T68, ?T69, ?T70, ?T78, ?T90, ?T94, ?T100, ?T109, ?T113, ?T119, ?T127–129, ?T131, ?T133, ?T135, ?T141, ?T143, ?T147, ?T149`), and string parameters `?T58/59/61/63 = ptr u8`.

### Final function signatures
- `main() -> i32` (c1 / sub_4010f0)
- `count_nodes(NodeA *node) -> i32` (c2)
- `free_node(NodeA *node) -> void` (c3)
- `new_node(i32 kind) -> NodeA *` (c4)
- `new_string(ptr u8 s) -> NodeA *` (c5)
- `new_assign(ptr u8 name, NodeA *expr) -> NodeA *` (c6)
- `new_call(ptr u8 name, NodeA *arg) -> NodeA *` (c7)
- `new_var(ptr u8 name) -> NodeA *` (c8)
- `print_value(Value *val) -> ptr#d9 NodeB` (c9; return type is an engine artifact of the tag/pointer web; source semantics are print)
- `print_ast(NodeA *node, i32 depth) -> i32` (c10)
- `env_lookup(Env *env, ptr u8 name) -> Value *` (c11)
- `eval(ptr ?T4 out, NodeB *node, Env *env) -> ptr ?T4` (c12)

### Retracted claims and why
- `Node` as a single plain struct with `ptr Node` at +8/+16 (a1,a2,a3), variant fields at +8/+16 (a4,a6), byte payload (a5), partial fields (a7), `Value40` (a81,a82): all **S-Clash/K-Struct** — the node has a C union payload at offsets 8/16/24 accessed as 4-byte ints, 16-byte names, and 8-byte pointers; overlapping fields are forbidden and undeclared/interior offsets are rejected. Resolved by separate `NodeA`/`NodeB` declarations matching each hole's own evidence.
- `Value` with `i32` tag (a8,a9,a17,a18) or `ptr NodeB` tag (a15): **S-Clash** — the engine's web certification types Value offset 0 as `ptr` from coalesced 16-byte SSE tag+payload stores, while actual tag accesses are 4-byte; `?T145=i64` (a71), `PtrCell` (a116,a117) re-triggered the same conflict.
- `?T65 = ?T1` (a10): **S-Clash** — cannot merge the two node webs.
- `?T4 = Value` (a69) / `Value40` (a82): **S-Clash** — `-40` relative access is always treated as padding and the tag-class conflict reappears.
- `type(v425 of sub_401c30) = u64` (a64): **S-Clash** from global web conflation.
- `dead` claims on the unused zero header constants (a73–a80): recorded then retracted — they did not close holes and the zeros may feed the coalesced 128-bit header value.
- All other withdrawn experimental declarations (`Value40`, `PtrCell`) were retracted to keep the record clean.

### Holes still open
- `?T4` in `main`, `print_value`, `eval`: Value-slot pointer with stride 40 and a relative `-40` access; engine's certified field kinds at offset 0/16 are pointer-class while the tag is a 4-byte load, so no single field type satisfies it.
- `env_lookup` `?T99`: unused `0` constant adjacent to the coalesced 16-byte `ValHead` construction.
- `eval`: `?T111`, `?T112`, `?T130`, `?T132`, `?T134`, `?T140`, `?T148` (unused zero constants for header construction), `?T125`, `?T136` (8-byte cells whose certified field kind is pointer-typed), `?T145` (ambiguous 4/8-byte integer unary operand), `?T146` (ambiguous 4/8-byte memory cell).

These are left open deliberately rather than guessed, per the “only claim what the evidence supports” rule.
