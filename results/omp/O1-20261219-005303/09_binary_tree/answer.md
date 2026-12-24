All claims with active contradictions are cleared (`list_nogoods(active_only=true)` → none). Six of seven functions are complete; one hole remains open in `print_sizes`.

## Structs declared
- **`Node`** (size 64, align 8)
  - `0: key: u8[24]` — `strncpy(node, src, 23)`, `strcmp`/`puts`/`printf("%s")` on the node address
  - `24: count: i32` — duplicate counter, starts 1, incremented on matching key
  - `28: id: i32` — index 0..14 from the input loop
  - `32: left: ptr Node` — child followed when `strcmp(new, node) < 0`
  - `40: right: ptr Node` — child followed when `strcmp > 0`
  - `48: parent: ptr Node` — parent chain used by successor/insertion
  - `56: size: i32` — starts 1 and incremented for each ancestor of a new node = subtree size
- **`Tree`** (size 8, align 8)
  - `0: root: ptr Node`
- Holes unified: `?T1`, `?T9`, `?T15`, `?T25` = `Node`; `?T8` = `Tree`; `?T12`, `?T22` = `ptr Node[64]` (the explicit 64-entry traversal stacks with `<= 63` bounds).

## Final signatures
- `successor(ptr Node node) -> ptr Node` — sub_401196 (in-order successor)
- `tree_height(ptr Node node) -> i32` — sub_4011d2
- `print_tree(ptr Node node, i32 depth) -> void` — sub_401209
- `print_inorder_iterative(ptr Tree tree) -> void` — sub_401269
- `free_tree(ptr Node node) -> void` — sub_401304
- `print_sizes(ptr Tree tree) -> void` — sub_40132a (incomplete: `?T20` open)
- `main(void) -> i32` — sub_4013f2

Other typed holes: `?T2 = i32`, `?T4 = i32`, `?T10 = i32`, `?T19 = i32`, `?T33 = i32`, `?T34 = i32`, `?T35 = i32`, `?T36 = ptr u8`, `?T37 = i32`, `?T40 = i32`, `ret(main) = i32`.

## Retracted claims and why
- **a14** `?T20 = i32` — NOGOOD S-Clash: binary uses it as a 64-bit index operand at `401390` (`mov rbp, qword ptr [rsp + rbx*8]`).
- **a19** `?T20 = u64` — NOGOOD S-Clash: conflicts with 32-bit `lea r13d, [rbx + 1]` at `40138c`.
- **a20** `?T20 = u32` and **a21** `type(v20 of sub_40132a) = u64` — same mutual conflict.

## Hole left open
- **`?T20`** in `print_sizes` (kind `[4/8,4/8,int]`): the value is produced by a 32-bit `lea r13d, [rbx + 1]` and consumed directly as a 64-bit index register in `mov rbp, [rsp + rbx*8]` (a 32-bit value zero-extended to an index). Every integer type in the grammar is rejected as clashing with one of the two instructions, so I left it open rather than assert an unsupported width, and filed a `report_issue` describing the unclosable hole.

## Checks run after last edit
- `list_nogoods(active_only=true)` → `none`
- `list_holes` → only `print_sizes: ?T20`
- `complete` on all seven functions → six `complete`, `print_sizes` reports only the `?T20` hole.
