# Carbon-Aware RL Cloud Scheduler — Project Status

Last updated: 2026-12-13. This folder started as a copy of the team repository `CarbonAware-RL-Cloud-Scheduler`
(last commit `c10f834`, 2026-11-23). It was then updated to the current project state; **this folder is now the up-to-date version**.

## 1. Status in one line
- **Done:** literature survey, gap check against full texts, 11-paper set, problem statement (with formal model).
- **Not started:** solution design for the new gaps.
- **No implementation exists yet:** no simulator, no data pipeline, no RL agent, no dashboard, no results.

## 2. What is in this folder
| Path | Content | State |
|---|---|---|
| `reports/Verified_Gaps_and_Problem_Statement.md` | Gaps per group with file and line evidence; 11-paper set; structured problem statement | **Current** |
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
- **Approved papers (11):** G1 P01, P02, P07 · G2 P08 · G3 P21, P15, P24 · G4 P25, P27 · G5 P28, P29.
  7 of 11 have full text here; the PDFs of P01, P02, P07 and P08 are still to be obtained.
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

## 5. Solution: what is missing (checked against `project_research/proposed_approach.md`)
| Gap | Earlier design | Covered? |
|---|---|---|
| G-U1 | State has a point forecast only (§2.1) | No |
| G-U2 | No runtime estimate vs true runtime (§2.1) | No |
| G-C | No held-out-region test (§4) | No |

## 6. Not started
Solution design, simulator environment, carbon and workload data, baselines, RL agents, experiments RQ1–RQ3, dashboard, final paper.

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
