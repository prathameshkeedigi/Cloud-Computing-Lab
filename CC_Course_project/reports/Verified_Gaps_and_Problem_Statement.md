# Carbon-Aware RL Cloud Scheduler: Verified Gaps and Problem Statement

**Purpose.** Derive the problem statement from the gaps of each paper group, and check each claim against the paper text.

**Evidence labels**
- ✔ = checked against the full paper text in `literature_survey/markdown_papers/` (file and line given).
- N = based only on the extraction notes in `literature_survey/notes/`. The full text is not in the repository, so the claim is not verified.

**Coverage of full texts:** 10 of the 32 surveyed papers have a real converted full text (conversion header and reference list):
- G1: P31 (instructor's paper, added 2026-12-13)
- G3: P15, P21, P24 (3 of 10)
- G4: P25–P27 (3 of 3)
- G5: P28–P30 (3 of 3)

`P22.md` and `P23.md` are **summaries, not papers**: no conversion header, no reference list, 1,666 and 1,168 words. They are treated like notes (N). No full text is available for P01–P07 (G1) or any paper in G2 (P08–P14).

---

## 1. Gaps per group

### G1: Carbon-aware scheduling without RL (P01–P07, 2021–2024; P31)
| Gap | Evidence |
|---|---|
| P31: spatial migration applies only in a *contested* region set (15.9 % of subsets, 23.7 % of pairs); on the full set of each of three grids one region is cleanest in every interval | ✔ P31.md lines 15, 241, 252 |
| P31: forecast error, not lifetime error, causes most wasted relocations (about 16 : 1); its uncertainty control is a rule with conformal calibration, not a learned policy | ✔ P31.md lines 97–105, 227, 346 |
| P31: each grid is evaluated on the second half of its own trace; no test on a region the models were not fitted on | ✔ P31.md line 237 (our reading) |
| P31: a cost-blind PPO baseline raised emissions by 264.31 % | ✔ P31.md lines 302, 317 |
| Decisions follow fixed rules or explicit models (thresholds, day-ahead plans, solvers); nothing is learned from outcomes | N |
| The best fixed rule differs between regions and seasons; P07 switches between hand-made rules | N |
| Mostly one lever at a time: time (P01, P02, P07), place (P06) or scale (P05) | N |
| Forecasts are used as point values; their uncertainty is not part of the decision | N |

### G2: RL for cloud scheduling without carbon (P08–P14, 2022–2025)
| Gap | Evidence |
|---|---|
| Minimises energy (kWh) or cost, not emissions; grid carbon intensity is absent from state and reward | N |
| No "wait for a cleaner hour" action; jobs are served as they come | N |
| Mostly a single data centre (P10, P11, P12) | N |

### G3: RL for carbon-aware scheduling (P15–P24, 2023–2026)
| Gap | Evidence |
|---|---|
| The joint *when + where* decision per job **already exists**. P21: "selects, for each pending job, whether to dispatch it immediately to one of N data centers or to defer it to the next decision epoch". P15: each queued job waits, runs locally or migrates, within a user slack. P24: spatial allocation plus temporal workload shift | ✔ P21.md line 63; P15.md lines 75, 85; P24.md line 668. P23: summary only (N) |
| P21's own limitations: 15-minute decision epoch; "assumes accurate job runtime estimation"; suggests adding runtime uncertainty to the MDP state; evaluated in simulation only | ✔ P21.md line 398 |
| Carbon-forecast **uncertainty** is not in the agent's input. P21's state has a 24-step point forecast plus mean, minimum and time-of-minimum of that forecast, with no error or interval | ✔ P21.md line 205. P15 uses current carbon intensity with no forecast (no "forecast" in P15.md). In P24, "uncertainties" means workload arrivals (P24.md lines 35, 67). P16–P20, P22, P23: N |
| No test of whether a learned policy transfers to a grid region not used in training. P21 validates on held-out traces of the same regions | ✔ P21.md, P15.md, P24.md: no generalisation or unseen-region test found. P16–P20, P22, P23: N |

### G4: Carbon-intensity forecasting and uncertainty (P25–P27, 2022–2024)
| Gap | Evidence |
|---|---|
| Forecast error is significant and differs by region: 4-day forecast MAPE 4.80–13.93 % across six regions; day-ahead mean MAPE 6.4 % | ✔ P25.md line 21; P26.md lines 29, 65 |
| Ignoring forecast uncertainty can *increase* emissions: by 5 % (temporal shifting) and 14 % (spatial shifting) in P27's case studies. P27 uses simple decision rules with conformal intervals, not a learned (RL) scheduler | ✔ P27.md lines 17, 296, 302 |

### G5: Simulators, environments and traces (P28–P30)
| Gap | Evidence |
|---|---|
| SustainGym's data-centre environment has one data centre; multi-region shifting is planned future work | ✔ P28.md line 300 |
| Workload traces carry no carbon data, and carbon traces carry no workloads; an environment must combine the two | ✔ P30 (pure compute trace); P28 and P29 use carbon traces |

---

## 2. From group gaps to our gaps

The joint *when + where* decision is **not** a gap, because P21, P15 and P24 already make it (verified in full text). We keep it as the setting and do not claim it as a contribution. The gaps we address are:

| Our gap | Comes from | Strength |
|---|---|---|
| **G-U1: Carbon-forecast uncertainty inside the learned policy.** Forecasts are wrong by 4.8–13.9 % (G4), ignoring this can raise emissions by 5–14 % (P27, rules only), forecast error is the main cause of wasted relocations (P31, rules only), yet no checked G3 RL scheduler gives the agent a measure of forecast uncertainty | G3 + G4 + G1 (P31) | ✔ for the checked G3 papers; N for P16–P20 |
| **G-U2: Job-runtime uncertainty.** The closest work (P21) assumes accurate runtimes and names runtime uncertainty as future work. P31 handles an unobserved lifetime with survival analysis, but in a rule for relocating running workloads, not in an RL scheduler | G3 (P21 limitation); P31 gives a method | ✔ stated by the authors; P31.md lines 173–179, 290 |
| **G-C: Generalisation to an unseen grid.** No checked G3 paper tests a learned policy on a region outside its training data. G1 (P07) reports that fixed rules are region-dependent. P31 also evaluates each grid only on its own trace, and shows that spatial results are meaningful only in a contested region set | G3 + G1 | ✔ for the checked G3 papers and P31 (line 237); N for P07 |

---

## 3. Problem statement

### 3.0 Structured form (approved paper set: 12 papers, 2026-12-13)

**Approved papers:** G1: P01, P02, P07, P31 · G2: P08 · G3: P21, P15, P24 · G4: P25, P27 · G5: P28, P29.
Full text in the repository: 8 of 12 (P15, P21, P24, P25, P27, P28, P29, P31). P31 is the course instructor's paper, added 2026-12-13. The PDFs of P01, P02, P07 and P08 must still be obtained.

**Title:** Uncertainty-aware reinforcement learning for carbon-aware temporal and spatial scheduling of cloud batch jobs.

**1. Context**
- Cloud batch jobs can be delayed (temporal shifting) or moved to another region (spatial shifting) to run on cleaner electricity.
- RL schedulers already make this joint "run now / wait / move" decision per job (P21.md line 63; P15.md lines 75, 85; P24.md line 668).

**2. What is missing (the gaps)**

| Gap | Statement | Evidence |
|---|---|---|
| G-U1 | Carbon forecasts are wrong by 4.80–13.93 %, and ignoring this raises emissions by 5–14 %. But the checked RL schedulers receive point forecasts only, with no uncertainty measure | P25.md line 21; P27.md lines 17, 296, 302; P21.md line 205 |
| G-U2 | The closest RL scheduler assumes accurate job runtimes; its authors name runtime uncertainty as future work | P21.md line 398 |
| G-C | No checked RL scheduler is tested on a grid region it was not trained on; the best fixed rule differs by region | P21, P15, P24 full texts (no such test found); P07 (notes only, N) |

**3. Problem**
- **Input per job:** arrival time, deadline, permitted waiting window, set of eligible regions, runtime estimate (not the true runtime).
- **Input per region:** current carbon intensity, forecast of future carbon intensity, a measure of that forecast's uncertainty, available capacity.
- **Decision (online, per job):** run now in its home region / hold until later / dispatch to another eligible region.
- **Objective:** minimise the realised operational carbon emissions (gCO2), computed from the actual carbon intensity, not the forecast.
- **Constraints:** deadlines, regional capacity.

**4. Research questions**
- RQ1 (G-U1): Does giving the RL agent forecast-uncertainty features lower realised emissions and deadline misses, compared with the same agent given point forecasts only?
- RQ2 (G-U2): How do noisy runtime estimates change deadline misses and emissions, and how does the agent adapt?
- RQ3 (G-C): Does a policy trained on some grid regions keep its benefit on a held-out region, compared with fixed-rule baselines?

**5. Objectives (measurable)**
- O1: point-forecast agent vs uncertainty-aware agent → realised emissions, deadline misses.
- O2: exact vs noisy runtime estimates → change in deadline misses and emissions.
- O3: train on some regions, test on an unseen region → emissions vs baselines.
- O4: baselines: run immediately (carbon-agnostic); threshold rule (P01/P07 style); uncertainty-aware rule (P27 style); point-forecast RL agent (P21-style input, simplified).

**6. Scope**
- In scope: batch jobs, operational emissions, simulation with real carbon-intensity traces.
- Out of scope: embodied carbon, real cloud deployment, beating P21's full system.

### 3.1 Single-paragraph form (same content)

> Given batch cloud jobs that arrive over time, each with a deadline, a permitted waiting window and a set of eligible regions, and whose runtimes are known only as estimates; and given each region's current carbon intensity and an imperfect forecast of its future values together with a measure of that forecast's uncertainty: decide online, for each job, whether to run it now, hold it, or dispatch it to another eligible region, so as to minimise the **realised** operational carbon emissions while respecting deadlines and regional capacity. Then test whether the learned policy keeps its benefit on a grid region not seen during training.

**Objectives (each one measurable)**
1. **O1 (G-U1):**
   - Compare an RL agent given point forecasts only with the same agent given forecast-uncertainty features (for example, conformal intervals as in P27).
   - Metrics: realised emissions and deadline misses.
2. **O2 (G-U2):** Train and test with noisy runtime estimates instead of exact ones; report how deadline misses change and how the agent adapts.
3. **O3 (G-C):** Train on some grid regions and test on a held-out region; compare with fixed-rule baselines.
4. **O4 (baselines):** carbon-agnostic (run immediately), a threshold rule (P01/P07 style), an uncertainty-aware rule (P27 style), and a point-forecast RL agent (P21-style input, simplified).

**Scope (stated honestly).** This is a course project. We do not claim to outperform P21's full system. The contribution is a controlled study of whether uncertainty information, which P21 and P27 identify as missing or important, improves a learned joint scheduler and its transfer to new grids.

---

## 4. Corrections to earlier documents
1. `reports/Carbon_Aware_RL_Scheduler_Literature_Survey_Report.docx`:
   - §5.2 Gap A says "in G3 only P21 decides both". Its own Table 11 lists P23 as "When and where", and the full texts show that P15 (lines 75, 85) and P24 (line 668) also decide both. The joint decision is therefore not a gap (see §2).
   - §5.3 problem statement: it matches P21's formulation (P21.md line 63). It should be replaced by §3 above.
2. `literature_survey/Literature_Survey_Report.md` §8 announces "four critical research gaps" but lists three. Its gap list differs from `project_research/candidate_research_gaps.md` and from the Word report.
3. ~~P25's "9.96 % average MAPE" could not be found~~ **Corrected 2026-12-13:** the figure is in P25.md line 67 ("MAPE of 9.96% … across all the regions", averaged over 96 h, direct emission factors); the per-region range is 4.80–13.93 % (line 21). The teammate's number is correct.
4. All G1 and G2 gap claims rest on notes only. The full texts of key G1/G2 papers should be added before final submission.
5. `literature_survey/markdown_papers/P22.md` and `P23.md` are AI-written summaries, not converted papers. Their "Limitations" sections contain commentary such as "As typical of IEEE Transactions journal publications, source code … not publicly hosted on GitHub" (P23.md lines 95–98). They must not be cited as paper text.
6. In the notes, the "Gap stated by the authors" entries are written as quotations but cannot be checked without the PDFs. Some contain LaTeX (for example `$W(N)$` in the P05 note), which suggests a paraphrase rather than an exact quote.

---

## Appendix: gap of each paper
✔ = author statement checked in the full text. N = taken from the note (file `literature_survey/notes/<ID>_*.md`, "Gap" section), not verified.

| ID | Group | Gap (author-stated where available) | Proof |
|---|---|---|---|
| P01 Let's Wait Awhile | G1 | No spatial shifting across data centres; fixed, non-malleable job durations | N (note line 48) |
| P02 Google carbon-aware computing | G1 | Relies on day-ahead forecasts; prediction errors make realised savings diverge from planned | N (note line 45) |
| P03 Carbon Explorer | G1 | Design-time planning; aggregated hourly workload, not individual job arrivals | N (note line 44) |
| P04 Ecovisor | G1 | Provides mechanisms only; scheduling policies are left to applications | N (note line 45) |
| P05 CarbonScaler | G1 | Assumes a known scaling model of each job; inaccurate for changing applications | N (note line 49) |
| P06 GreenCourier | G1 | Remote placement adds network latency and cold starts | N (note line 51) |
| P07 Algorithm selection (FTL) | G1 | Switching lag under abrupt changes; independent batch jobs only | N (note line 52) |
| P08 BayesDDQN | G2 | Optimisation overhead; local renewable assumption; energy, not grid carbon | N (note line 50) |
| P09 GNN + PPO | G2 | No time-varying prices or renewable supply across sites | N (note line 53) |
| P10 DRAW | G2 | Homogeneous VMs; no containers or serverless | N (note line 49) |
| P11 Actor-critic | G2 | Single data centre; no migration across regions | N (note line 47) |
| P12 VM consolidation | G2 | Single cluster; multi-region migration not covered | N (note line 49) |
| P13 DeepEE | G2 | Single hall; steady electricity supply, no time-varying signals | N (note line 48) |
| P14 Federated DRL | G2 | Synchronous aggregation, reliable links assumed | N (note line 50) |
| P15 Sustainable AIGC (MASAC) | G3 | Uses current carbon intensity only (no forecast, no uncertainty); slack assumed proportional to duration | ✔ P15.md lines 75, 85, 160 |
| P16 MADRL workflows | G3 | Partial observability; renewable-forecast mismatch | N (note line 73) |
| P17 ERLFC | G3 | Long queue waits under heavy load; general-purpose only | N (note line 91) |
| P18 Information-energy nexus | G3 | Cost–latency trade-off depends on penalty weight | N (note line 90) |
| P19 CFWS | G3 | Migration overhead; sensitive to prediction thresholds | N (note line 98) |
| P20 Digital twin | G3 | Throughput–latency–carbon trade-off; time-scale synchronisation | N (note line 57) |
| P21 MO-PPO spatio-temporal | G3 | 15-minute epoch; assumes accurate runtimes (runtime uncertainty named as future work); simulation only; point forecasts only | ✔ P21.md lines 205, 398 |
| P22 GAS-MARL | G3 | On-site renewables, not grid carbon; single site; fixed delay steps | N (summary file and note) |
| P23 Intraday market PPO | G3 | Small 5-bus test system; simplified IT power model | N (summary file and note) |
| P24 Hierarchical MARL | G3 | Uncertainty handled for workload arrivals, not carbon forecasts; IEEE 33-node simulation | ✔ P24.md line 668 |
| P25 CarbonCast | G4 | Forecast error 4.80–13.93 % by region; worse at longer horizons | ✔ P25.md lines 21, 162 |
| P26 DACF | G4 | Future work: energy exchange between regions, multi-day forecasts | ✔ P26.md line 255 |
| P27 Uncertainty-aware decarbonization | G4 | Case studies with rules only; real-system benefit left for future work | ✔ P27.md lines 17, 61 |
| P28 SustainGym | G5 | One data centre; multi-region planned; limited sustainability dimensions | ✔ P28.md lines 300, 306 |
| P29 Vessim | G5 | Needs validation against real systems (authors' primary future work) | ✔ P29.md lines 271–273 |
| P30 Alibaba microservice trace | G5 | No carbon data; call-graph model cannot share nodes between graphs | ✔ P30.md line 535 |
| P31 GreenShift (instructor's paper) | G1 | Threshold exact only for two regions with an absorbing destination; global-North grids only; emulated link; VM lifetimes, not databases; exchangeability assumed. Our reading: no unseen-region test | ✔ P31.md lines 237, 372, 407, 417 |
| F04 DRL green task scheduling | G2 (foundational) | Independent tasks; single data centre with on-site renewables | N (note line 53) |
