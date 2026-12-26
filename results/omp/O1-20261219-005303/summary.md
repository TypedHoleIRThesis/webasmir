# Re-typing /Users/khanh.cao/Documents/Personal/thesis/webasmir/tests/fixtures/samples/bin/O1 with opencode-go/deepseek-v4.1-flash (thinking medium)

| binary | exit | time s | model s | tools s | cost $ | tool calls (err) | claims | retracted | nogoods | fns | holes before→after | replay |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 01_basic_struct | 0 | 1531 | 1511 | 16 | 0.1018 | 79 (0) | 41 | 16 | 27 | 1 | 21→0 | ok |
| 02_recursive_struct | 0 | 352 | 336 | 12 | 0.0245 | 100 (0) | 47 | 0 | 0 | 9 | 44→4 | ok |
| 03_flexible_array | 0 | 1334 | 1285 | 44 | 0.1107 | 161 (0) | 69 | 12 | 8 | 3 | 52→0 | ok |
| 04_tagged_union | 0 | 1118 | 1096 | 18 | 0.0900 | 129 (0) | 53 | 0 | 0 | 3 | 52→5 | ok |
| 05_anon_union | 0 | 821 | 810 | 6 | 0.0557 | 96 (0) | 38 | 8 | 3 | 2 | 30→2 | ok |
| 06_multidim_array | 0 | 845 | 830 | 11 | 0.0654 | 96 (0) | 45 | 0 | 0 | 1 | 43→0 | ok |
| 07_singly_linked_list | 0 | 485 | 473 | 8 | 0.0338 | 94 (0) | 33 | 0 | 0 | 5 | 25→1 | ok |
| 08_doubly_linked_list | 0 | 373 | 362 | 7 | 0.0265 | 68 (0) | 39 | 0 | 0 | 3 | 34→0 | ok |
| 09_binary_tree | 0 | 448 | 428 | 17 | 0.0429 | 106 (0) | 38 | 4 | 4 | 7 | 31→1 | ok |
| 10_avl_tree | 0 | 958 | 939 | 17 | 0.0657 | 141 (0) | 53 | 1 | 1 | 9 | 45→0 | ok |
| 11_intrusive_list | 0 | 672 | 658 | 12 | 0.0673 | 90 (0) | 45 | 7 | 3 | 4 | 29→0 | ok |
| 12_bitfields_packed | 0 | 1152 | 1121 | 30 | 0.0884 | 196 (0) | 115 | 12 | 5 | 2 | 100→1 | ok |
| 13_vtable_objects | 0 | 983 | 912 | 68 | 0.0683 | 204 (0) | 103 | 15 | 13 | 19 | 88→1 | ok |
| 14_array_of_structs | 0 | 878 | 822 | 54 | 0.0863 | 162 (0) | 99 | 0 | 0 | 3 | 95→0 | ok |
| 15_ast_interpreter | 0 | 1309 | 1184 | 123 | 0.0965 | 230 (0) | 79 | 21 | 22 | 14 | 73→9 | ok |
| 16_hash_table | 0 | 802 | 785 | 16 | 0.0769 | 105 (0) | 53 | 2 | 0 | 5 | 51→0 | ok |
| 17_graph | 0 | 1637 | 1535 | 99 | 0.1343 | 177 (0) | 85 | 23 | 21 | 6 | 78→21 | ok |
| 18_opaque_generic | 0 | 358 | 347 | 9 | 0.0329 | 89 (3) | 43 | 0 | 0 | 6 | 66→0 | ok |
| 19_state_machine | 0 | 1134 | 1096 | 36 | 0.0774 | 158 (0) | 85 | 14 | 16 | 10 | 61→7 | ok |
| 20_combined_stress | 0 | 1198 | 1057 | 139 | 0.1147 | 199 (0) | 95 | 32 | 70 | 11 | 82→2 | ok |

total cost $1.4601, 18388 s of agent time: 17587 s model, 740 s tools and engine, 62 s other (agent start-up, MCP start-up, streaming overhead)
