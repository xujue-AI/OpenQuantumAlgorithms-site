---
title: "Surface-code fault-tolerant architecture"
description: "Rotated surface-code patches, code distance scaling, lattice surgery, PSSPC routing overhead, and magic-state distillation versus cultivation."
downloads:
  - file: ../../notebooks/surface_code_architecture.ipynb
    title: "Executable surface-code architecture notebook"
  - file: ../../assets/generated/ft-architecture/distance-table.csv
    title: "Surface-code distance & suppression table (CSV)"
  - file: ../../assets/generated/ft-architecture/factory-scaling.csv
    title: "QDK PSSPC routing & factory scaling sweep (CSV)"
  - file: ../../assets/generated/ft-architecture/summary.json
    title: "Surface-code architecture summary (JSON)"
---

## From logical circuits to physical processors

An ideal quantum circuit specifies unitary operations on noiseless qubits. Real physical qubits experience gate infidelities, readout errors, crosstalk, and decoherence during idle cycles. Fault-tolerant quantum computation bridges this gap by encoding each logical qubit across an array of physical qubits and repeatedly measuring local parity-check stabilizers (syndromes) to detect and correct errors without collapsing the encoded quantum state {cite:p}`ft_fowler_2012,ft_dalzell_2025`.

The **rotated surface code** has emerged as the baseline fault-tolerant architecture across superconducting, neutral-atom, and trapped-ion roadmaps because it requires only nearest-neighbor two-dimensional connectivity, tolerates high circuit-level physical error rates near $p_{\mathrm{th}} \approx 1\%$, and supports fast real-time syndrome decoding {cite:p}`ft_fowler_2012,ft_beverland_2022`. This chapter develops and verifies the quantitative architectural anatomy of a surface-code computer—code patches, exponential distance scaling, lattice-surgery routing corridors, and magic-state factory dominance—using Microsoft QDK 1.34.0 (`qdk.qre`) directly.

## Rotated surface-code patches and distance scaling

A single rotated surface-code patch of **code distance** $d$ (an odd integer $d \ge 3$) encodes $k = 1$ logical qubit using $d^2$ physical data qubits arranged on a $d \times d$ square grid interleaved with $d^2 - 1$ syndrome-measurement ancilla qubits, for a total patch footprint of

$$
n_{\mathrm{patch}}(d) = 2d^2 - 1 \approx 2d^2 \text{ physical qubits per logical patch.}
$$

The code distance $d$ is the minimum weight (number of single-qubit Pauli operators) of an undetectable logical error chain connecting opposite boundaries of the patch: rough boundaries terminate logical $X_L$ strings and smooth boundaries terminate logical $Z_L$ strings.

![Rotated surface-code d=3 patch and planar lattice-surgery Z⊗Z merge-and-split corridor](../../assets/generated/ft-architecture/rotated-surface-code-layout.svg)

One **surface-code cycle** measures every weight-4 (interior) and weight-2 (boundary) $X$- and $Z$-type stabilizer in parallel via a depth-4 CNOT schedule, single-qubit Hadamard rotations, and ancilla readout/reset. With single-qubit gate time $t_{1q}$, two-qubit gate time $t_{2q}$, and measurement time $t_{\mathrm{meas}}$, the QDK `SurfaceCode` cycle model {cite:p}`ft_beverland_2022` evaluates one syndrome cycle as

$$
t_{\mathrm{cycle}} = t_{1q} + 4\,t_{2q} + t_{\mathrm{meas}}.
$$

For the handbook's baseline superconducting profile ($t_{1q} = t_{2q} = 100\text{ ns}$, $t_{\mathrm{meas}} = 500\text{ ns}$), one syndrome cycle takes exactly $t_{\mathrm{cycle}} = 1{,}000\text{ ns} = 1\,\mu\mathrm{s}$.

Below threshold ($p < p_{\mathrm{th}}$), the logical error rate per logical qubit per syndrome cycle is exponentially suppressed in $d$:

$$
p_L(p, d) = \alpha \left(\frac{p}{p_{\mathrm{th}}}\right)^{(d+1)/2},
$$

where QDK 1.34.0's `SurfaceCode` defaults use crossing prefactor $\alpha = 0.03$ and threshold $p_{\mathrm{th}} = 0.01$ {cite:p}`ft_beverland_2022`. Every odd-distance increment $d \mapsto d + 2$ suppresses the logical error rate by a factor of $p_{\mathrm{th}}/p$: $10\times$ per step at $p = 10^{-3}$, $33.3\times$ at $p = 3 \times 10^{-4}$, $100\times$ at $p = 10^{-4}$, and $1{,}000\times$ at $p = 10^{-5}$. Evaluating $p_L(p, d)$ across $d \in \{3, 5, \dots, 29\}$ yields the exact required odd code distances and per-patch footprints:

| Physical error $p$ | Suppression $p_{\mathrm{th}}/p$ | $d$ for $p_L \le 10^{-6}$ ($2d^2{-}1$) | $d$ for $p_L \le 10^{-9}$ ($2d^2{-}1$) | $d$ for $p_L \le 10^{-12}$ ($2d^2{-}1$) | $d$ for $p_L \le 10^{-15}$ ($2d^2{-}1$) |
|---:|---:|---:|---:|---:|---:|
| $10^{-3}$ | $10\times$ | 9 (161 q) | 15 (449 q) | 21 (881 q) | 27 (1,457 q) |
| $3\times 10^{-4}$ | $33.3\times$ | 5 (49 q) | 9 (161 q) | 13 (337 q) | 17 (577 q) |
| $10^{-4}$ | $100\times$ | 5 (49 q) | 7 (97 q) | 11 (241 q) | 13 (337 q) |
| $10^{-5}$ | $1{,}000\times$ | 3 (17 q) | 5 (49 q) | 7 (97 q) | 9 (161 q) |

Because logical error rates fall exponentially with $d$ while patch area grows quadratically ($2d^2 - 1$), reducing physical error rate from $p = 10^{-3}$ to $p = 10^{-4}$ shrinks per-patch physical qubit count by **$3.7\times$** at $p_L \le 10^{-12}$ (from 881 to 241 qubits/patch) and **$4.3\times$** at $p_L \le 10^{-15}$ (1,457 to 337 qubits/patch). On the frozen 3-qubit Grover baseline (28 $T$ states, 2 serial trials, 1% total failure target), the same $10\times$ drop in $p$ reduces data distance from $d = 21$ to $d = 7$ and cuts total physical qubits by **$8.1\times$** (from 26,092 to 3,204).

(explorer-surface-code)=
## Interactive exploration: surface-code physical footprint & Pareto scaling

Adjust the logical qubit count $Q_L$, non-Clifford T-count, and physical error rate $p$ below to explore how code distance $d$, data patch overhead, and parallel magic-state factories shape the physical qubit vs. runtime Pareto frontier.

::::{div}
:class: explorer-frame

```{iframe} /OpenQuantumAlgorithms-site/interactive/surface-code.html
:width: 100%
:title: Surface-code physical footprint and Pareto explorer
```

::::

## Lattice surgery and QDK PSSPC routing overhead

Transversal CNOT gates between two planar surface-code patches require non-local physical interactions across overlapping layers. On a strictly 2D nearest-neighbor chip, fault-tolerant logical entangling gates are instead executed by **lattice surgery** {cite:p}`ft_horsman_2012,ft_litinski_2019`: as illustrated in panel (b) of the schematic above, adjoining smooth boundaries of two patches $A$ and $B$ are merged across a routing ancilla corridor for $d$ syndrome cycles (measuring their joint Pauli parity $Z_A \otimes Z_B$ fault-tolerantly) and then split back apart by measuring the corridor qubits in the $X$ basis, tracking the parity outcome classically in the Pauli frame.

One fault-tolerant lattice-surgery operation therefore defines the natural unit of fault-tolerant time, the **logical cycle** (or "tock"):

$$
T_{\mathrm{logical}} = d \cdot t_{\mathrm{cycle}}.
$$

Crucially, **algorithm logical qubits $Q_{\mathrm{alg}}$ are not the full logical patch count**. To route arbitrary multi-qubit Pauli measurements across a planar layout without path collisions, QDK's Parallel Synthesis Sequential Pauli Computation (PSSPC) layout allocates dedicated routing corridors and ancilla patches {cite:p}`ft_litinski_2019,ft_beverland_2022`:

$$
Q_{\mathrm{compute}} = 2 Q_{\mathrm{alg}} + \left\lceil \sqrt{8 Q_{\mathrm{alg}}} \right\rceil + 1.
$$

Running QDK 1.34.0's `PSSPC` trace transform directly across widths $Q_{\mathrm{alg}} \in \{3, 10, 25, 50, 100, 250, 500, 1000\}$ (at fixed $N_T = 10^4$, $p = 10^{-3}$, $1\%$ error budget) confirms exact integer agreement with the formula above and quantifies how routing overhead amortizes from $4.00\times$ on tiny 3-qubit circuits toward $2\times$ at utility scale, while factory qubit share drops as compute patches grow:

| Algorithm qubits $Q_{\mathrm{alg}}$ | QDK PSSPC patches $Q_{\mathrm{compute}}$ | Routing overhead $Q_{\mathrm{compute}}/Q_{\mathrm{alg}}$ | `RoundBasedFactory` total q (factory %) | `Litinski19Factory` total q (factory %) | `GSJ24Factory` total q (factory %) |
|---:|---:|---:|---:|---:|---:|
| 3 | 12 | $4.000\times$ | 72,828 (79.4%) | 19,248 (72.0%) | 3,818 (24.3%) |
| 10 | 30 | $3.000\times$ | 93,910 (71.9%) | 25,710 (71.9%) | 8,156 (11.4%) |
| 25 | 66 | $2.640\times$ | 124,706 (61.8%) | 40,722 (45.4%) | 22,705 (2.0%) |
| 50 | 121 | $2.420\times$ | 146,817 (72.2%) | 59,257 (31.2%) | 41,703 (2.2%) |
| 100 | 230 | $2.300\times$ | 183,550 (57.8%) | 95,990 (19.3%) | 78,436 (1.2%) |
| 250 | 546 | $2.184\times$ | 341,554 (28.2%) | 259,014 (5.4%) | 245,617 (0.2%) |
| 500 | 1,065 | $2.130\times$ | 574,585 (16.8%) | 492,045 (2.8%) | 478,648 (0.1%) |
| 1,000 | 2,091 | $2.091\times$ | 1,025,619 (8.5%) | 952,719 (1.5%) | 939,322 (0.05%) |

## Why non-Clifford gates dominate: distillation vs. cultivation

By the Eastin–Knill no-go theorem, no quantum error-correcting code can implement a universal gate set purely transversally {cite:p}`ft_eastin_knill_2009`. In the surface code, Clifford operations ($H, S, CX$, and Pauli-product measurements) are compiled away or executed natively via lattice surgery and Pauli-frame tracking {cite:p}`ft_litinski_2019`. Universal computation requires a non-Clifford gate—typically $T = \operatorname{diag}(1, e^{i\pi/4})$—injected via **gate teleportation** consuming a magic state $\lvert T\rangle = (\lvert 0\rangle + e^{i\pi/4}\lvert 1\rangle)/\sqrt{2}$.

![Rotated surface-code exponential error suppression, QDK PSSPC routing overhead, and factory qubit share scaling](../../assets/generated/ft-architecture/surface-code-scaling-curves.svg)

### Quantitative QDK factory scaling across $T \in [10^2, 10^{10}]$

Holding algorithm width fixed at $Q_{\mathrm{alg}} = 100$ ($Q_{\mathrm{compute}} = 230$ PSSPC patches) under a $1\%$ failure budget and $100\text{ ns}/500\text{ ns}$ timing, we sweep $N_T \in \{10^2, 10^4, 10^6, 10^8, 10^{10}\}$ in QDK 1.34.0 across all three native magic-state factory models: 15-to-1 round-based distillation (`RoundBasedFactory`) {cite:p}`ft_bravyi_kitaev_2005,ft_beverland_2022`, compact Litinski distillation (`Litinski19Factory`) {cite:p}`ft_litinski_distillation_2019`, and Gidney–Shutty–Jones magic-state cultivation (`GSJ24Factory`) {cite:p}`ft_gsj_2024`:

| Physical error $p$ | Non-Clifford $T$-count | `RoundBasedFactory` total q ($d$, factory %) | `Litinski19Factory` total q ($d$, factory %) | `GSJ24Factory` total q ($d$, factory %) |
|---:|---:|---:|---:|---:|
| $10^{-3}$ | $10^2$ | 74,830 ($d=11$, 25.9%) | 64,670 ($d=11$, 14.3%) | 55,884 ($d=11$, 0.8%) |
| $10^{-3}$ | $10^4$ | 183,550 ($d=13$, 57.8%) | 95,990 ($d=13$, 19.3%) | 78,436 ($d=13$, 1.2%) |
| $10^{-3}$ | $10^6$ | 538,510 ($d=19$, 69.2%) | 219,310 ($d=17$, 39.5%) | 134,099 ($d=17$, 1.0%) |
| $10^{-3}$ | $10^8$ | 950,870 ($d=25$, 69.8%) | 296,230 ($d=21$, 31.6%) | **Infeasible** (min err $7.89\% > 1\%$) |
| $10^{-3}$ | $10^{10}$ | 1,577,230 ($d=25$, 81.8%) | 443,670 ($d=25$, 35.3%) | **Infeasible** (cultivation floor) |
| $10^{-4}$ | $10^2$ | 12,630 ($d=5$, 10.8%) | 12,890 ($d=5$, 12.6%) | 11,724 ($d=5$, 3.9%) |
| $10^{-4}$ | $10^4$ | 32,110 ($d=7$, 30.5%) | 24,740 ($d=7$, 9.8%) | 22,764 ($d=7$, 2.0%) |
| $10^{-4}$ | $10^6$ | 58,370 ($d=9$, 36.6%) | 40,480 ($d=9$, 8.5%) | 37,493 ($d=9$, 1.2%) |
| $10^{-4}$ | $10^8$ | 90,850 ($d=11$, 39.0%) | 61,640 ($d=11$, 10.1%) | 56,356 ($d=11$, 1.6%) |
| $10^{-4}$ | $10^{10}$ | 221,150 ($d=13$, 65.0%) | 106,210 ($d=13$, 27.0%) | **Infeasible** (min err $43.3\% > 1\%$) |

Three architectural regimes stand out quantitatively in panel (c) of the scaling figure:

1. **Distillation dominates deep $p = 10^{-3}$ workloads:** Under `RoundBasedFactory` at $p = 10^{-3}$, factory overhead climbs from **25.9%** at $10^2$ $T$ gates to **69.2%** at $10^6$ and **81.8%** at $10^{10}$ (1.29M factory qubits vs. 287k compute qubits). Compact `Litinski19Factory` layouts cut total footprint by $2.4\times$–$3.6\times$ at $T \ge 10^6$ while keeping factory share near $32$–$40\%$.
2. **Magic-state cultivation eliminates factory dominance up to its validity floor:** Throughout its feasible regime ($T \le 10^6$ at $p = 10^{-3}$, and $T \le 10^8$ at $p = 10^{-4}$), `GSJ24Factory` reduces factory qubit share to **$\le 1.6\%$** of total physical qubits—cutting total machine size by **$4.0\times$** at $Q_{\mathrm{alg}} = 100, T = 10^6, p = 10^{-3}$ (538,510 $\to$ 134,099 qubits), and up to **$16.1\times$** on small-width circuits like frozen 3-qubit Grover (26,092 $\to$ 1,618 qubits).
3. **Hard cultivation validity boundary at deep $T$-counts:** Because standalone postselected color-code cultivation reaches a fidelity floor near $p_L \sim 10^{-9}$ at $p = 10^{-3}$ (and $\sim 4\times 10^{-11}$ at $p = 10^{-4}$), QDK directly confirms `GSJ24Factory` becomes **infeasible** once $T \ge 10^8$ at $p = 10^{-3}$ (minimum achievable error $7.89\% > 1\%$) or $T \ge 10^{10}$ at $p = 10^{-4}$ (minimum achievable error $43.3\% > 1\%$). Deep factoring and large-molecule chemistry workloads consuming $10^9$–$10^{12}$ $T$ gates must concatenate cultivated magic states into a compact distillation stage.

## Beyond planar surface codes: qLDPC and yoked memories

Planar surface codes encode only $k = 1$ logical qubit per $2d^2 - 1$ physical qubits—an asymptotically vanishing code rate $k/n = O(1/d^2)$. Recent fault-tolerant memory codes improve this encoding rate substantially:

- **Bivariate-bicycle (BB) qLDPC codes** (Bravyi et al. {cite:p}`ft_bravyi_bb_2024`): Check-weight-6 toric-like codes such as the $\llbracket 144, 12, 12\rrbracket$ Gross code encode $12$ logical qubits in $288$ physical qubits (144 data + 144 check qubits)—roughly $10\times$ higher memory density than distance-12 surface codes at comparable $p \sim 10^{-3}$ thresholds—at the cost of long-range physical couplers (two non-local connections per qubit) and more complex belief-propagation / ordered-statistics decoding (BP-OSD).
- **Yoked surface codes** (Gidney et al. {cite:p}`ft_gidney_yoked_2025`): Concatenate rows or grids of smaller 2D surface-code patches with outer parity checks ("yokes") measured via lattice surgery, reducing idle memory overhead by $2$–$4\times$ while preserving strictly 2D local hardware connectivity.

Because universal low-latency computation directly inside high-rate qLDPC blocks remains difficult, near-term architectural proposals pair a **high-rate qLDPC or yoked memory block** (for idle algorithm registers) with a **rotated surface-code compute bus** (where active operands are teleported via lattice surgery for logical operations and $T$-gate injection). As quantified in [Matched co-design comparisons](codesign-comparisons.md), hybrid memories provide **zero benefit** on small compute-only circuits like 3-qubit Grover (where 100% of patches are actively computing), but cut total physical qubits by **$1.6\times$–$3.7\times$** on 100-logical-qubit memory-heavy workloads even after accounting for compute-bus routing and higher decoder latency.

## Circuit-level rotated surface-code MWPM decoder experiments

`src/openquantum/ft_decoder_experiments.py` builds a graph of detector events for a rotated surface-code Z-memory schedule, with idle, CNOT, preparation and readout faults. It samples independent detector mechanisms: projected Pauli classes at a single CNOT are treated independently, and data faults from X-check CNOTs are placed at the start of the round. The decoder uses exact minimum-weight matching on this graph for up to 16 defects and a greedy fallback above that. The graph model and the finite simulation are distinct from the analytic QDK reference.

Sweeping $p \in [0.2\%, 1.5\%]$ across $d \in \{3,5\}$ ($R=d$ rounds, $4{,}000$ shots per point, [benchmark data (JSON)](../../assets/generated/frontiers-2026/ft-surface-code-mwpm.json)) gives a **finite-distance crossing near $1.21\%$** by linear interpolation. The data also include Wilson intervals for total logical errors. This two-distance result does not identify the asymptotic threshold or validate the QDK model:

| Physical error $p$ | Simulated $\epsilon_L(d=3)$ / round | Simulated $\epsilon_L(d=5)$ / round | Empirical $\Lambda = \epsilon_3/\epsilon_5$ | QDK analytic $\Lambda = 1\% / p$ |
|---:|---:|---:|---:|---:|
| $0.20\%$ | $8.3 \times 10^{-4}$ | $2.0 \times 10^{-4}$ | **$4.17$** | $5.00$ |
| $0.40\%$ | $2.51 \times 10^{-3}$ | $1.36 \times 10^{-3}$ | **$1.85$** | $2.50$ |
| $0.60\%$ | $6.76 \times 10^{-3}$ | $4.01 \times 10^{-3}$ | **$1.68$** | $1.67$ |
| $1.00\%$ | $1.49 \times 10^{-2}$ | $1.30 \times 10^{-2}$ | **$1.15$** | $1.00$ |
| $1.20\%$ | $2.24 \times 10^{-2}$ | $2.23 \times 10^{-2}$ | **$1.00$** (near crossing) | $0.83$ |
| $1.50\%$ | $3.13 \times 10^{-2}$ | $3.62 \times 10^{-2}$ | **$0.87$** | $0.67$ |

At $p = 0.2\%$, the point estimate for logical error per round is $4.17\times$ lower at $d=5$ than at $d=3$. At the highest sampled rate, the point estimate instead rises with distance. Neither comparison gives an error guarantee for running a logical algorithm.

![Circuit-level rotated surface-code Z-memory MWPM logical error rate per round across d=3 and d=5 vs QDK analytic curve](../../assets/generated/frontiers-2026/surface-code-mwpm-threshold.svg)

## Explicit assumptions and exclusions

| Component | Included in QDK 1.34.0 architecture sweeps | Excluded / caveats |
|---|---|---|
| **Surface-code patches** | Exact $2d^2 - 1$ data + ancilla qubits, odd $d \in \{3, \dots, 25\}$ QDK search domain (analytic curve verified through $d = 29$) | Correlated cosmic-ray bursts, leakage outside computational subspace |
| **Syndrome timing** | $t_{\mathrm{cycle}} = t_{1q} + 4 t_{2q} + t_{\mathrm{meas}} = 1{,}000\text{ ns}$ ($100\text{ ns}/500\text{ ns}$ baseline) | Classical decoder ASIC/FPGA power, cryogenic wiring heat load |
| **Planar routing** | Exact QDK PSSPC overhead $Q_{\mathrm{compute}} = 2 Q_{\mathrm{alg}} + \lceil\sqrt{8 Q_{\mathrm{alg}}}\rceil + 1$ | Exact non-PSSPC Clifford gate scheduling or neutral-atom shuttling |
| **Magic-state production** | Native QDK `RoundBasedFactory`, `Litinski19Factory`, `GSJ24Factory` with explicit union-bound failure checks | Concatenated cultivation-plus-distillation hybrid pipelines |

## Reproduce and verify

```bash
python scripts/generate_ft_architecture_budgets.py
pytest tests/test_ft_architecture_budgets.py
```

The automated test suite verifies exact agreement with QDK's `SurfaceCode` defaults, closed-form vs. brute-force required code distances across all targets, exact integer equality of live QDK `PSSPC` patch counts with $2 Q_{\mathrm{alg}} + \lceil\sqrt{8 Q_{\mathrm{alg}}}\rceil + 1$, monotonicity of factory scaling, and `GSJ24Factory` infeasibility beyond its cultivation validity floor.

## References

```{bibliography}
:filter: docname in docnames
```
