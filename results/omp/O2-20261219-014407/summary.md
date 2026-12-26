# Re-typing /Users/khanh.cao/Documents/Personal/thesis/webasmir/tests/fixtures/samples/bin/O2 with opencode-go/deepseek-v4.1-flash (thinking medium)

| binary | exit | time s | model s | tools s | cost $ | tool calls (err) | claims | retracted | nogoods | fns | holes before→after | replay |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 01_basic_struct | 0 | 1719 | 1706 | 8 | 0.1225 | 86 (0) | 32 | 9 | 18 | 1 | 21→4 | ok |
| 02_recursive_struct | 0 | 1161 | 1033 | 123 | 0.1139 | 189 (0) | 90 | 10 | 11 | 8 | 75→0 | ok |
| 03_flexible_array | 0 | 1739 | 1666 | 68 | 0.1268 | 145 (0) | 77 | 21 | 12 | 3 | 56→2 | ok |
| 04_tagged_union | 0 | 941 | 927 | 10 | 0.0859 | 131 (0) | 45 | 0 | 0 | 3 | 44→4 | ok |
| 05_anon_union | 0 | 1050 | 1040 | 5 | 0.0859 | 120 (0) | 38 | 1 | 2 | 2 | 30→4 | ok |
| 06_multidim_array | 0 | 701 | 685 | 12 | 0.0561 | 81 (0) | 49 | 0 | 0 | 1 | 48→0 | ok |
| 07_singly_linked_list | 0 | 146 | 134 | 8 | 0.0132 | 58 (0) | 21 | 1 | 2 | 5 | 26→2 | ok |
| 08_doubly_linked_list | 0 | 1126 | 1112 | 10 | 0.0845 | 98 (0) | 35 | 3 | 0 | 3 | 30→3 | ok |
| 09_binary_tree | 0 | 317 | 251 | 64 | 0.0228 | 69 (0) | 44 | 0 | 0 | 6 | 43→6 | ok |
| 10_avl_tree | 0 | 1800 | 1681 | 117 | 0.2025 | 226 (1) | 60 | 33 | 25 | 7 | 118→86 | ok |
| 11_intrusive_list | 0 | 1675 | 1654 | 18 | 0.1827 | 110 (1) | 44 | 8 | 18 | 2 | 40→3 | ok |
| 12_bitfields_packed | 0 | 504 | 495 | 6 | 0.0541 | 109 (0) | 48 | 4 | 3 | 2 | 44→2 | ok |
| 13_vtable_objects | 0 | 1518 | 1423 | 92 | 0.1694 | 261 (0) | 96 | 22 | 16 | 19 | 74→0 | ok |
| 14_array_of_structs | 0 | 1137 | 1084 | 51 | 0.1016 | 169 (0) | 89 | 14 | 16 | 3 | 75→7 | ok |
| 15_ast_interpreter | 0 | 858 | 665 | 190 | 0.1594 | 242 (0) | 117 | 28 | 40 | 12 | 88→15 | ok |
| 16_hash_table | 0 | 993 | 948 | 42 | 0.1246 | 165 (0) | 61 | 2 | 0 | 4 | 52→1 | ok |
| 17_graph | 1 | 1800 | 1780 | 17 | 0.1979 | 150 (0) | 9 | 5 | 8 | 6 | 78→76 | ok |
| 18_opaque_generic | 0 | 999 | 951 | 46 | 0.0753 | 174 (3) | 75 | 24 | 22 | 5 | 61→2 | ok |
| 19_state_machine | 0 | 1684 | 1649 | 32 | 0.1223 | 155 (0) | 64 | 28 | 23 | 10 | 50→17 | ok |
| 20_combined_stress | 0 | 1728 | 1610 | 116 | 0.1346 | 157 (0) | 81 | 11 | 22 | 11 | 75→25 | ok |

total cost $2.2359, 23595 s of agent time: 22495 s model, 1035 s tools and engine, 66 s other (agent start-up, MCP start-up, streaming overhead)
