# Formal Problem Statement: Carbon-Aware RL Scheduling under Forecast and Runtime Uncertainty

**Version:** 2026-12-13. It replaces the earlier version, whose problem now belongs to P21 and is prior work (see §5).
Gaps and evidence: [`../reports/Verified_Gaps_and_Problem_Statement.md`](../reports/Verified_Gaps_and_Problem_Statement.md).
This file defines the **problem only**. The solution (MDP state, action, reward, agent) is not yet specified; see [`../PROJECT_STATUS.md`](../PROJECT_STATUS.md).

---

## 1. Gaps this problem addresses
| Gap | Short form | Evidence |
|---|---|---|
| G-U1 | RL schedulers get point carbon forecasts only, with no uncertainty measure | P25.md l.21; P27.md l.17, 296, 302; P21.md l.205 |
| G-U2 | The closest RL scheduler assumes accurate job runtimes | P21.md l.398 |
| G-C | No test on a grid region unseen in training | P21, P15, P24 full texts; P07 (notes only) |

## 2. System model

**Regions.** $\mathcal{M} = \{1,\dots,M\}$. Time is discrete, $t = 0, 1, \dots, T$, with step $\Delta t$.
- $C_m(t)$: **actual** carbon intensity of region $m$ at step $t$ (gCO2/kWh). It is known only once $t$ has passed.
- $\hat{C}_m(t+k \mid t)$: **forecast** made at $t$ for step $t+k$, for $k = 1,\dots,H$.
- Forecast error: $e_m(t,k) = C_m(t+k) - \hat{C}_m(t+k \mid t)$.
- $u_m(t,k)$: a **measure of forecast uncertainty** available at $t$, for example an interval $[\hat{C}^{lo}, \hat{C}^{hi}]$ with target coverage $1-\alpha$, as in P27's conformal prediction. The exact form is a solution-design choice.
- $R_m$: capacity of region $m$, in concurrent job slots.

**Jobs.** Job $i$ is $J_i = \langle a_i,\ d_i,\ \Delta_i,\ \hat{w}_i,\ w_i,\ p_i,\ \mathcal{L}_i \rangle$:
- $a_i$: arrival time;
- $d_i$: deadline;
- $\Delta_i$: maximum permitted waiting time;
- $\hat{w}_i$: **runtime estimate**, known at arrival;
- $w_i$: **true runtime**, **not known** to the scheduler until the job finishes (G-U2);
- $p_i$: average power drawn while running (kW), assumed constant during the run;
- $\mathcal{L}_i \subseteq \mathcal{M}$: eligible regions.

## 3. Information available to the scheduler at time $t$
| Known at $t$ | Not known at $t$ |
|---|---|
| $a_i, d_i, \Delta_i, \hat{w}_i, p_i, \mathcal{L}_i$ of arrived jobs | true runtimes $w_i$ of unfinished jobs |
| $C_m(\tau)$ for $\tau \le t$ | $C_m(\tau)$ for $\tau > t$ |
| $\hat{C}_m(t+k \mid t)$ and $u_m(t,k)$ | future job arrivals |
| current load of each region | |

Any method, baseline or RL, may use only the left column. Using the right column (true runtimes or future carbon) is allowed only in an explicitly labelled **upper-bound (oracle)** reference.

## 4. Decision, emissions and objective

**Decision (online).** At each step $t$, for each waiting job $i$: **run now** in a region $m \in \mathcal{L}_i$, or **hold**.
This gives a start time $s_i$ and a region $m_i$. Finish time: $f_i = s_i + w_i$ (it depends on the **true** runtime).

**Realised emissions of job $i$:**
$$E_i = p_i \sum_{t=s_i}^{f_i - 1} C_{m_i}(t)\,\Delta t$$
This is computed with the **actual** intensity $C$, not the forecast $\hat{C}$.

**Constraints:**
1. Waiting window: $a_i \le s_i \le a_i + \Delta_i$.
2. Eligibility: $m_i \in \mathcal{L}_i$.
3. Capacity: $|\{i : m_i = m,\ s_i \le t < f_i\}| \le R_m$ for all $m, t$.
4. Deadline: $f_i \le d_i$. Because $w_i$ is unknown when $s_i$ is chosen, a deadline can be missed. Misses are therefore **measured**, not assumed away:
$$D = \sum_i \mathbb{1}[f_i > d_i]$$

**Objective:**
$$\min_{\pi}\ \mathbb{E}\Big[\sum_i E_i\Big] \quad \text{while keeping } D \text{ low}$$
How emissions are traded against deadline misses (for example a penalty weight $\lambda$ on tardiness $\max(0, f_i - d_i)$) is a solution-design choice that is still **open**.

**Generalisation (G-C).** Regions are split into disjoint sets $\mathcal{M}_{train}$ and $\mathcal{M}_{test}$, with $\mathcal{M}_{train} \cap \mathcal{M}_{test} = \emptyset$. A policy is trained on $\mathcal{M}_{train}$ and evaluated on $\mathcal{M}_{test}$.

## 5. Changes from the earlier version (and why)
| Earlier version | Now | Reason |
|---|---|---|
| Job duration $w_i$ treated as known input | Estimate $\hat{w}_i$ known; true $w_i$ hidden | A real scheduler does not know the true runtime (P21.md l.398, G-U2) |
| Only actual $C_m(t)$; no forecast in the model | Forecast $\hat{C}$ and uncertainty $u$ are inputs; emissions use actual $C$ | G-U1 (P25, P27) |
| Joint when + where presented as the contribution | Joint decision is the setting, not the contribution | Already done by P21 (l.63), P15 (l.75, 85), P24 (l.668) |
| Elastic scaling as a third lever | Removed | Out of scope |
| "Forecast errors 10–30 %" (no source) | 4.80–13.93 % by region, 9.96 % on average over 96 h (P25.md l.21, l.67) | Uncited number replaced by a cited one |
| Migration cost term | Not modelled at this stage | Not part of the current gaps |

## 6. Scope
- **In:** batch jobs, operational emissions, simulation with real carbon-intensity traces.
- **Out:** embodied carbon, hardware changes, live cloud deployment, beating P21's full system.
