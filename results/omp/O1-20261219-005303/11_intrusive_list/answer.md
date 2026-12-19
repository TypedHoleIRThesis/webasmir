All functions are complete, with no open holes and no active nogoods.

## Structs declared
- `Node` (16 bytes): `{ 0: next: ptr Node; 8: prev: ptr Node }` — doubly-linked intrusive link used by `list_unlink`, `list_count`, and embedded twice in `Element` and once in `Item`/`Task`.
- `Element` (72 bytes): `{ 0: key: i32; 4: name: i8[16]; 20: state: i32; 24: link1: Node; 40: link2: Node; 56: prio: i32; 64: total: i64 }` — the `calloc(1,72)` object in `c3`; holes `?T5` and `?T33` were unified to it.
- `Item` (56 bytes): `{ 0: f0: i64; 8: f1: i64; 16: f2: i64; 24: f3: i64; 32: len: i32; 36: id: i32; 40: link: Node }` — stride-56 stack array in `main` (hole `?T24`). The first 32 bytes are byte data (memset/`load[1]`), so the fields had to sit at the certified 8-byte offsets 0/8/16/24 rather than one `i8[32]` field.
- `List` (32 bytes): `{ 0: head1: Node; 16: head2: Node }` — the two embedded circular-list sentinels `c3` operates on.
- `Task` (48 bytes): `{ 0: deadline: i64; 8: link: Node; 24: cb: ptr i8; 32: name: i8[16] }` — the two stack objects in `main` traversed through the sentinel at `local_104`.

## Final signatures
```
list_unlink      (a0: ptr#d1 …) -> void          # c1: unlink node, self-link it
list_count       (a0: ptr#d1 …) -> i32           # c2: count nodes in circular list
list_push_element(a0: ptr#d1…, a1: i32, a2: ptr i8, a3: i32) -> void  # c3
main             () -> i32                       # c4
```
(`a2` of `c3` is `ptr i8`, from `strncpy`; `a1/a3` are `i32` from the 4-byte stores into `Element.key/prio`. The parameter-pointer target claims `ptr Node`/`ptr List` on `a0` were recorded but the engine keeps rendering those params as its generic pointer kind.)

## Holes resolved
- `?T1` → `i32` (return of `list_count`).
- `?T2`, `?T4` → `i32` (inferred from `Element.key/prio` stores), `?T3` → `ptr i8` (`strncpy` source).
- `?T7` → `Node`; `?T5`, `?T33` → `Element`; `?T24` → `Item`.
- `?T16`, `?T23` → `i8[16]` (the two 16-byte `snprintf` name buffers at stack[-200] and stack[-152]).
- `?T10–?T15`, `?T17–?T22` → the eight-word (48-byte) initialisers of the two stack `Task`s: next/prev → `ptr Node`, name words → `i64`, deadlines 1030/1055 → `i64`, callback `0x4011c4` → `ptr i8`.
- `?T8` → `i64` (running total, compared/stored as 8 bytes), `?T9` → `i32` (count), `?T25` → `i64` (loop index, `[8,8,int]`), `?T32`/`?T34` → `i32`, `?T46` → `i32` (`main` returning 0).

## Retracted claims
- `a4`/`a7` (`Item` with `data: i8[32]`): NOGOOD S-Clash — binary does 8-byte stores at +8/+16/+24 inside the array; replaced by four 8-byte fields at 0/8/16/24.
- `a10` (`?T16 = i64`): wrong — T16 is the 12-byte-limited `snprintf` buffer / task name field; re-claimed as `i8[16]`.
- `a14` (`?T17 = i8[16]`): wrong target — T17 is an initialiser value, not a stack buffer.
- `a15` (`?T10 = i32`): first task-next zero initialiser should be `ptr Node`.
- `a17` (`dead @401385`) and `a18` (`dead @4013b5`): engine accepted them as IR-dead lets, but these instructions initialise the stack task fields later read through the intrusive list, so hiding them would lose real initialisation; retracted in favour of typing the values.

## Holes still open
None.
