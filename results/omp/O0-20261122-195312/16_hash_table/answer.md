## Summary

**Binary:** an O0-built, stripped hash-table benchmark (`main` inserts 20 keys, dumps/stats, removes 2, destroys).

### Structs declared (from certified accesses)

```c
struct HashTable {         // size 32 (memset(32) in ht_init)
    Entry **buckets;       // +0   calloc(capacity,8); array of node pointers
    u32     capacity;      // +8   bucket count
    u32     count;         // +12  live entries
    u32     resizes;       // +16  resize counter
    u32     collisions;    // +20  collision counter
    u64     probes;        // +24  accumulated probe count
};

struct Entry {             // size 41: header 40 + >=1 key byte
    Entry  *next;          // +0
    u32     hash;          // +8   FNV result
    u16     keylen;        // +12  store[2] strlen
    u32     count;         // +16  occurrences
    u64     value;         // +24  accumulator
    u8      kind;          // +32  mov byte / movzx byte
    u8      key[1];        // +40  memcpy(v+40,key,len+1), strcmp(v+40,key)
};

struct BucketStat {        // size 8 (ht_stats calloc(capacity,8))
    u32 count;             // +0
    u32 index;             // +4
};

struct StackSlot { u64 q; };   // 8-byte stack slots read via &stack for printf
```

`Entry` is applied to `?T24, ?T67, ?T113, ?T122, ?T84`; `BucketStat` to `?T76`.

### Final signatures
| fn | signature |
|---|---|
| `fnv1a_hash` (c1) | `(ptr i8, u64) -> u32` |
| `ht_init` (c2) | `(ptr HashTable, u32) -> void` |
| `ht_create_entry` (c3) | `(ptr i8, u32) -> ptr ?T16` |
| `ht_resize` (c4) | `(ptr HashTable) -> void` |
| `ht_lookup` (c5) | `(ptr HashTable, ptr i8) -> ptr ?T16` |
| `ht_insert` (c6) | `(ptr HashTable, ptr i8, ?T47) -> void` |
| `ht_remove` (c7) | `(ptr HashTable, ptr i8) -> u32` |
| `ht_stats` (c8) | `(ptr HashTable) -> void` |
| `ht_dump` (c9) | `(ptr HashTable) -> void` |
| `ht_destroy` (c10) | `(ptr HashTable) -> void` |
| `main` (c11) | `() -> i32` |

**Complete:** c1, c2, c4, c7, c8, c9, c10. **Not complete:** c3, c5, c6, c11 (open node hole), plus c6/c11 artifacts.

### Retractions and why
- `a2` (Entry size 40) → NOGOOD: fields end at 41 > size; re-claimed size 41.
- `a3`, `a6`, `a8`, `a42` (`?T16 = Entry`, kind `u8`) → NOGOOD at 401bf1: `u8 is [1,1] but the binary accesses 4 bytes`.
- `a7` (kind `u32`) → NOGOOD: `u32 is [4,4] but binary accesses 1 bytes` (4015ba, 401c3c).
- `a9` (`param 2 = u32`), `a20` (`param 2 = u8`) → NOGOOD against strlen/pointer uses: `param N` is **1-based**, so index 2 is the key.
- `a21` (`param 3 = u32`) → NOGOOD: conflicts with the 1-byte store into the kind slot.
- `a57/a58` (`EntryHdr` omitting +32) → NOGOOD: `binary accesses +32, which is padding`.
- `a10/a19` (`arity c6 = 4`), `a4/a11/a12` (`param 0`) → no-ops (arity increase unsupported; param 0 out of range under 1-based indexing). Retracted as noise.

### Holes still open (not well-founded)
- `?T16` (node) in c3, c5, c6, c11. Offset +32 is certified as a **1-byte access inside a 4-byte slot** (bitfield-like): `u8` makes the parameter clash with the genuine 4-byte argument at 401bf1, while `u32` clashes with the 1-byte store/load. No expressible type satisfies both, so it is left open.
- `?T47` (c6 kind parameter) and `?T50` (the u256/128-bit value-accumulation artifact at 40151a) — ambiguous lowering artifacts.
- `?T134–?T139` (c11) — dead loop-carried 128/256-bit arithmetic (the `0x3ff8000000000000` constant looks like double 1.5, but the surrounding ops are integer/width-ambiguous), so not claimed.
