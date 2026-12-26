# Re-typing /Users/khanh.cao/Documents/Personal/thesis/webasmir/tests/fixtures/samples/bin/O0 with opencode-go/deepseek-v4.1-flash (thinking medium)

| binary | exit | time s | model s | tools s | cost $ | tool calls (err) | claims | retracted | nogoods | fns | holes before→after | replay |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 01_basic_struct | 1 | 1801 | 1789 | 8 | 0.1274 | 108 (0) | 8 | 3 | 1 | 10 | 91→83 | ok |
| 02_recursive_struct | 0 | 155 | 144 | 6 | 0.0105 | 50 (0) | 22 | 0 | 0 | 9 | 45→0 | ok |
| 03_flexible_array | 0 | 489 | 463 | 22 | 0.0466 | 139 (0) | 68 | 1 | 1 | 10 | 59→0 | ok |
| 04_tagged_union | 0 | 403 | 390 | 9 | 0.0586 | 129 (0) | 30 | 2 | 9 | 10 | 41→0 | ok |
| 05_anon_union | 0 | 897 | 860 | 32 | 0.0825 | 135 (0) | 59 | 18 | 10 | 5 | 42→1 | ok |
| 06_multidim_array | 0 | 276 | 244 | 28 | 0.0255 | 110 (0) | 59 | 7 | 9 | 7 | 52→0 | ok |
| 07_singly_linked_list | 0 | 307 | 293 | 9 | 0.0233 | 88 (0) | 31 | 0 | 0 | 13 | 37→0 | ok |
| 08_doubly_linked_list | 0 | 456 | 436 | 16 | 0.0405 | 147 (0) | 60 | 7 | 6 | 10 | 39→1 | ok |
| 09_binary_tree | 0 | 315 | 289 | 24 | 0.0216 | 145 (0) | 70 | 0 | 0 | 17 | 51→0 | ok |
| 10_avl_tree | 0 | 1004 | 960 | 41 | 0.0737 | 198 (0) | 91 | 9 | 4 | 17 | 68→5 | ok |
| 11_intrusive_list | 0 | 1134 | 1071 | 61 | 0.0916 | 191 (0) | 76 | 19 | 19 | 10 | 68→10 | ok |
| 12_bitfields_packed | 0 | 1543 | 1511 | 30 | 0.1642 | 229 (0) | 74 | 12 | 9 | 5 | 66→6 | ok |
| 13_vtable_objects | 0 | 878 | 743 | 133 | 0.0749 | 262 (0) | 126 | 9 | 8 | 23 | 99→0 | ok |
| 14_array_of_structs | 0 | 1011 | 795 | 213 | 0.0851 | 234 (0) | 154 | 10 | 1 | 8 | 153→0 | ok |
| 15_ast_interpreter | 1 | 1800 | 1742 | 56 | 0.1067 | 111 (0) | 27 | 21 | 24 | 23 | 141→108 | ok |
| 16_hash_table | 0 | 331 | 305 | 24 | 0.0262 | 88 (0) | 37 | 3 | 2 | 11 | 68→1 | ok |
| 17_graph | 0 | 1304 | 1059 | 243 | 0.0751 | 186 (0) | 94 | 8 | 24 | 11 | 76→12 | ok |
| 18_opaque_generic | 0 | 372 | 360 | 10 | 0.0367 | 106 (0) | 36 | 1 | 1 | 11 | 76→0 | ok |
| 19_state_machine | 0 | 1016 | 974 | 39 | 0.0728 | 169 (0) | 64 | 32 | 36 | 13 | 42→7 | ok |
| 20_combined_stress | 0 | 1208 | 1027 | 178 | 0.0856 | 287 (0) | 142 | 39 | 17 | 19 | 95→12 | ok |

total cost $1.3291, 16700 s of agent time: 15454 s model, 1182 s tools and engine, 64 s other (agent start-up, MCP start-up, streaming overhead)
