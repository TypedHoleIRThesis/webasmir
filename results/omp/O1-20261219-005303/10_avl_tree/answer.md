All nine functions are now `complete`, with no active nogoods.

## Structs declared

```c
// stride-48 static table at 0x402120 (11 entries); copied verbatim into Node.item
struct Item {                   // size 48, align 8
    0:  id   : i32;
    4:  name : i8[28];
    32: a    : i64;
    40: b    : i64;
};

struct Node {                   // size 80, align 8 (calloc(1,80) in insert)
    0:  key    : i32;
    8:  item   : Item;          // 48-byte payload copied in 3 x 16-byte chunks
    56: height : u8;
    64: left   : Node*;
    72: right  : Node*;
};

struct Stats {                  // 32-byte stack object at stack[-56] in main
    8:  nodes : u64;            // inc on calloc, dec on free
    16: ll    : i32;            // rotation counters
    20: rr    : i32;
    24: lr    : i32;
    28: rl    : i32;
};                              // bytes 0..8 are never accessed and left unclaimed
```

Holes resolved via the declarations: `?T1 = Node`, `?T17 = Stats`, `?T22 = Item`, plus `?T2=u8`, `?T5=i32`, `?T6=i32`, `?T7/?T8=i64`, `?T9=i32`, `?T15=u32`, `?T23/?T30=i64`, `?T40..?T43=i32`, `?T44=ptr i8`, `?T46=ptr i8` (branch-join type of the name pointer), `?T12=u64`, `ret main=i32`.

## Final signatures

| fn | signature |
|---|---|
| c1 `free_tree` | `void free_tree(Node *node)` |
| c2 `balance` | `i32 balance(Node *node)` |
| c3 `print_tree` | `void print_tree(Node *node, i32 depth)` |
| c4 `is_avl` | `u64 is_avl(Node *node)` |
| c5 `update_height` | `void update_height(Node *node)` |
| c6 `rebalance` | `Node* rebalance(Stats *stats, Node *node)` |
| c7 `insert` | `Node* insert(Stats *stats, Node *node, i32 key, Item *item)` |
| c8 `delete` | `Node* delete(Stats *stats, Node *node, i32 key)` |
| c9 `main` | `i32 main(void)` |

Parameters were renamed to `node`, `depth`, `stats`, `key`, `item`.

## Retracted claims

- `a15` `?T12 = i32` — rejected by NOGOOD n1: `movzx eax, al` at `401265` certifies an 8-byte web, not 4. Replaced by `?T12 = u64` (zero-extended 0/1 truth value).
- `a26`, `a27` `dead @401526`, `dead @40152f` — accepted (the two zero-initialized values `v152`,`v153` have no uses in the IR), and their holes were then typed as `i32` (`a28`,`a29`).

## Remaining uncertainty / open holes

- No open holes remain; all functions pass `complete`.
- Weakly grounded (not binary-certified, `[?,?,⊤]` kinds): the three zero-initialized prologue locals `v151`/`v152`/`v153` in `main` were claimed `i32` (siblings initialized together; `v151` is a printf variadic argument). The binary gives no access-size premise for them, so signedness/width is a source-convention choice.
- `Item.a`/`Item.b` were signedness-guessed as `i64` from 8-byte integer pushes to `__printf_chk`; the `name[28]` boundary between offset 4 and the first accessed 8-byte field at 32 is inferred from the 48-byte stride.
