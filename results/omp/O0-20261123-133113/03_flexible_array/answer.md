All ten functions are now complete: no open holes and no active nogoods.

## Structs declared

```c
struct Header {            // size 60
    0:  magic: u16;        // 0xc0de
    2:  version: u8;       // 3
    3:  kind: u8;
    4:  len: u32;
    8:  crc: u32;          // crc32 over payload
    12: data_first: u8;    // payload[0]
    59: data_last: u8;     // payload[47]
};

struct Matrix {            // size 8
    0: rows: u32;
    4: cols: u32;
    8: data: i64[0];       // elements: 8-byte, integer (widened 64×64 multiply/add in matrix_mul)
};

struct Entry {             // size 8
    0: hash: u32;          // FNV-1a
    4: keylen: u32;        // strlen(key)
    8: key: i8[0];         // inline NUL-terminated key
};

struct Table {             // size 8
    0: count: u32;
    4: cap: u32;
    8: slots: ptr Entry[0];
};
```

The three "flexible array" structs are expressed with a zero-length trailing member (`i64[0]`, `i8[0]`, `ptr Entry[0]`) because all element accesses go through computed/indexed pointers. `Header` could not: its payload is accessed at the two constant offsets +12 and +59, and the engine rejects both a fixed array member (`inside field`) and padding (`padding (no field)`), so the two touched payload bytes are modelled as explicit fields.

## Final signatures

- `crc32(data: ptr u8, len: u64) -> u32`
- `packet_new(kind: u8, data: ptr u8, len: u32) -> ptr Header`
- `packet_valid(pkt: ptr Header) -> i32`
- `matrix_new(rows: u32, cols: u32) -> ptr Matrix`
- `matrix_at(m: ptr Matrix, row: i32, col: i32) -> ptr i64`
- `matrix_mul(a: ptr Matrix, b: ptr Matrix) -> ptr Matrix`
- `entry_new(key: ptr i8) -> ptr Entry`
- `table_new(cap: u32) -> ptr Table`
- `table_add(t: ptr Table, key: ptr i8) -> void`
- `main() -> i32`

## Retractions

Four Header/`?T17` claim pairs were retracted, all the same root cause (engine cannot type accesses *inside* a flexible trailing array):

- a1/a2 — `data: u8[0]` size 12 → `S-Clash: size 12 but accesses +59`.
- a3/a4 — `data: u8[48]` size 60 → `S-Clash: accesses +59, which is inside field data`.
- a5/a6 — `data: u8` size 60 → `S-Clash: accesses +59 ... is padding`.
- a7/a8 — `data: u8[0]` size 60 → `S-Clash: accesses +59 ... is padding`.

## Open holes

None. The only weakly-founded claims are the five dead `&stack[0]` temporaries (`?T16/?T26/?T35/?T44/?T74`) and c10's `?T92`, typed `ptr u8` purely as a minimal placeholder since nothing accesses them, plus the six .rodata key-pointer constants (`?T93–?T98`) typed `ptr i8`.

Note: the Header model is a workaround, not the C source shape — the source is almost certainly `struct { ...; uint8_t data[]; }`, and the engine's `S-Clash` rule blocks expressing that.
