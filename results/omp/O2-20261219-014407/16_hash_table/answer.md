## Recovered types

### Structs declared

- **`Node`** (size 41, allocation is `calloc(1, len+41)`):
  `0: next: ptr Node; 8: hash: u32; 12: len: u16; 16: count: i32; 24: total: u64; 32: tag: u8; 40: key: i8[1]`
- **`Bucket`** (size 8): `0: head: ptr Node`
- **`HashTable`** (size 32):
  `0: buckets: ptr Bucket; 8: capacity: i32; 12: count: i32; 16: rehashes: i32; 20: collisions: i32; 24: probes: u64`
- **`BucketStat`** (size 8): `0: count: i32; 4: index: i32`

All node/bucket/table hole webs were unified into these types (`?T8, ?T38, ?T53, ?T64, ?T72, ?T107, ?T121 → Node`; `?T3, ?T48, ?T73 → Bucket`; `?T117 → BucketStat`; `?T23 → HashTable`; `?T119 → ptr Bucket`). Scalar holes were typed from their use: hash state/final hash `u32`, lengths/size_t indices `u64`, counters `i32`, key characters `i8`, strcmp results `i32`.

### Final signatures

| function | signature |
|---|---|
| `main` (`#c1`, `@4010c0`) | `i32 main(void)` |
| `hash_find` (`#c2`, `@4015e0`) | `ptr Node hash_find(ptr HashTable table, ptr i8 key)` — the call at `@40116a` passes a third computed value `(i/5)*5`; claimed `arity c2 = 3` and `type(param 3) = i32`, named `group`. The callee body never reads it, and the tool still renders only two parameters (reported as a tool issue). |
| `hash_remove` (`#c3`, `@401690`) | `i32 hash_remove(ptr HashTable table, ptr i8 key)` |
| `print_stats` (`#c4`, `@401760`) | `void print_stats(ptr HashTable table)` |

Also recorded: `dead @40110e` in main (unused constant `8`, web `#w7`) and `?T6 = i32`.

### Retracted claims

- **`?T2 = Vec16`** (retracted): closed the 16-byte hole, but made the engine drop the `HashTable` local/field rendering of `local_88` in `main`, because a 16-byte aggregate at offset 0 conflicts with the field-wise `HashTable` layout at `+8..+23`.
- **`declare struct Vec16`** (retracted): only existed to host the retracted `?T2` claim; unused afterwards.

### Open holes

- **`?T2` in `main`**: `store[16](&local_88.capacity + 0) = 0` at `@4010e5`. This is the compiler-vectorized zeroing of the four adjacent `HashTable` fields `capacity/count/rehashes/collisions` (offsets 8–23). The binary accesses it as one 16-byte unit at `+0`; candidates with a single 4-byte first field fail (e.g. `InitBlock` witness at `4010e5`), while a 16-byte member type (`Vec16`) conflicts with the field-wise `HashTable` view. Left open rather than inventing a non-source-level vector type.

### Verification

`complete`: `hash_find`, `hash_remove`, `print_stats` are complete; `main` is incomplete solely because of `?T2`. `list_nogoods`: none. `list_holes`: only `main: ?T2`.
