# Problem Statement (summary)

**Version:** 2026-12-13. It replaces the earlier draft, which had three levers: when, where and elastic scaling.
- Full formal version: [`../docs/problem_statement.md`](../docs/problem_statement.md).
- Evidence: [`../reports/Verified_Gaps_and_Problem_Statement.md`](../reports/Verified_Gaps_and_Problem_Statement.md) §3.0.

- **Setting:** cloud batch jobs arrive online; each has a deadline, a permitted waiting window, eligible regions and a runtime **estimate** (the true runtime is unknown until the job ends).
- **Per region:** current carbon intensity, a forecast, a measure of that forecast's uncertainty, and capacity.
- **Decision per job:** run now / hold / send to another eligible region.
- **Objective:** minimise realised emissions (computed from the actual carbon intensity) while keeping deadline misses low.
- **Gaps addressed:**
  - G-U1: forecast uncertainty is not used by RL schedulers;
  - G-U2: runtimes are assumed accurate;
  - G-C: no test on an unseen region.
- **Research questions:**
  - RQ1: does forecast-uncertainty information reduce emissions and misses?
  - RQ2: what is the effect of noisy runtime estimates?
  - RQ3: does a policy keep its benefit on an unseen region?
