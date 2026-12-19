All functions are now `complete`, with no open holes and no active nogoods.

## Structs declared

- **Node** (size 96, align 8) — the recursive tree node:
  ```
  struct Node {
    0:  name[32]        // char[32]
    32: kind            // i32  (1/2/3; compared in c4/c7, set from c1's 1st int arg)
    36: flags           // i32  (420/493 selected by kind == 2 in c1)
    40: value           // i64  (summed in c3/c4)
    48: parent          // ptr Node
    56: first_child     // ptr Node
    64: last_child      // ptr Node
    72: next_sibling    // ptr Node
    80: prev_link       // ptr Link (link-slot pointer)
    88: tag             // ptr Node (lookup result, set in c9 via sub_4013d6)
  }
  ```
- **Link** (size 8, align 8): `{ 0: node: ptr Node }` — the 8-byte pointee of the `prev_link` slot (address of a child-link field).
- **Stats** (size 32, align 8):
  ```
  struct Stats {
    0:  c1        // i32, kind==1 count
    4:  c2        // i32, kind==2 count
    8:  c3        // i32, kind==3 count
    16: total     // i64, sum of Node.value
    24: max_depth // i32
  }
  ```

## Final signatures

| Fn | Signature |
|---|---|
| c1 `sub_4011b6` | `Node *sub_4011b6(const char *name, i32 kind, i64 value)` |
| c2 `sub_40123a` | `Node *sub_40123a(Node *parent, Node *child)` |
| c3 `sub_4012b3` | `i64 sub_4012b3(Node *node)` |
| c4 `sub_401302` | `void sub_401302(Node *node, i32 depth, Stats *st)` |
| c5 `sub_4013d6` | `Node *sub_4013d6(Node *node, const char *name)` |
| c6 `sub_40144f` | `i32 sub_40144f(Node *node, char *buf, u64 size)` |
| c7 `sub_401502` | `void sub_401502(Node *node, i32 depth)` |
| c8 `sub_401636` | `void sub_401636(Node *node)` |
| c9 `sub_401686` | `i32 sub_401686(void)` (main) |

## Claims retracted

None — every claim was accepted; no NOGOODs were raised.

## Holes still open

None (`list_holes` reports "no open holes").

## Note

The `prev_link` field of `Node` renders as `ptr ?*sub_401686.p8@401969`, an anonymous 8-byte pointer-shaped record inferred at c9 (`*prev_link` compared to a `Node*`); it is structurally identical to the declared 8-byte `Link` type (`{ 0: ptr Node }`) used to bind `?T6`. All scalar holes (`?T1`, `?T13`–`?T17`, `?T23`, `?T24`, `?T26`, `?T27`, `?T32`–`?T36`) and the `Node`/`Stats` aggregate webs (`?T4`, `?T8`) were closed.
