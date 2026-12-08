# Batch O0-20261123-133113 vs O0-20261122-195312

Same model and settings (DeepSeek v4.1 Flash via omp, thinking medium, 4 jobs, 15 min per binary).
Code change since 195312: only the view fix that prints parameter names in function bodies.
The first batch (O0-20261122-161704) is no longer in results/omp; its totals below come from the earlier notes.

| | 161704 | 195312 | 133113 |
|---|---|---|---|
| claims | 1639 | 1717 | 1528 |
| retractions | 233 | 205 | 208 |
| nogoods | 234 | 225 | 295 |
| open holes after (of ~1620) | 296 | 153 | 343 |
| cost | $0.92 | $0.89 | $0.92 |
| exit != 0 | 0 | 0 | 1 (15: 15-min limit) |
| replay mismatches | 0 | 0 | 0 |

Per program (nogoods / open holes after), 195312 -> 133113:
01 19/21 -> 28/81, 04 38/5 -> 70/0, 11 0/0 -> 22/19, 14 3/1 -> 20/75, 15 24/16 -> 14/72,
17 21/10 -> 9/0, 18 0/16 -> 8/4, 19 18/2 -> 14/18, 20 29/26 -> 39/21; others within a few.

## What drives the differences (no lifter change in between)
- 01: the agent stopped after 41 claims (100 before) and declared the remaining holes irreducible
  (truncation of a pointer-derived value into 4-byte fields; 256-bit SSE temporaries, P1).
- 11: the agent typed a list link pointer as the container struct (ListHead of size 16 used at +16..+72):
  intrusive list / container_of, outside the type language. 195312 avoided that claim.
- 14: Stats declared with an array field; 8-byte chunk stores at +8..+48 (`mov [rax+8], rbx; mov [rax+16], rcx`, @401bf9, @401d45)
  were then read as field accesses. These are struct copies the P4 fix does not recognise
  (two registers interleaved). In 195312 the agent never made the claim that exposes them. Open: extend S-Access block copies.
- 15: hit the 15-min limit with 72 holes open.
- 04: unions (P6); the agent tried more struct layouts.

Conclusion: run-to-run variance of the agent is large (per-program nogoods change by 10-30 with no code change),
so single-run per-program comparisons are not meaningful; report means over several runs.
New lifter gap found: interleaved-register block copies (14).
