# P31 — Where Carbon-Aware Migration Actually Applies: Measuring the Contested Regime, and Deciding Within It (GreenShift)

**Authors:** Dheeraj Kumar, Mohammad Sadiq (KLE Technological University, Hubballi)
**Source:** PDF supplied by the course instructor (9 pages, IEEE two-column format). The PDF states no venue, year or DOI. The PDF file was created on 2026-08-17 (file metadata).
**Full text:** `literature_survey/markdown_papers/P31.md` (converted 2026-12-13 with `literature_survey/scripts/pdf_to_markdown.py`, engine pymupdf4llm). All line numbers below refer to that file. **That file is not in the public repository** (the paper is unpublished and the file contains author e-mail addresses); ask the team for the PDF.
**Group:** G1 (carbon-aware scheduling without RL). The decision rule is a set of gates with conformal calibration (lines 97–105); RL appears only as a baseline (line 302).
**Note written by:** Claude, from the full text. Every claim has a line reference.

---

## 1. Problem addressed
- **Where spatial migration applies at all.** On all three grids (Great Britain, United States, Europe), a single region is the cleanest in every interval of the full region set (line 241). Only 15.9 % of region subsets and 23.7 % of region pairs are *contested*, meaning no region leads more than 90 % of intervals (lines 15, 252).
- **When to relocate a running stateful workload** (e.g. a PostgreSQL database) inside a contested set (line 31). Relocation has a one-off carbon cost and repays only per slot, while the workload keeps running (lines 37–41).
- **Two hidden quantities make the decision hard:**
  - the remaining lifetime, which is not observable and is heavy tailed (Weibull shape 0.205; mean-to-median ratio near 1500) (line 39);
  - the forecast differential between regions (line 39).
- A *wasted migration* is one that fails to repay its own cost. Among relocations a cost-aware rule accepts, 32.8–36.6 % are wasted (line 41).

## 2. Approach
- **Emission per slot** (Eq. 1, line 111): e_j(t) = P Δ γ_j c_j(t), where γ_j is PUE (power usage effectiveness: total facility power ÷ IT power) and c_j(t) is carbon intensity.
- **Measured migration cost** (Eqs. 2–3, lines 121, 129):
  - transfer time T(G) = τ0 + 8G/(κB);
  - cost M(a,b,t) = α c_a(t) + β c_b(t) + δ;
  - coefficients measured on PostgreSQL 16 over an emulated 100 Mbit, 40 ms link (line 235).
- **Per-slot saving** (Eq. 4, line 137): δ_ab(t) = P Δ (γ_a c_a(t) − γ_b c_b(t)).
- **Remaining lifetime:** Kaplan–Meier survival S(k | ℓ) = P(L > ℓ + k | L > ℓ), with left truncation and right censoring, fitted on 5.56 million Azure VMs (Eq. 5, lines 173–179).
- **Three admission gates** (lines 207–217; Algorithm 2, lines 181–203):
  - Feasibility: m < W(ℓ), with W(ℓ) = Σ_k S(k|ℓ);
  - Payback: Ψ_b ≥ φ M_b, where Ψ_b = Σ_k S(k|ℓ) δ_b(t+k) is the survival-weighted saving;
  - Patience: the current differential must clear the closed-form reservation threshold θ* (Eq. 6), which is ≈ M/W, i.e. linear in cost-over-horizon.
- **Calibration of φ** (Eq. 7, line 225): the decision-level risk P(R < 0 | Ψ ≥ φM) ≤ α. It is certified with a Clopper–Pearson upper bound over the grid of φ values (line 227).
- **Reference:** an exact offline optimum, computed by Viterbi dynamic programming in O(L n²) (line 323).

## 3. Data and evaluation
- **Carbon data** (line 235):
  - GB: 8 regions, half-hourly, 90 days (4,321 periods);
  - US: 6 balancing authorities, hourly, 2 years (17,544 observations).
- **Evaluation split** (line 237): the forecaster and survival model are fitted on the first half of each trace and evaluated on the second half; 5 populations of 600 workloads; 95 % t-intervals.
- **Baselines** (Table I, lines 300–309): PPO (EcoSched v1), greedy carbon, cost-aware greedy, Carbon Aware SDK rule, never migrate, fixed lifetime.

## 4. Key results
| Result | Value | Line |
|---|---|---|
| GreenShift saving vs carbon-aware one-shot placement | +9.84 % (505 migrations, 47.9 % wasted) | 309 |
| GreenShift calibrated | +7.64 % (11 migrations) | 308 |
| PPO (EcoSched v1) | −264.31 % (emissions increase), 56.8 % wasted | 302, 317 |
| Greedy to cleanest region | −60.32 % | 303 |
| Carbon Aware SDK rule (reimplemented) | −36.33 % | 305 |
| Wasted-migration rate, uncalibrated → calibrated | GB 36.6 % → 1.8 %; US 32.8 % → 5.4 % | 15, 358 |
| Headroom vs offline optimum | 14.03 ± 4.70 %, of which 10.42 points come from placement alone and only 3.61 from relocation | 333 |
| Main cause of wasted migrations | forecast error, about 16 : 1 over lifetime error | 346 |
| Placement control | against random placement the saving appears to be 43.15 %; against carbon-aware placement, 8.98 % | 400–403 |

## 5. Limitations and gaps (author-stated unless marked)
1. The threshold theorem is exact only for two regions with an absorbing destination; deployment violates this (line 372). Future work: a non-absorbing, multi-region threshold (line 417).
2. All three grids are in the global North; the link is emulated; lifetimes come from general VMs, not databases (line 407).
3. The guarantee assumes exchangeability between calibration and deployment (line 407).
4. Forecast error sets the floor on the failure rate; better forecasting is named as the main lever (lines 348, 417).
5. *(Our reading, not author-stated.)* Each grid is evaluated on the second half of its own trace (line 237). No policy is tested on a region it was not fitted on, so the G-C gap still holds.
6. *(Our reading.)* The setting is relocation of already-running stateful workloads, not admission of batch jobs with deadlines (line 31). The only RL policy is a baseline, and it was cost-blind (lines 302, 317).

## 6. Relevance to our project
- **G-U1 (forecast uncertainty):** strengthens the gap. Forecast error is the dominant failure cause (line 346), and P31 controls it at the *decision* level, not the forecast level (line 227). It does so with rules; no RL policy receives this information.
- **G-U2 (runtime uncertainty):** P31 handles an unobserved lifetime with survival analysis (lines 173–179) and shows that a point estimate is wrong (payback probability 0.29 vs the certainty a point estimate gives; line 290). This is a method we can reuse for runtime estimates.
- **G-C (unseen region):** not addressed (§5, item 5). P31 also requires us to report whether our region set is *contested* (lines 252–254); otherwise spatial results only measure placement.
- **Warning for RL:** a cost-blind PPO raised emissions by 264.31 % (line 317). Our design must charge relocation and dispatch costs, and must not be compared against random placement (lines 400–403).
