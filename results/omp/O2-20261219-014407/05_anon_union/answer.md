## Summary of recovered types

### Verification run after the last claim
- `list_claims`: 37 active claims + 1 retracted (`a1`).
- `list_nogoods(active_only=true)`: **none** (only the retracted claim's two NOGOODs remain inactive).
- `list_holes`: `main`: `?T10`, `?T11`, `?T48`; `sub_4013c0`: `?T11` (shared web).
- `complete(main)` → not complete: 3 open holes; `complete(sub_4013c0)` → not complete: 1 open hole.
- Both probe drafts (`D1`–`D7`) were discarded with `draft_close`.

### Structs declared
None. A 24-byte stack object exists at `stack[-56]` (int fields at 0/8, char name at 12), but binding a struct to its 16-byte zero-init chunk was rejected (`T-Err`: field `a` is 4 bytes while the binary accesses 16 at +0), and the overlapping 2/4-byte view at `stack[-76]` is an anonymous-union pattern that the overlap-free struct form cannot express. No well-founded struct declaration was available.

### Final function signatures
- **`main` (`#c1`, `sub_401050`) -> `i32`**: 0 parameters, returns 0; calls `__printf_chk`, `sub_4013c0`, `putc`.
- **`sub_4013c0` (`#c2`) -> `void`**: `(ptr i8 a0, ?T11 a1)`. `a0` is a C-string pointer (always called with read-only constant addresses 0x402131/34/37/3b); `a1` is the shared integer-context web.

### Recorded claims
- Signatures/names: `type(ret of c1) = i32`, `name c1 "main"`, `?T59 = ptr i8`, `?T1 = ptr i32` (stride-4 loop pointer).
- Scalar values: `?T13 = i32`, `?T14 = i32` (32-bit add operand/result), `?T15 = u8`, `?T27 = u8`, `?T31 = u8` (packed bit/flag bytes, 8-bit ANDs), `?T12 = i32` (local `stack[-60]`, 4-byte load in the sum), `?T49 = i32` (local `stack[-48]`, 4-byte printf arg).
- Stack object chunks: `?T2 = i32[2]`, `?T3 = i32[2]`, `?T4 = i32[2]` (the 8-byte init stores inside the 8-element `int` buffer; draft rendered `&stack[-76]` accesses as `local_80[1]`), `?T5 = i32[4]` (16-byte zero-init slot also read as a 4-byte int at +0), `?T7 = i8[8]` (8-byte zeroed tail inside the char region), `?T8 = i8[12]` (the `"vm-core-"` char array, 12 bytes certified by the overlapping zero/string stores).
- Dead statement elimination (pure unused immediates): `@401156`, `@401178`, `@401244`, `@401250`, `@40125a`, `@40125f`, `@401264`, `@401269`, `@40126e`, `@401273`.
- Former dead-value holes: `?T6 = i64` (64-bit immediate `0x7ffff00000400500`), `?T9 = i32`, `?T50..?T57 = i32` (constants 160..167).

### Retracted claims
- **`a1` (`?T11 = i32`)**: NOGOODs `n1`/`n2` — the same web has 2-byte accesses (`401194` movzx word, `4011af` mov word, `4011e7` byte store) and an 8-byte store access (`40110e` mov qword), so it is not a single 32-bit scalar.

### Holes still open
- **`?T10`** (`stack[-76]`, layout `{0: [2/4/8, 2/4/8, int]}`): object viewed as both 16-bit and 32-bit (and overlapped by the 8-byte init), i.e. the anonymous-union storage. No single scalar is faithful and the claim form has no union/overlapping layout.
- **`?T11`** (kind `[2/4/8, 2/4/8, int]`): the integer value web spanning 2/4/8-byte views; `i32` is contradicted by the T-Err witnesses, and it is shared with `a1` of `sub_4013c0`.
- **`?T48`** (value `v221`, kind `[?,?,⊤]`): used as a stack-passed variadic argument to `__printf_chk` at `@40123f` but has no defining premise or kind constraint in the IR; nothing well-founded to claim.
