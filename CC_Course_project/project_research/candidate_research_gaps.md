# Research Gaps

**Version:** 2026-12-13. The three *candidate* gaps below were checked against the paper full texts.
Final gaps with evidence: [`../reports/Verified_Gaps_and_Problem_Statement.md`](../reports/Verified_Gaps_and_Problem_Statement.md).

## Outcome of the check
| Earlier candidate gap | Result | Final gap |
|---|---|---|
| 1. RL under carbon-forecast uncertainty | **Kept.** The checked RL schedulers use point forecasts only (P21.md l.205); forecast error is 4.80–13.93 % by region (P25.md l.21); ignoring uncertainty raised emissions by 5 % and 14 % in P27's case studies (P27.md l.17, 296, 302). The earlier "errors exceed 20–30 %" had no source and is removed. | **G-U1** |
| 2. Joint temporal + spatial scheduling | **Refuted.** P21 (l.63), P15 (l.75, 85) and P24 (l.668) already decide when and where per job. Kept as the setting, not as a contribution. | — |
| 3. Generalisation across regional grids | **Kept.** No checked RL scheduler (P21, P15, P24) tests an unseen region; that fixed rules are region-dependent rests on the P07 notes only. | **G-C** |
| (new) | P21's authors state that their model "assumes accurate job runtime estimation" (P21.md l.398). | **G-U2** |
