# Re-typing D:\giakhanh3011\BKU\Year_4\thesis\webasmir\tests\fixtures\samples\bin\O0 with opencode-go/deepseek-v4.1-flash (thinking medium)

| binary | exit | time s | cost $ | tool calls (err) | claims | retracted | nogoods | fns | holes before→after | replay |
|---|---|---|---|---|---|---|---|---|---|---|
| 01_basic_struct | 1 | 901 | 0.0630 | 100 (0) | 24 | 2 | 3 | 10 | 100→74 | ok |
| 02_recursive_struct | 0 | 442 | 0.0309 | 99 (0) | 57 | 0 | 0 | 9 | 50→0 | ok |
| 03_flexible_array | 0 | 681 | 0.0401 | 135 (1) | 63 | 6 | 3 | 10 | 65→0 | ok |
| 04_tagged_union | 1 | 901 | 0.0528 | 110 (0) | 54 | 11 | 31 | 10 | 50→15 | ok |
| 05_anon_union | 1 | 903 | 0.0559 | 121 (0) | 61 | 8 | 5 | 5 | 51→0 | ok |
| 06_multidim_array | 0 | 422 | 0.0241 | 120 (0) | 73 | 2 | 4 | 7 | 55→0 | ok |
| 07_singly_linked_list | 0 | 234 | 0.0213 | 94 (0) | 34 | 0 | 0 | 13 | 44→0 | ok |
| 08_doubly_linked_list | 1 | 901 | 0.0736 | 144 (1) | 40 | 13 | 8 | 10 | 47→8 | ok |
| 09_binary_tree | 0 | 660 | 0.0391 | 169 (0) | 79 | 1 | 1 | 17 | 56→0 | ok |
| 10_avl_tree | 0 | 901 | 0.0602 | 89 (7) | 27 | 3 | 6 | 17 | 73→22 | ok |
| 11_intrusive_list | 1 | 901 | 0.0653 | 99 (0) | 32 | 3 | 14 | 10 | 72→15 | ok |
| 12_bitfields_packed | 1 | 901 | 0.0571 | 182 (0) | 81 | 25 | 29 | 5 | 73→22 | ok |
| 13_vtable_objects | 0 | 901 | 0.0494 | 151 (3) | 84 | 3 | 3 | 23 | 117→32 | ok |
| 14_array_of_structs | 0 | 901 | 0.0414 | 151 (3) | 101 | 3 | 3 | 8 | 157→54 | ok |
| 15_ast_interpreter | 1 | 901 | 0.0636 | 77 (0) | 11 | 10 | 8 | 23 | 152→151 | ok |
| 16_hash_table | 1 | 901 | 0.0633 | 121 (2) | 54 | 4 | 5 | 11 | 72→4 | Event replay verified 69 entries after standard replay failed (Unsupported: only a let, a store or a return has a value to replace) |
| 17_graph | 1 | 901 | 0.0436 | 122 (0) | 69 | 5 | 9 | 11 | 87→18 | ok |
| 18_opaque_generic | 0 | 310 | 0.0237 | 121 (0) | 59 | 0 | 0 | 11 | 80→0 | ok |
| 19_state_machine | 1 | 901 | 0.0528 | 141 (0) | 57 | 8 | 12 | 13 | 53→7 | ok |
| 20_combined_stress | 0 | 901 | 0.0755 | 75 (1) | 16 | 7 | 20 | 19 | 107→85 | ok |

total cost $0.9969, 15363 s of agent time
