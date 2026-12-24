All three functions are complete with no open holes and no active contradictions.

## Struct declared

```c
struct Node {
    0:  prev:  ptr Node   // unlink: prev->next = next; traverse backward from sentinel
    8:  next:  ptr Node   // traverse forward from sentinel
    16: id:    i32        // compared to lookup key; printed with %d
    20: name:  i8[24]     // snprintf(24)/strncpy(23) target; printed as string
    44: hits:  i32        // incremented on lookup hit (binary-certified signed int)
    64: lookups: u64      // 8-byte counter, incremented on every lookup
    72: misses:  u64      // 8-byte counter, incremented on lookup miss
} size 80
```

Evidence: all `?T1` accesses in the three functions; align 8; highest offset 72+8=80. The stack sentinel `local_136` (at `stack[-136]`) makes `+64`/`+72` land on `stack[-72]`/`stack[-64]`, matching the 8-byte stack reads in the unsigned 128-bit div/mod of the stats printf. Note: heap nodes are `calloc(1, 48)`, so only offsets 0..47 are ever initialized for elements; the counters at 64/72 are used only on the stack sentinel, but the binary unifies both through the single `?T1` pointer web, so one type spanning 80 bytes is what is certified.

## Final signatures

- `#c1 print_list(head: ptr Node, title: ptr i8) -> void` — prints title, walks `next` (id/name/hits per node), then walks `prev` (ids).
- `#c2 find_and_promote(head: ptr Node, id: i32) -> ptr Node` — bumps `head->lookups`, scans by `id`, on hit bumps `hits`, moves node to front and returns it; on miss bumps `head->misses` and returns null.
- `#c3 main() -> i32` — builds/exercises the list, prints list and hit-rate stat, frees nodes, returns 0.

## Claims made (all accepted, none retracted)

- `declare struct Node { ... } size 80`; `?T1 = Node`
- `?T6 = i32` (lookup id / key)
- `?T2 = ptr i8` (title string)
- `?T3 = i32`, `?T5 = i32` (forward/backward print counters)
- `?T26 = u64`, `?T27 = u64` (sentinel counters at Node+64/+72)
- `?T31 = u64`, `?T34 = u64` (arithmetic temporaries in unsigned 64-bit ratio expression)
- `?T25 = i32`, `?T28 = i32`, `?T29 = i32`, `?T35 = ptr i8`, `?T36 = ptr i8`, `?T37 = i32`
- `?T10`–`?T20 = i32` (constant key sequence 1..7 in the same role as `?T6`)
- `?T21`–`?T24 = i32` (zero-initialized locals)
- `type(ret of c3) = i32`
- function names `c1=print_list`, `c2=find_and_promote`, `c3=main`; param names `c1: head,title`; `c2: head,id`

## Retractions

None. One claim attempt (`?T39 = i32`) was rejected as "unknown hole ?T39" and not recorded; the equivalent `type(ret of c3) = i32` was recorded instead.

## Holes still open

None — `list_holes` reports "no open holes" and all three functions report `complete`.
