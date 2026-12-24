# Type-recovery sample programs

The 20 C programs of the `llm-decompile-test` benchmark (`01_basic_struct.c` …
`20_combined_stress.c`), moved here on 2026-11-20 so `webasmir` owns its own
sample set instead of borrowing another experiment's sources. Each program is a
self-contained `main` exercising one type-recovery feature; together they cover
the shapes the engine has to recover (structs, unions, recursion, arrays,
indirection, vtables, bitfields).

The programs contain no floating point. The engine does not lift scalar
floating-point code, so in December 2026 the 14 programs that used `float` or
`double` were rewritten in place with integers of the same width (`double` →
`int64_t`, `float` → `int32_t`, scaled fixed-point where a fraction matters).
Struct sizes and field offsets are unchanged. `05_anon_union.c` now puns
through byte arrays overlaid on `int` and `long`. The floating-point originals
are in git history (before this change) and in `llm-decompile-test`, whose
copies are no longer the same as these files.

| Program | Target feature |
|---|---|
| `01_basic_struct.c` | structs nested by value, mixed widths, padding, structs by value |
| `02_recursive_struct.c` | self-referential structs (linked nodes) |
| `03_flexible_array.c` | flexible array member at the end of a struct |
| `04_tagged_union.c` | tagged unions (discriminant + payload) |
| `05_anon_union.c` | anonymous unions / anonymous structs |
| `06_multidim_array.c` | multidimensional arrays (stride and count) |
| `07_singly_linked_list.c` | singly linked list |
| `08_doubly_linked_list.c` | doubly linked list |
| `09_binary_tree.c` | binary tree |
| `10_avl_tree.c` | balanced tree with heights |
| `11_intrusive_list.c` | intrusive `list_head` embedded in payloads |
| `12_bitfields_packed.c` | bitfields and packed layouts |
| `13_vtable_objects.c` | vtable-style function-pointer tables |
| `14_array_of_structs.c` | arrays of structs and index arithmetic |
| `15_ast_interpreter.c` | recursive AST node kinds and dispatch |
| `16_hash_table.c` | buckets, chains, string keys |
| `17_graph.c` | adjacency lists and visited sets |
| `18_opaque_generic.c` | opaque handles / `void *` generics |
| `19_state_machine.c` | transition tables of function pointers |
| `20_combined_stress.c` | several of the above in one program |

`output_mode.h` is the benchmark's presentation switch (`BENCH_OUTPUT`,
`BENCH_VERBOSE`): with `-DRESULT_ONLY` the verbose output is compiled out, which
keeps format strings out of the stripped binary. The sources here `#include
"output_mode.h"` directly; the header is a copy of
`llm-decompile-test/result_only/output_mode.h`.

## Build

```sh
./tools/build_samples.sh
```

Same pinned image and strip ladder as `tests/fixtures/running_example.*`
(Ubuntu 22.04, GCC 11.4, `-fno-pie -no-pie -fno-stack-protector
-fcf-protection=none`), into:

```text
bin/O{0,1,2}/<name>.dbg       -g, symbols + DWARF (ground truth)
bin/O{0,1,2}/<name>.elf       strip --strip-debug (symbols kept, no DWARF)
bin/O{0,1,2}/<name>.stripped  strip --strip-all (the test target)
```

Addresses are absolute (non-PIE), like the running-example fixtures, so views
and witnesses cite `0x40…` addresses directly. `toolchain.txt` records the
compiler line.
