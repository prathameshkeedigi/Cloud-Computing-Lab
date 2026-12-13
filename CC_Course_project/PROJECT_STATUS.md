# Carbon-Aware RL Cloud Scheduler — Project Status

Last updated: 2026-12-14. This folder started as a copy of the team repository `CarbonAware-RL-Cloud-Scheduler`
(last commit `c10f834`, 2026-11-23). It was then updated to the current project state; **this folder is now the up-to-date version**.

## 1. Status in one line
- **Done:** literature survey, gap check against full texts, 12-paper set (instructor's paper P31 added), problem statement (with formal model).
- **Done (2026-12-13/14):** solution implemented and tested in `solution/` (data pipeline, simulator, forecaster with adaptive conformal bands, safety mask, rule baselines, MaskablePPO agent, leave-one-region-out test). Summary for the team: `docs/solution_approach.md`. Checkpoints C12–C17.
- **Not started:** Streamlit dashboard, final report update (Word report not yet updated for P31 or the solution).

## 2. What is in this folder
| Path | Content | State |
|---|---|---|
| `reports/Verified_Gaps_and_Problem_Statement.md` | Gaps per group with file and line evidence; 12-paper set; structured problem statement | **Current** |
| `docs/problem_statement.md` | Formal problem model: information available vs hidden, realised emissions, constraints | **Current** |
| `docs/objectives.md`, `project_research/problem_statement.md`, `project_research/candidate_research_gaps.md` | RQ1–RQ3, O1–O4; short problem statement; outcome of the gap check | **Current** |
| `reports/Carbon_Aware_RL_Scheduler_Literature_Survey_Report.docx` | 34-page formal survey report | §5.2–5.5 updated; revision note on page 1. Tables 7–8 and §6 still show the earlier 35-paper set and draft approach. Title-page placeholders are empty |
| `reports/README.md` | Milestones | **Current** |
| `literature_survey/` | Teammate's survey (31 papers: notes, logs, `references.bib`) | Done; status note added to `README.md` and `Literature_Survey_Report.md` |
| `literature_survey/papers_master.csv` | Master list | New column `Approved_Set_2026_12_13` (11 = Yes) |
| `literature_survey/verification_log.csv` | Teammate's verification log | New column `Full_Text_In_Repo_2026_12_13` (9 = Yes; P22, P23 = summary only) |
| `literature_survey/markdown_papers/` | 11 converted texts: P15, P21–P30 | 9 real full texts; `P22.md`, `P23.md` are AI-written summaries |
| `project_research/proposed_approach.md` | Earlier MDP draft | **Outdated**, marked at the top (§5) |
| `docs/project_overview.md`, `docs/research_methodology.md`, `architecture/`, `datasets/`, `project_research/existing_approaches.md` | Earlier planning documents | Kept; status note at the top of each |
| `literature_survey/scripts/pdf_to_markdown.py` | PDF converter | The only code in the project |

## 3. Problem statement (summary)
- **Approved papers (12):** G1 P01, P02, P07, P31 · G2 P08 · G3 P21, P15, P24 · G4 P25, P27 · G5 P28, P29.
  8 of 12 have full text here (P31 = instructor's paper; its full text `literature_survey/markdown_papers/P31.md` is kept out of the public repository); the PDFs of P01, P02, P07 and P08 are still to be obtained.
- **Gaps:**
  - G-U1: carbon-forecast uncertainty is not given to RL schedulers;
  - G-U2: job runtime is assumed accurate (P21.md l.398);
  - G-C: no test on an unseen grid region.
- **Decision per job, online:** run now / hold / send to another eligible region.
- **Objective:** minimise realised gCO2 (actual carbon intensity), keeping deadline misses low, under regional capacity.
- **Rule:** true runtimes and future carbon values are hidden from every method; using them is allowed only in a labelled upper bound.

## 4. Known errors
| # | Error | State |
|---|---|---|
| 1 | Word report Gap A ("only P21 decides when and where") | **Fixed** (§5.2 rewritten) |
| 2 | `Literature_Survey_Report.md` §8 "four" gaps but lists three | **Fixed** ("three") |
| 3 | P27, P28 identifiers in the CSVs: per the Session 18 audit, the P28 arXiv ID points to another paper and the P27 link is broken | **Not fixed.** The corrected DOIs were not re-verified today, so the CSV values are left unchanged |
| 4 | P14, F04, S02 records (Session 18 audit) | Not fixed; these papers are outside the approved set |
| 5 | `verification_log.csv` marks every entry "Verified" | Not changed; the new column shows which full texts are actually in the repository |
| 6 | P25 "9.96 %" claimed missing (my error) | **Withdrawn:** it is in P25.md l.67 |
| 7 | All G1 and G2 claims rest on notes only | Open until the PDFs of P01, P02, P07 and P08 are added |

## 5. Solution: how each gap is covered (details: `docs/solution_approach.md`)
| Gap | Solution | Result (test period) |
|---|---|---|
| G-U1 | Ridge forecast + adaptive conformal bands used in the decision | Coverage 90.5 % (target 90 %), C16; uncertainty-aware policies beat point versions at D = 170, 510 g (C15, C17) |
| G-U2 | Scheduler sees only ŵ; expected runtime overlap; safety mask ŝ = ⌊d − Q_β·ŵ⌋ | Miss rate 0 in main runs; ≤ 0.03 % under tight deadlines (C15) |
| G-C | Region-agnostic features and actions; leave-one-region-out test | **Not met by the RL agent** (C17); the rule `greedy_ua` needs no training |

## 6. Not started
Streamlit dashboard; update of the Word report; final paper.

## 7. Verification checkpoints
"Pass" means the check was run and its output matched the claim.

| ID | Date | Claim | How it was checked | Result |
|---|---|---|---|---|
| C1 | 2026-12-13 | This folder was an exact copy of the team repo (without `.git` and `CONTRIBUTING.md`) | MD5 of every file, source vs copy: 77 vs 77 files, `diff` empty | Pass |
| C2 | 2026-12-13 | Git sees every copied file | `git status -uall`: 78 untracked files, 0 ignored | Pass |
| C3 | 2026-12-13 | Only one code file exists | File listing: the only `*.py` is `literature_survey/scripts/pdf_to_markdown.py` | Pass |
| C4 | 2026-12-13 | 9 of 11 markdown papers are real full texts | Conversion header and reference list present; P22, P23 have neither (1,666 and 1,168 words) | Pass |
| C5 | 2026-12-13 | The earlier design does not cover G-U1, G-U2, G-C | Read `project_research/proposed_approach.md` §2–§4 | Pass (not covered) |
| C6 | 2026-12-13 | The joint when + where decision is prior work | Printed and read P21.md l.63; P15.md l.75, 85; P24.md l.668 | Pass |
| C7 | 2026-12-13 | README matches this status | Every linked file exists; every number appears in a cited source | Pass |
| C8 | 2026-12-13 | Every paper line cited in README, this file and the gaps file says what we claim | Printed each line: P21 l.63, 205, 398; P15 l.75, 85; P24 l.35, 67, 668; P25 l.21, 67; P27 l.17, 296, 302; P28 l.300 | Pass after 2 fixes: P24 "l.666" was a heading (now l.668 / l.35, 67); the "9.96 % missing" claim withdrawn |
| C9 | 2026-12-13 | CSV edits only added one column each | Script re-read each CSV: same row count (37; 42), all original columns identical; Yes counts 11 and 9 | Pass |
| C10 | 2026-12-13 | Word report §5.2–5.5 replaced; revision note added | Re-opened the .docx with python-docx: paragraphs 12, 181–201 hold the new text; 267 paragraphs; the file opens | Pass. **Not checked:** visual layout in Word (no renderer on this laptop) |
| C11 | 2026-12-13 | Instructor's paper added as P31 (G1): `literature_survey/markdown_papers/P31.md` (509 lines, 9 pages, converted with the repo script) and note `literature_survey/notes/P31_GreenShift_Contested_Regime_Migration.md` | Printed all 35 lines cited in the note; each says what the note claims. CSV rows inserted with a script: `git diff` shows exactly 1 added line per CSV | Pass. P31 is not listed as published and `P31.md` line 13 holds author e-mail addresses: **`P31.md` is kept out of the public repository** (`.gitignore`, decided 2026-12-14); the note is public |
| C12 | 2026-12-13 | Step 1 data. Carbon: EIA-930 2024 hourly generation by fuel (2 files, MD5 75669ae2…, 545f3011…) × P25 Table 1 direct factors (P25.md l.95) → `solution/data/processed/carbon_2024.csv` (12 balancing authorities, 8,787 h; missing 3–27 h per region). Jobs: Parallel Workloads Archive SDSC-SP2 cleaned log (MD5 0da1d04f…; 59,715 jobs; 53,999 with valid runtime and requested time; median true/requested ratio 0.157, 7.66 % ran over the request) | ERCO 2024-03-15 18:00 UTC recomputed by hand from the raw row: 151.003 = file value 151.003. Unknown-fuel share 0.0 in all 12 regions | Pass |
| C13 | 2026-12-13 | Contested check (P31.md l.252 definition): with all 12 regions, BPAT is cleanest in 97.5 % of hours (uncontested, as P31 found). Chosen set CISO, ERCO, ISNE, NYIS, TVA: leader shares 30.3 / 5.4 / 20.1 / 14.7 / 29.5 %, 1,190 leader changes, mean spread 131.1 g/kWh → **contested** | `solution/src/contested.py`, output `solution/results/contested_subsets.csv`. Contested fraction of subsets: 59.1 % (pairs) to 58.3 % (5-sets), differs from P31's 15.9 % (other regions; P31 adjusts for PUE); the cause was not investigated | Pass |
| C14 | 2026-12-13 | Simulator + rule baselines (step 2). Tests `solution/tests/test_sim.py`: 10 passed (11.4 s). Leak tests are sensitive: 4 injected leaks were caught (M1 obs sees C[t] → 2 failed; M2 forecast uses current-hour data → 2 failed; M3 safe start uses true runtime → 4 failed; M4 agent sees true runtime → 4 failed); code restored, 10 passed. Baselines on test split (6,575 jobs, seasonal-naive forecast, Q = 0, β = 0.05, Q_β = 1.0006): see `solution/results/baselines_seasonal.csv`. Hindsight bound ≤ every policy for D = 0, 170, 510 g (holds). | Miss rate 0.0 for all policies: overruns are short (test: 10.0 % of jobs exceed request, median 33 s) and deadlines have 12 h slack, so the P3 bound is not stressed by this setting. Overrun share differs calib 6.1 % vs test 10.0 % (exchangeability not exact). Overflow starts (capacity exceeded at forced start) 0–32 jobs, reported. Forecast is a placeholder until step 3. | Pass |
| C15 | 2026-12-13 | Forecaster + conformal bands (step 3). Ridge per region (features: last 24 h, same 24 h one week earlier, hour of day; penalty 1.0 fixed, not tuned), fitted Jan–Aug; split-conformal half-widths per region and horizon (alpha = 0.10) from Sep–Oct residuals. Tests `solution/tests/test_forecast.py` (no-leak ×2, band sanity, P2 synthetic, P3 synthetic worst-case policy ×2): all pass; full suite 16 passed. 4 injected bugs caught (M5 forecaster sees current hour → 2 failed; M6 bands from test residuals → 4 failed; M7 safe start at median → 2 failed; M8 bands at 80 % → 1 failed); restored, 16 passed. Real test period (`solution/results/step3_*.csv`): MAE ridge 9.79 vs seasonal naive 11.44 g/kWh (k=0: 4.06 vs 11.39; k=23: 11.24 vs 11.49). Baselines with ridge (`results/baselines_ridge.csv`): greedy_ua saves 2.24 / 4.42 / 6.46 % vs place_now for D = 0 / 170 / 510 g; greedy_point 1.21 / 2.26 / 3.64 %; hindsight bound 7.15 / 9.04 / 11.43 %; bound ≤ every policy. Ablation (`results/step3_ablation.csv`): expected runtime alone 1.32 / 3.87 / 5.33 %; adding the band gives the greedy_ua figures. | **P2 not met on real data:** band coverage 88.4 % overall vs 90 % target; CISO 84.2, ERCO 81.3, ISNE 80.4, NYIS 99.8, TVA 96.2 % (min cell 76.5 %). Cause consistent with a change between Sep–Oct and Nov–Dec (exchangeability not holding); not further investigated. **P3:** miss rate among admitted jobs ≤ 0.03 % for windows 0, 1, 2, 12 h, even for the worst-case policy, although the share of test jobs with w/ŵ > Q_beta is 9.1 % vs 4.9 % in calib: the bound held because of whole-hour rounding slack, not because its premise held. Window 0: 2,062 of 6,575 jobs not admitted (s_hat < a), 2.94 % misses over all jobs. Single run, no confidence intervals. | Pass (with stated shortfall) |
| C16 | 2026-12-14 | Adaptive conformal bands (ACI, Gibbs & Candès 2021) replace split bands for the test period: alpha_target 0.10, gamma 0.05 fixed (chosen so the deterministic bound is about ±3 % at ~1,440 test hours, not tuned). Delayed feedback (outcome of horizon k known at slot t+k+1) handled by k+1 interleaved ACI copies (Joulani et al. 2013 reduction). Policy view caps an infinite band at the largest calibration residual; coverage is measured on the uncapped band. Tests: no-leak for ACI ×2, ACI bound under a forced shift (split loses coverage there; ACI meets its bound), ACI bound on real data; full suite 20 passed. Injected bugs caught: M9 update uses current-hour outcome → 4 failed; M10 update sign flipped → 2 failed; restored, 20 passed. Real test period (`solution/results/step3_aci_coverage.csv`): coverage 90.5 % overall (90.0 % on finite bands), per cell 87.8–98.7 %; per region CISO 88.7, ERCO 88.9, ISNE 88.9, NYIS 94.7, TVA 91.4 %; infinite bands 4.9 % of cells; mean finite half-width 21.85 vs 23.23 g/kWh (split). Deterministic per-copy bound holds in every cell. Baselines with ACI (`results/baselines_aci.csv`): greedy_ua 2.02 / 4.83 / 6.67 % vs place_now for D = 0 / 170 / 510 g; bound ≤ every policy. | **Disclosure:** a first ACI version (one copy, delayed updates) was tried on the test period and rejected: 28.6 % infinite bands, 85.9 % coverage on finite bands. The interleaved version was chosen after seeing that result. ACI guarantees long-run average coverage, not coverage per cell or per hour. Single run, no confidence intervals. | Pass |
| C17 | 2026-12-13 | RL dispatcher (step 4): MaskablePPO, region-agnostic ranked actions, safety + capacity masks from Sim, reward = −(realised gCO2 − same job's run-now-home gCO2)/1000 (policy-independent constant per job, objective unchanged). Tests `solution/tests/test_rl.py`: features ignore true runtimes and present/future carbon (free-capacity features excluded, as in V5; shown to be the only differing features), reward equals simulator accounting; full suite 25 passed. Injected leaks caught: M12 agent sees true runtime → 2 failed; M13 features read current-hour carbon → 2 failed; control change (not a leak) → 5 passed. 500k steps per model, checkpoint chosen on calibration period (D = 170), test used once. Test results (`solution/results/rl/rl_eval_all.csv`, `rl_summary.csv`), saving vs place_now, mean ± sd over 3 seeds, D = 0 / 170 / 510 g: RL-ua 2.17 ± 0.07 / 4.18 ± 0.05 / 6.24 ± 0.00 %; RL-point 2.15 ± 0.09 / 3.10 ± 0.08 / 4.68 ± 0.25 %; greedy_ua 2.02 / 4.83 / 6.67 %; greedy_point 1.21 / 2.26 / 3.64 %. Hindsight bound ≤ RL in all 33 test evaluations (asserted); miss rate 0. | **Findings stated as measured:** (1) uncertainty-aware RL beats point RL at D = 170 and 510 and ties at D = 0; (2) RL beats the matching rule for point inputs at every D; (3) RL-ua beats greedy_ua only at D = 0; greedy_ua is best at D = 170 and 510; (4) **G-C not met by RL:** leave-one-region-out models (trained on 4 regions, tested on all 5) save −3.3 / −7.6 / −2.4 / −5.8 / −4.4 % at D = 0 (excluding CISO / ERCO / ISNE / NYIS / TVA) and 3.97–5.27 % at D = 510, below the in-distribution model; greedy_ua needs no training and is unaffected; cause not investigated. (5) Best checkpoint was the first (51,200 steps) for seeds 0 and 2: validation did not improve with more training. Hypothesis "RL equals start-now in cheapest uncertainty-aware region" tested and rejected (that rule: 4,469 vs RL 4,288 kg at D = 510). Single test period; n = 3 seeds; no significance test. The 4,096-step smoke model `ua_s99` is excluded. | Pass (with stated negative results) |
