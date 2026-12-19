## Result

I recovered two source-level structs, mapped the main struct arrays and `Stats` objects, typed 40+ holes, named the functions/parameters, and closed all contradictions. `print_stats` and `print_records` are complete; `main` still has 7 open holes that are compiler-artifact conflations rather than certifiable source types.

### Structs declared

```c
struct Record {            // size 40, align 4
    int          a, b, c, d, e, f, g, h, i;  // offsets 0..32
    unsigned short tag;    // offset 36
    unsigned char  group;  // offset 38
    unsigned char  active; // offset 39
};

struct Stats {             // size 136, align 8
    long long q0, q1, q2, q3, q4, q5, q6;    // offsets 0..48
    int       min, max, count;               // offsets 56, 60, 64
    int       h0, h1, h2, h3;                // histogram bins, offsets 68..80
    unsigned char msg[48];                   // offset 84 (snprintf buffer)
};
```

Evidence: the 40-byte stride, 4-byte signed fields (negative values occur, e.g. `-1000`, `-750`), the `u16`/`u8` stores, and the `min = 0x7fffffff` / `max = 0x80000000` initialization at offsets 56/60 plus the 4-bin histogram at 68..80 and 48-byte `__snprintf_chk` destination at 84.

`?T3 = Record[12]` (not `Record`): the data web denotes the whole 12-element local array (480 bytes), which also lets the engine resolve accesses made through a pointer already advanced to the next element.

### Final function signatures

| function | signature | status |
|---|---|---|
| `main` (`c1`, sub_401070) | `int main(void)` | 7 open holes |
| `print_stats` (`c2`, sub_401ab0) | `int print_stats(Stats *s, const char *label)` | **complete** |
| `print_records` (`c3`, sub_401b50) | `int print_records(Record (*arr)[12], const char *label)` | **complete** |

Other key type claims: loop index `v2` = `i64` (signed 64-bit magic divides); all weighted-sum accumulators = `i64`; count/flags/min/max/indices = `i32`; the 16-byte `movdqa/movaps` block-copy chunks = `u8[16]`; the 12-byte group array = `u8[12]`; the string-label params = `ptr u8`; all function returns = `i32`.

### Claims retracted (with reason)

- **a1/a2** — first `Record` declaration + `?T3 = Record`: produced S-Clash because accesses through pointers advanced by one element appear at negative offsets (`-40`, `-36`, …). Replaced by `?T3 = Record[12]`.
- **a53** `?T144 = u8[16]` — S-Clash: class `agg` vs integer use (`mov qword [rcx],rdx`; `add dword [rcx],eax`).
- **a74/a88** `?T72 = i32[100]` — recorded without a NOGOOD but retracted as not well-founded: that 400-byte stack area is a compiler-reused slot (a `Stats` local early, then transposed int arrays + `u8[12]` later).
- **a85** `?T144 = i32` — NOGOOD: too small for 8- and 16-byte accesses.
- **a86** `?T144 = i32[4]` — NOGOOD: array class `agg` vs int use.
- **a87** `?T144 = i128` — NOGOOD: class `agg` vs int use.
- **a89** `type(v689 of c1) = u8[16]` — NOGOOD: same 4/8-byte integer-use conflict.
- **a76, a77, a81, a82, a84** (`?T137`, `?T138`, `?T142`, `?T170`, `?T84`) — arbitrary guesses for temporaries with no certified width/class; retracted per "leave unsure holes open".

### Holes left open (all in `main`)

- **`?T72`** — mixed stack data web at `stack[-1416]`: early `Stats` lifecycle (qword/int/msg accesses) and later AoS→SoA scratch arrays (`int` arrays of 12 every 48 bytes plus a `u8[12]` at +384) overlap in the same address range. No single C type fits both.
- **`?T144`** — the same stack cell is accessed as 4-, 8-, and 16-byte integers simultaneously; the type grammar has no integer-class type covering size 16.
- **`?T84`, `?T137`, `?T138`, `?T142`, `?T170`** — temporaries not exposed in the view and with no binary width/class evidence.

### Checks run

- Re-viewed `main`, `print_stats`, `print_records` after every claim batch.
- `list_nogoods(active_only=true)` → **none** active.
- `list_holes` → only the 7 `main` holes above.
- `complete(c2)` → **complete**; `complete(c3)` → **complete**; `complete(c1)` → `not complete: 7 open holes (?T72, ?T84, ?T137, ?T138, ?T142, ?T144, ?T170)`.
