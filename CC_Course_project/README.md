# Carbon-Aware RL Cloud Scheduler (Cloud Computing Course Project)

**Status (2026-12-13):** literature survey and problem statement are done. The solution design is being revised for the new gaps.
**No implementation yet:** there is no simulator, data pipeline, RL agent, dashboard or result.
Full status and verification checkpoints: [`PROJECT_STATUS.md`](PROJECT_STATUS.md).

---

## 1. Topic
Cloud batch jobs can be **delayed** (temporal shifting) or **moved to another region** (spatial shifting) so that they run on
lower-carbon electricity. The project studies an RL scheduler that makes this decision online, for each job.

## 2. Literature survey
- The teammate's survey covered 31 papers: notes in `literature_survey/notes/`, logs, `references.bib`, `papers_master.csv`.
- **Approved set for the project: 11 papers** (cut on 2026-12-13). A paper is kept only if it supports a gap, feeds the implementation, has an available full text, and is from 2021–2026.

| Group | Papers | Role |
|---|---|---|
| G1 Carbon-aware scheduling, no RL | P01, P02, P07 | Rule-based baselines; the best rule differs by region |
| G2 RL scheduling, no carbon | P08 | Optimises energy, not carbon; Double DQN |
| G3 RL + carbon | P21, P15, P24 | Closest work; joint run / wait / move decision |
| G4 Carbon forecasting | P25, P27 | Size of forecast error; forecast uncertainty matters |
| G5 Environments | P28, P29 | RL environment design; simulator with real carbon data |

- **Full texts in this folder:** 7 of 11 (`literature_survey/markdown_papers/`: P15, P21, P24, P25, P27, P28, P29).
  The PDFs of P01, P02, P07 and P08 are still to be obtained; claims about them rest on notes only.
- `P22.md` and `P23.md` are AI-written summaries, not papers, and are not cited as paper text.

Details, with file and line evidence for every gap: [`reports/Verified_Gaps_and_Problem_Statement.md`](reports/Verified_Gaps_and_Problem_Statement.md).

## 3. Gaps (verified against paper text)
- The joint *when + where* decision is **prior work, not a gap**: P21.md line 63; P15.md lines 75, 85; P24.md line 668.

| Gap | Statement | Evidence |
|---|---|---|
| G-U1 | Carbon forecasts are wrong by 4.80–13.93 %, and ignoring this raises emissions by 5–14 %. The checked RL schedulers get point forecasts only | P25.md l.21; P27.md l.17, 296, 302; P21.md l.205 |
| G-U2 | The closest RL scheduler assumes accurate job runtimes; its authors name runtime uncertainty as future work | P21.md l.398 |
| G-C | No checked RL scheduler is tested on a grid region it was not trained on | P21, P15, P24 full texts; P07 (notes only) |

## 4. Problem statement
- **Input per job:** arrival time, deadline, allowed waiting window, eligible regions, runtime **estimate** (not the true runtime).
- **Input per region:** current carbon intensity, forecast, a measure of forecast uncertainty, available capacity.
- **Decision (online, per job):** run now / hold / send to another eligible region.
- **Objective:** minimise realised operational emissions (gCO2), computed from the actual carbon intensity.
- **Constraints:** deadlines, regional capacity.
- **Research questions:**
  - RQ1 (G-U1): does adding forecast-uncertainty features reduce emissions and deadline misses?
  - RQ2 (G-U2): how do noisy runtime estimates change deadline misses and emissions?
  - RQ3 (G-C): does a trained policy keep its benefit on an unseen region?
- **Out of scope:** embodied carbon, real cloud deployment, beating P21's full system.

## 5. Solution
**Not ready.** The current design (`project_research/proposed_approach.md`) does not yet address G-U1, G-U2 or G-C;
see [`PROJECT_STATUS.md`](PROJECT_STATUS.md) §5.

## 6. Folder guide
| Path | Content | State |
|---|---|---|
| `PROJECT_STATUS.md` | Current status, known errors, verification checkpoints | Current |
| `reports/Verified_Gaps_and_Problem_Statement.md` | Gaps with evidence, 11-paper set, problem statement | Current |
| `docs/problem_statement.md` | Formal problem model (what the scheduler knows and does not know, emissions, constraints) | Current |
| `docs/objectives.md` | RQ1–RQ3, objectives O1–O4 | Current |
| `reports/Carbon_Aware_RL_Scheduler_Literature_Survey_Report.docx` | 34-page formal survey report | §5 updated; Tables 7–8 and §6 still from the earlier draft (see its revision note) |
| `literature_survey/` | Notes, logs, converted papers, survey method | Done; approved set marked in `papers_master.csv` |
| `project_research/proposed_approach.md` | Earlier solution draft | Outdated (marked) |
| `docs/project_overview.md`, `architecture/`, `datasets/`, `project_research/existing_approaches.md` | Earlier planning documents | Status note at the top of each |

## 7. Contributors
- Literature survey: Nilakhs ([@Nilakhs](https://github.com/Nilakhs)).
- Gap verification, problem statement, project status: this repository's owner.
