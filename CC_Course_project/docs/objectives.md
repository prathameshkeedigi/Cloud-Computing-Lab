# Project Objectives and Research Questions

**Version:** 2026-12-13. It replaces the earlier version, whose RQ1–RQ5 were literature-survey questions; the survey is now complete.
- Problem: [`problem_statement.md`](problem_statement.md).
- Gaps: [`../reports/Verified_Gaps_and_Problem_Statement.md`](../reports/Verified_Gaps_and_Problem_Statement.md).

## 1. Completed objectives
1. Literature survey (teammate): 31 papers with notes (`../literature_survey/notes/`).
2. Gap check against full texts, and selection of **12 papers**: P01, P02, P07, P08, P15, P21, P24, P25, P27, P28, P29, P31 (P31, the instructor's paper, added 2026-12-13).
3. Problem statement derived from the verified gaps G-U1, G-U2 and G-C.

## 2. Research questions
- **RQ1 (G-U1):** Does giving an RL scheduler a measure of carbon-forecast uncertainty lower realised emissions and deadline misses, compared with the same scheduler given point forecasts only?
- **RQ2 (G-U2):** How do noisy runtime estimates (instead of exact ones) change deadline misses and emissions?
- **RQ3 (G-C):** Does a policy trained on some grid regions keep its benefit on a region not seen in training?

## 3. Objectives still open (each measurable)
- **O1:** point-forecast agent vs uncertainty-aware agent → realised emissions and deadline misses.
- **O2:** exact vs noisy runtime estimates → change in deadline misses and emissions.
- **O3:** train on some regions, test on a held-out region → emissions vs baselines.
- **O4:** baselines:
  - run immediately (carbon-agnostic);
  - threshold rule (P01/P07 style);
  - uncertainty-aware rule (P27 style);
  - point-forecast RL (P21-style input, simplified).

  Any method that uses true runtimes or future carbon values is reported only as a labelled upper bound.

## 4. Status
None of O1–O4 is started: no simulator, data, agent or results yet. See [`../PROJECT_STATUS.md`](../PROJECT_STATUS.md).
