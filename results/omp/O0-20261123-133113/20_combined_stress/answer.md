I've reached the limit of well-founded claims. All remaining holes are either the entity payload union (which this declaration language cannot express: overlapping members are rejected and a single field cannot be simultaneously 2-, 4- and 8-byte-accessed) or 16-bit loop indices that the engine entangles with pointer address arithmetic. No active contradictions remain.

## Summary

### Structs declared
```c
struct ListHead { 0: next: ptr ListHead; 8: prev: ptr ListHead } size 16
struct World    { 0: h0: u16; 2: h2: u16; 16: f16: u16; 18: f18: u16; 20: f20: u16;
                  24: links: ListHead; 40: count: i32;
                  48: parent: ptr World; 56: first_child: ptr World; 64: next_sibling: ptr World;
                  72: grid: u8[24] } size 96
struct MapNode  { 0: key: i32; 8: entity: ptr ?T18; 16: left: ptr MapNode;
                  24: right: ptr MapNode; 32: level: i32 } size 40
struct Ctx      { 16: next_id: i32; 20: count: i32 } size 32
struct StrBuf   { 0: len: u16; 2: id: u16 } size 4      /* declared, deliberately unbound */
```
Bound holes: `?T1`, `?T3`, `?T91` → `ListHead`; `?T85` → `MapNode`; `?T13` → `Ctx`; `?T11` → `World`; `?T46` → `u8`.

### Final function signatures
| fn | address | recovered signature |
|----|---------|---------------------|
| c1 | sub_4011b6 | `void list_init(ListHead *head)` |
| c2 | sub_4011d8 | `void list_insert(ListHead *head, ListHead *node)` |
| c3 | sub_40121d | `void list_remove(ListHead *node)` |
| c4 | sub_401414 | `World *world_create(char *name, u16, u16, u16)` |
| c5 | sub_4014a6 | `World *world_add_child(World *parent, World *child)` |
| c6 | sub_4014f8 | `?T18 *entity_create(Ctx *ctx, char *name, u32 code, u64 value)` |
| c7 | sub_401669 | `void world_add_entity(World *w, ?T18 *e1, ?T18 *e2)` (arity 3) |
| c8 | sub_401743 | `void world_remove_entity(World *w, World *w2, ?T18 *e)` |
| c9 | sub_401829 | `buffer *buffer_create(char *data, u16 len, u16 id)` (engine pointee web = `World`) |
| c10 | sub_4018a0 | `MapNode *map_insert(MapNode *root, ?T18 *e, i32 depth)` |
| c11 | sub_401968 | `?T18 *map_find(MapNode *root, i32 key)` |
| c12 | sub_4019b9 | `void map_print(MapNode *root)` |
| c13 | sub_401a65 | `void map_free(MapNode *root)` |
| c14 | sub_401aa9 | `i32 world_sum_callbacks(World *w)` |
| c15 | sub_401b45 | `void entity_print(EntityView *e, i32 indent)` |
| c16 | sub_401d88 | `void world_print(World *w, i32 indent)` |
| c17 | sub_401f11 | `i32 entity_eval(?T18 *e)` |
| c18 | sub_4020c0 | `void world_free(World *w)` |
| c19 | sub_402173 | `i32 main(void)` |

**Complete (8):** c1, c2, c3, c4, c5, c9, c12, c13.

### Claims retracted and why
- **a5/a6** — first `World` with `char[16] name`: contradicted by `sub.401829` writing u16 at +0/+2 (the pointer web is shared with a length-prefixed buffer).
- **a8** — bound `?T11=World` with that wrong layout; superseded.
- **a9/a10, a11/a12** — flat `Entity` attempts: n3 (+80 is 2-byte), n4 (on_event is integer code addresses, not ptr), n5–n7 (+74/+76/+78 inside payload), n8–n12 (+72 int stores vs ptr, and padding).
- **a18** — `?T110=StrBuf`: union conflict with the `World` pointee on the same web.
- **a27…a34, a36, a37** — I mis-mapped labels past c7; these landed on `sub_401743`/`sub_401829`/… instead of the intended functions.
- **a62, a66, a101** — binding 16-bit loop indices (`?T60`, `?T39`, `?T196`) to `u16` clashed with the `World` pointer web/address arithmetic.
- **a68** — `Entity` with overlapping union members: `K-Struct` rejects overlaps.
- **a95** — unifying the entity-pointer view with `?T18`: forces the 8-byte-pointer vs 2/4-byte-inline payload union into one type.

### Holes still open (deliberately)
- **`?T18`** — the 96-byte entity. Certified prefix: `id i32 @0`, name @4, `u16 @24/26/28`, `u64 @32`, `u16 @40`, `char[4] @42`, `code u32 @48`, `ListHead @56`, `payload ptr @72`, depth `@80`, callback `u64 @88`. The region 72..87 is a **tagged union** (2-, 4- and 8-byte writes at +72; members at +74/+76/+78; `@80` read as 2- and 4-byte), selectable only with a union type.
- **Entity-pointer views** `?T92` (c14), `?T94` (c15), `?T202` (c18), `?T110` (payload buffer view), `?T215` (c19) — all tied to that same payload union.
- **16-bit loop indices**: `?T39/?T40` (c7), `?T60/?T61` (c8), `?T119/?T120` (c16), `?T137/?T196` (c17), `?T143` (c17 condition-helper operand) — retyping them collides with the pointer web they participate in, so they are left as the engine’s `[2,2,int]` holes.
