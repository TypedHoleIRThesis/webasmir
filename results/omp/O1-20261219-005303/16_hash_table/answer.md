All five functions are now **complete** (`complete` returned `complete` for c1–c5, and `list_nogoods` returned `none`).

## Structs declared

```c
struct Entry {          // heap node; key bytes (flexible) follow at +40
    0:  next   : ptr Entry;
    8:  hash   : u32;   // FNV-1a hash of key
    12: keylen : u16;   // strlen(key)
    16: count  : u32;   // number of times seen
    24: total  : u64;
    32: bucket : u8;
} size 40;

struct Bucket {         // bucket-slot element (array stride 8)
    0: head : ptr Entry;
} size 8;

struct Table {          // hash table header (stack local in main)
    0:  buckets  : ptr Bucket;
    8:  capacity : u32;
    12: size     : u32; // live entry count
    16: hits     : u32;
    20: misses   : u32;
    24: probes   : u64; // cumulative probe count
} size 32;

struct Stat {           // per-bucket stats array element in table_print_stats
    0: count : u32;     // chain length
    4: index : u32;     // bucket index
} size 8;
```

Evidence highlights: `Entry` offsets come from `calloc(1, strlen+41)` with key `memcpy` at +40, `store[2]` keylen at +12, `store[4]` hash/count at +8/+16, `store[8]` at +24, `store[1]` at +32, and the self `next` pointer chain walked everywhere. `Bucket` is the 8-byte slot whose offset 0 is an `Entry*` (`calloc(n,8)` + `index*8`). `Table` offsets come from `buckets + ((capacity-1)&hash)*8`, `capacity` at 8 as the loop/calloc bound, `size` decremented on delete at 12, and `probes` accumulated as 8 bytes at 24.

Hole aliases recorded: `?T10/?T22/?T64/?T93/?T106/?T115/?T38 = Entry`; `?T75/?T94/?T54 = Bucket`; `?T9 = Table`; `?T34 = Stat`; `?T1 = i8`; `?T2 = u64`; `?T3 = u32`; `?T8 = u32`; `?T17 = u32`; `?T19/?T30 = i32`; `?T28 = i32`; `?T36/?T44/?T56 = u64`; `?T55/?T57/?T60/?T61/?T70/?T78/?T92/?T105/?T114/?T53 = u32`; `?T51/?T52 = u32[2]`.

## Final signatures

- `hash_string(str: ptr i8, len: u64) -> u32` — c1, FNV-1a (seed `0x811c9dc5`, prime `0x1000193`, final `>>15 ^ v`).
- `table_find(table: ptr Table, key: ptr i8) -> ptr Entry` — c2, bucket+chain lookup comparing hash then `strcmp(node+40, key)`, adds probe count to `table->probes`.
- `table_delete(table: ptr Table, key: ptr i8) -> i32` — c3, unlinks/frees the matching node, decrements `table->size`, returns 1/0.
- `table_print_stats(table: ptr Table) -> void` — c4, builds `Stat[]`, qsorts, prints summary (size, capacity, nonempty, max chain, load factor, hits, misses, probes) and first 5 buckets.
- `main() -> i32` — c5, inserts 20 test strings from the pointer array at `0x4021e0`, grows/rehashes when load factor ≥ 0.75, exercises stats/find/delete/cleanup, returns 0.

## Retracted claims and why

- `a36` `?T51 = u64` and `a37` `?T52 = u64` — retracted. These holes are the two 8-byte zero-store chunks over Table offsets 8..15 (`capacity+size`) and 16..23 (`hits+misses`). Typing them as scalar `u64` made the engine drop the `local_88: Table` frame inference in `main`. They were re-claimed as `u32[2]` (`a40`, `a41`), which the draft checker accepted with no boundary (a 4-byte-field struct was rejected with witness `@40144d`: “Pair.a is 4 bytes, but the binary accesses 8 at +0”).

No NOGOODs were ever recorded; the one failed claim was `?T122` (unknown hole name), replaced by `type(ret of c5) = i32` (`a39`).

## Holes still open

None — all five functions report complete.
