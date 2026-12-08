# Re-typing /Users/albuscorleone/Documents/BKISC/Thesis/webasmir/tests/fixtures/samples/bin/O0 with commandcode/deepseek/deepseek-v4.1-flash (thinking medium)

| binary | exit | time s | cost $ | tool calls (err) | claims | retracted | nogoods | fns | holes before→after | replay |
|---|---|---|---|---|---|---|---|---|---|---|
| 01_basic_struct | 0 | 619 | 0.0652 | 157 (0) | 41 | 21 | 28 | 10 | 99→81 | ok |
| 02_recursive_struct | 0 | 330 | 0.0351 | 136 (0) | 63 | 10 | 1 | 9 | 50→0 | ok |
| 03_flexible_array | 0 | 268 | 0.0259 | 157 (0) | 98 | 8 | 4 | 10 | 73→0 | ok |
| 04_tagged_union | 0 | 534 | 0.0693 | 163 (0) | 73 | 19 | 70 | 10 | 49→0 | ok |
| 05_anon_union | 0 | 418 | 0.0439 | 137 (1) | 70 | 13 | 14 | 5 | 46→1 | ok |
| 06_multidim_array | 0 | 179 | 0.0195 | 105 (0) | 68 | 2 | 2 | 7 | 60→4 | ok |
| 07_singly_linked_list | 0 | 90 | 0.0095 | 74 (0) | 34 | 0 | 0 | 13 | 44→0 | ok |
| 08_doubly_linked_list | 0 | 449 | 0.0534 | 133 (0) | 66 | 14 | 8 | 10 | 47→11 | ok |
| 09_binary_tree | 0 | 119 | 0.0127 | 91 (0) | 41 | 0 | 0 | 17 | 56→7 | ok |
| 10_avl_tree | 0 | 352 | 0.0425 | 159 (0) | 72 | 5 | 6 | 17 | 72→8 | ok |
| 11_intrusive_list | 0 | 451 | 0.0490 | 117 (0) | 58 | 6 | 22 | 10 | 73→19 | ok |
| 12_bitfields_packed | 0 | 582 | 0.0647 | 148 (0) | 83 | 22 | 19 | 5 | 73→17 | ok |
| 13_vtable_objects | 0 | 554 | 0.0502 | 237 (0) | 140 | 8 | 9 | 22 | 134→0 | ok |
| 14_array_of_structs | 0 | 566 | 0.0490 | 177 (0) | 114 | 6 | 20 | 8 | 189→75 | ok |
| 15_ast_interpreter | 1 | 900 | 0.0844 | 214 (0) | 98 | 18 | 14 | 23 | 150→72 | ok |
| 16_hash_table | 0 | 484 | 0.0510 | 137 (0) | 75 | 12 | 8 | 11 | 81→5 | ok |
| 17_graph | 0 | 521 | 0.0498 | 195 (0) | 119 | 6 | 9 | 11 | 85→0 | ok |
| 18_opaque_generic | 0 | 332 | 0.0339 | 115 (0) | 54 | 3 | 8 | 11 | 81→4 | ok |
| 19_state_machine | 0 | 385 | 0.0427 | 125 (0) | 57 | 11 | 14 | 13 | 53→18 | ok |
| 20_combined_stress | 0 | 866 | 0.0721 | 243 (0) | 104 | 24 | 39 | 19 | 105→21 | ok |

total cost $0.9237, 8998 s of agent time
