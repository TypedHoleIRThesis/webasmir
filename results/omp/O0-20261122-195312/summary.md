# Re-typing /Users/albuscorleone/Documents/BKISC/Thesis/webasmir/tests/fixtures/samples/bin/O0 with commandcode/deepseek/deepseek-v4.1-flash (thinking medium)

| binary | exit | time s | cost $ | tool calls (err) | claims | retracted | nogoods | fns | holes before→after | replay |
|---|---|---|---|---|---|---|---|---|---|---|
| 01_basic_struct | 0 | 784 | 0.1034 | 201 (0) | 100 | 21 | 19 | 10 | 99→21 | ok |
| 02_recursive_struct | 0 | 139 | 0.0197 | 109 (0) | 51 | 2 | 0 | 9 | 50→5 | ok |
| 03_flexible_array | 0 | 195 | 0.0225 | 114 (0) | 62 | 7 | 3 | 10 | 73→0 | ok |
| 04_tagged_union | 0 | 486 | 0.0573 | 123 (0) | 58 | 13 | 38 | 10 | 49→5 | ok |
| 05_anon_union | 0 | 327 | 0.0309 | 148 (0) | 73 | 15 | 15 | 5 | 46→4 | ok |
| 06_multidim_array | 0 | 264 | 0.0263 | 108 (0) | 67 | 0 | 0 | 7 | 60→0 | ok |
| 07_singly_linked_list | 0 | 103 | 0.0121 | 83 (0) | 39 | 0 | 0 | 13 | 44→6 | ok |
| 08_doubly_linked_list | 0 | 245 | 0.0285 | 141 (1) | 78 | 14 | 9 | 10 | 47→1 | ok |
| 09_binary_tree | 0 | 169 | 0.0190 | 131 (0) | 67 | 2 | 0 | 17 | 56→7 | ok |
| 10_avl_tree | 0 | 438 | 0.0479 | 197 (0) | 118 | 16 | 7 | 17 | 72→5 | ok |
| 11_intrusive_list | 0 | 389 | 0.0480 | 161 (0) | 67 | 6 | 0 | 10 | 73→0 | ok |
| 12_bitfields_packed | 0 | 476 | 0.0525 | 147 (0) | 84 | 22 | 23 | 5 | 73→16 | ok |
| 13_vtable_objects | 0 | 399 | 0.0576 | 272 (0) | 160 | 5 | 6 | 22 | 134→0 | ok |
| 14_array_of_structs | 0 | 379 | 0.0414 | 208 (0) | 157 | 4 | 3 | 8 | 189→1 | ok |
| 15_ast_interpreter | 0 | 900 | 0.0907 | 244 (1) | 132 | 28 | 24 | 23 | 150→16 | ok |
| 16_hash_table | 0 | 419 | 0.0466 | 136 (0) | 69 | 16 | 10 | 11 | 81→12 | ok |
| 17_graph | 0 | 760 | 0.0587 | 162 (0) | 97 | 10 | 21 | 11 | 85→10 | ok |
| 18_opaque_generic | 0 | 159 | 0.0188 | 84 (0) | 38 | 0 | 0 | 11 | 81→16 | ok |
| 19_state_machine | 0 | 271 | 0.0268 | 128 (0) | 81 | 9 | 18 | 13 | 53→2 | ok |
| 20_combined_stress | 0 | 743 | 0.0834 | 223 (0) | 119 | 15 | 29 | 19 | 105→26 | ok |

total cost $0.8922, 8045 s of agent time
