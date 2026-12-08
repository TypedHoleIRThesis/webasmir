# Second batch (after fixing P2, P3, P4) vs first batch, 2026-11-22

Model `commandcode/deepseek/deepseek-v4.1-flash`, omp, thinking medium, 4 jobs, 15 min per binary.
First batch: `O0-20261122-161704` (before the fixes). This batch: `O0-20261122-195312`.
One run per binary on each side, so per-binary differences include model variance.

| | before | after |
|---|---|---|
| exit 0 / replay ok | 20/20 | 20/20 |
| nogoods | 234 | 225 |
| retractions | 233 | 205 |
| claims | 1639 | 1717 |
| open holes after the run | 296 / 1617 | 153 / 1620 |
| cost | $0.92 | $0.89 |

Programs targeted by the fixes improved: 08 nogoods 17→9, 10 47→7, 11 15→0, 19 29→18; 07 declares a separate
`List {head, tail, count, sum}`. 15 open holes 101→16.

Programs with more nogoods (01 7→19, 05 2→15, 17 7→21, 20 10→29) were checked:
- 01: "ptr is [8,8,ptr] but accesses 4 bytes": `Vec3f pos` arrives in xmm0/xmm1; the lifter reads the `edx`
  written at 401524 as the live-in rdx (`label`, a pointer). Same nogood and witness as in the first batch. P1.
- 05, 17: integer width (`movzx` byte/word into 4/8-byte classes). P5 (+ unions in 05).
- 20: the agent declared two conflicting structs (`Node`, `Item`) for one object; all retracted. Model.
No regression from the fixes was found. An A/B replay of the same claim log with the fixes off is not a
valid comparison: claims name holes by number (`?T93`), and the numbering changes when fake returns go.

Largest remaining sources of nogoods: P1 (SSE/float), P5 (integer width), unions/bit-fields.
