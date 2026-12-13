# Carbon-Aware RL Cloud Scheduler — Project Status

Last updated: 2026-12-13. This folder is a copy of the team repository `CarbonAware-RL-Cloud-Scheduler`
(last commit `c10f834`, 2026-11-23), plus files added afterwards (marked **new** below).

## 1. Status in one line
Literature survey and problem statement are done. The solution design must be revised for the new gaps.
**No implementation exists yet** (no simulator, no data pipeline, no RL agent, no dashboard, no results).

## 2. What is in this folder

| Path | Content | State |
|---|---|---|
| `literature_survey/` | Survey by the teammate: 31 paper notes (`notes/`), logs, `references.bib`, `papers_master.csv` | Done; known errors in §4 |
| `literature_survey/markdown_papers/` | 11 converted texts: P15, P21–P30 | 9 are real full texts; `P22.md`, `P23.md` are AI-written summaries, not papers |
| `literature_survey/Literature_Survey_Methodology.md` | Survey method (**new**) | Done |
| `reports/Verified_Gaps_and_Problem_Statement.md` | Gaps per group with line-level evidence; the approved 11-paper set; structured problem statement (§3.0) (**new**) | **Current version: use this** |
| `reports/Carbon_Aware_RL_Scheduler_Literature_Survey_Report.docx` | 34-page formal survey report (**new**) | **Outdated:** old Gap A and a problem statement close to P21; title-page placeholders empty |
| `project_research/proposed_approach.md` | MDP design (state, action, reward), PPO / Double DQN, validation plan | **Outdated:** does not address the new gaps (§5) |
| `docs/`, `architecture/`, `datasets/` | Planning documents | Pre-implementation; written before the gap revision |
| `literature_survey/scripts/pdf_to_markdown.py` | PDF converter | The only code in the project |

## 3. Problem statement (summary; full version in `reports/Verified_Gaps_and_Problem_Statement.md` §3.0)
- **Approved papers (11):** G1 P01, P02, P07 · G2 P08 · G3 P21, P15, P24 · G4 P25, P27 · G5 P28, P29.
  7 of 11 have full text in this folder; the PDFs of P01, P02, P07, P08 are still to be obtained.
- **Gaps:**
  - G-U1: carbon-forecast uncertainty is not given to RL schedulers;
  - G-U2: job runtime is assumed accurate (P21.md line 398);
  - G-C: no test on an unseen grid region.
- **Decision per job, online:** run now / hold / send to another eligible region.
- **Objective:** minimise realised gCO2 under deadlines and regional capacity.

## 4. Known errors not yet fixed
1. The Word report's Gap A ("only P21 decides when and where") is wrong: P15 and P24 also do (P15.md lines 75, 85; P24.md line 666).
2. `literature_survey/Literature_Survey_Report.md` §8 says "four critical research gaps" but lists three.
3. P14, F04, P27, P28 and S02 records in the CSV files have link or author errors; `verification_log.csv` marks every entry "Yes".
4. P25's "9.96 % average MAPE" (teammate report) is not in the P25 text; the verified range is 4.80–13.93 % (P25.md line 21).
5. All G1 and G2 claims rest on notes only (no full texts).

## 5. Solution: what is missing (checked against `project_research/proposed_approach.md`)
| Gap | Current design | Covered? |
|---|---|---|
| G-U1 | State has a point forecast only (line 47) | No |
| G-U2 | No runtime estimate vs true runtime (line 46) | No |
| G-C | No held-out-region test in the validation plan (lines 71–79) | No |

Also in that file:
- it cites P09 and F04 (lines 65–66), both outside the approved set;
- it plans an Alibaba microservice trace (line 74), but the problem covers batch jobs;
- its "perfect foresight" baseline (line 79) uses future knowledge and may only be reported as an upper bound.

## 6. Not started
Simulator environment, carbon and workload data, baselines, RL agents, experiments RQ1–RQ3, dashboard, final paper.

## 7. Verification checkpoints
Each progress step is recorded with how it was checked. "Pass" means the check was run and its output matched.

| ID | Date | Claim | How it was checked | Result |
|---|---|---|---|---|
| C1 | 2026-12-13 | This folder is an exact copy of the team repo (without `.git` and `CONTRIBUTING.md`) | MD5 of every file, source vs copy: 77 vs 77 files, `diff` empty | Pass |
| C2 | 2026-12-13 | Git sees every copied file in `Cloud-Computing-Lab` | `git status -uall`: 78 untracked files (77 + methodology), 0 ignored | Pass |
| C3 | 2026-12-13 | Only one code file exists | File listing: the only `*.py` is `literature_survey/scripts/pdf_to_markdown.py` | Pass |
| C4 | 2026-12-13 | 9 of 11 markdown papers are real full texts | Conversion header and reference list present; P22, P23 have neither (1,666 and 1,168 words) | Pass |
| C5 | 2026-12-13 | The current design does not cover G-U1, G-U2, G-C | Read `project_research/proposed_approach.md` lines 44–79 | Pass (gaps not covered) |
| C6 | 2026-12-13 | The joint when + where decision is prior work, not a gap | P21.md line 63; P15.md lines 75, 85; P24.md line 666 | Pass |
| C7 | 2026-12-13 | README rewritten to match this status; the old README's unverified claims removed (badges, "30/30 complete", uncited percentages) | Every file the README links to exists (path check); every number in it appears in this file or in `reports/Verified_Gaps_and_Problem_Statement.md` | Pass |
