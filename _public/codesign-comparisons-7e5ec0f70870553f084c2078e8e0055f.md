---
title: "Matched co-design comparisons"
description: "Equal-task fault-tolerant comparisons anchored to the frozen Grover surface-code baseline across error rates, hardware timing profiles, magic-state cultivation, qLDPC hybrids, and all ten handbook domains."
downloads:
  - file: ../../notebooks/codesign_comparison.ipynb
    title: "Executable co-design comparison notebook"
  - file: ../../assets/generated/codesign/codesign-summary.csv
    title: "Matched co-design summary (CSV)"
  - file: ../../assets/generated/codesign/cross-domain-landscape.csv
    title: "Cross-domain matched FT landscape (CSV)"
  - file: ../../assets/generated/codesign/codesign-report.json
    title: "Full co-design report (JSON)"
---

## Rules for honest co-design comparisons

Comparing fault-tolerant quantum architectures is notoriously prone to apples-to-oranges distortion: changing the problem instance, relaxing the target failure probability, dropping routing overhead, or comparing a mean-fit synthesis formula against an unoptimized gate sequence can manufacture order-of-magnitude differences that disappear once assumptions are matched {cite:p}`ft_dalzell_2025`.

Every comparison in this chapter therefore obeys three strict rules:

1. **Anchored to an immutable baseline:** All Grover architecture sweeps execute on the exact **frozen 3-qubit Grover surface-code circuit** (`assets/generated/grover/circuit.qasm`, SHA-256 `ad164e7b5de28f2e0b7d601817b25389d361f1276f48e25b0a2c0b42165623c0`, 28 exact $T$ states, 3 measurements, 2 serial trials, $1\%$ total failure target split $0.5\%$ sampling / $0.5\%$ physical). The frozen baseline artifact (`assets/generated/resources/grover-surface-code.json`) is read and verified for bit-exact reproduction of all 9 Pareto points, never overwritten.
2. **Pareto frontiers, not single numbers:** Because fault-tolerant compilers trade physical qubit footprint against execution time (by tuning code distance $d$ and parallel factory count), designs are compared across their full $(Q_{\mathrm{peak}}, T_{\mathrm{all}})$ Pareto frontier.
3. **Strict separation of model tiers:** Native Microsoft QDK (`qdk.qre`) rotated surface-code and factory estimates are reported separately from analytical parametric sensitivity models for magic-state cultivation and qLDPC/yoked memory hybrids, with every parameter and validity floor disclosed explicitly.

## Native QDK sweep 1: Physical error-rate sensitivity

Holding the exact frozen 3-qubit Grover workload and baseline superconducting timing ($t_g = 100\text{ ns}$, $t_{\mathrm{meas}} = 500\text{ ns}$, cycle time $1\,\mu\mathrm{s}$) fixed, we sweep physical gate error rate $p \in \{10^{-3}, 3\times 10^{-4}, 10^{-4}, 10^{-5}\}$ using QDK's native `SurfaceCode` and `RoundBasedFactory` models. Both $p = 10^{-3}$ and $p = 10^{-4}$ reproduce the frozen baseline's exact 9 Pareto points identically.

| Physical error $p$ | Min-qubit distance $d$ | Peak physical qubits (compute + factory) | Runtime at min qubits (2 trials) | Shortest runtime (2 trials) | Peak qubits at shortest runtime | Full failure union bound |
|---:|---:|---:|---:|---:|---:|---:|
| $10^{-3}$ (frozen) | 21 | 26,092 (10,572 + 15,520) | 1.302 ms | 0.434 ms | 55,484 ($d=7$) | 0.4185% |
| $3\times 10^{-4}$ | 11 | 8,772 (2,892 + 5,880) | 0.682 ms | 0.310 ms | 15,868 ($d=5$) | 0.4184% |
| $10^{-4}$ (frozen) | 7 | 3,204 (1,164 + 2,040) | 0.434 ms | 0.186 ms | 4,964 ($d=3$) | 0.4184% |
| $10^{-5}$ | 3 | 205 (204 + 1 direct $T$) | 0.186 ms | 0.186 ms | 205 ($d=3$) | 0.3551% |

A $10\times$ reduction in physical error from $10^{-3}$ to $10^{-4}$ reduces peak physical qubits by **$8.1\times$** and cuts runtime by **$3.0\times$**. At $p = 10^{-5}$, raw physical $T$-state injection already achieves per-trial fault probability $28 \times 10^{-5} = 2.8 \times 10^{-4} \ll 2.5 \times 10^{-3}$, so QDK drops the distillation factory entirely and runs the complete fault-tolerant Grover circuit in just **205 physical qubits** ($d=3$).

## Native QDK sweep 2: Hardware-family qubit–time Pareto frontier

Hardware platforms occupy fundamentally different regions of the $(p, t_g, t_{\mathrm{meas}})$ parameter space: superconducting transmons execute gates in $50$–$100\text{ ns}$ with typical target error rates $p \sim 10^{-3}$–$10^{-4}$, whereas neutral-atom and trapped-ion platforms execute gates $100\times$–$1{,}000\times$ more slowly ($10$–$100\,\mu\mathrm{s}$) while targeting lower physical error rates ($p \sim 10^{-4}$–$10^{-5}$). Running all eight hardware profiles through QDK on the identical frozen Grover circuit reveals a genuine **physical-qubit versus wall-clock-time Pareto frontier**:

![Physical error-rate sensitivity and hardware-family qubit-time Pareto frontier](../../assets/generated/codesign/hardware-and-error-sensitivity.svg)

| Hardware profile (illustrative QDK `GateBased` inputs) | $p$ | Gate / meas time | Distance $d$ | Min physical qubits | Runtime at min qubits (2 trials) | Shortest runtime (2 trials) |
|---|---:|---|---:|---:|---:|---:|
| Superconducting fast | $10^{-3}$ | 50 ns / 300 ns | 21 | 26,092 | 0.716 ms | 0.239 ms |
| Superconducting baseline (frozen) | $10^{-3}$ | 100 ns / 500 ns | 21 | 26,092 | 1.302 ms | 0.434 ms |
| Superconducting low-error (frozen) | $10^{-4}$ | 100 ns / 500 ns | 7 | 3,204 | 0.434 ms | 0.186 ms |
| Superconducting ultra-low | $10^{-5}$ | 100 ns / 500 ns | 3 | 205 | 0.186 ms | 0.186 ms |
| Neutral atom | $10^{-4}$ | 10 $\mu$s / 100 $\mu$s | 7 | 3,204 | 65.100 ms | 27.900 ms |
| Trapped ion | $10^{-4}$ | 50 $\mu$s / 100 $\mu$s | 7 | 3,204 | 151.900 ms | 65.100 ms |
| Trapped ion high-fidelity | $10^{-5}$ | 100 $\mu$s / 100 $\mu$s | 3 | 205 | 111.600 ms | 111.600 ms |

Comparing the superconducting $p = 10^{-3}$ baseline (26,092 qubits, 1.302 ms) against high-fidelity trapped ions at $p = 10^{-5}$ (205 qubits, 111.6 ms) illustrates why no single metric suffices: the high-fidelity slow architecture uses **$127\times$ fewer physical qubits**, while the fast superconducting processor finishes **$86\times$ sooner** in wall-clock time. Note that QDK's `GateBased` abstraction models cycle time from gate and readout durations alone; physical shuttling delays in neutral-atom or QCCD ion traps require architecture-specific transport models.

## Native QDK sweep 3: Magic-state factory co-design

Holding the exact frozen 3-qubit Grover circuit, superconducting timing ($100\text{ ns}/500\text{ ns}$), and error budget fixed, we replace QDK's default `RoundBasedFactory` with two native QDK alternatives: Litinski's compact distillation factories (`Litinski19Factory`) {cite:p}`ft_litinski_distillation_2019` and Gidney–Shutty–Jones magic-state cultivation (`GSJ24Factory`) {cite:p}`ft_gsj_2024`.

![Matched Grover native QDK factory co-design and strictly separated parametric qLDPC sensitivity](../../assets/generated/codesign/grover-codesign-pareto.svg)

| Native QDK factory model | $p$ | Distance $d$ | Min physical qubits | Runtime at min qubits (2 trials) | Qubit reduction vs. frozen baseline |
|---|---:|---:|---:|---:|---:|
| `RoundBasedFactory` (frozen baseline) | $10^{-3}$ | 21 | 26,092 | 1.302 ms | $1.00\times$ |
| `Litinski19Factory` (compact 15-to-1) | $10^{-3}$ | 15 | 19,248 | 0.930 ms | $1.36\times$ |
| `GSJ24Factory` (magic-state cultivation) | $10^{-3}$ | 7 | 1,618 | 0.434 ms | **$16.13\times$** |
| `RoundBasedFactory` (frozen baseline) | $10^{-4}$ | 7 | 3,204 | 0.434 ms | $1.00\times$ |
| `Litinski19Factory` (compact 15-to-1) | $10^{-4}$ | 9 | 3,552 | 0.558 ms | $0.90\times$ |
| `GSJ24Factory` (magic-state cultivation) | $10^{-4}$ | 3 | 658 | 0.186 ms | **$4.87\times$** |

Because the frozen 3-qubit Grover workload consumes only 28 $T$ states per trial (needing $T$-state fidelity $\sim 2 \times 10^{-5}$, well within cultivation's $p_L \gtrsim 10^{-9}$ regime), magic-state cultivation delivers a **Pareto-strict dominance** over round-based 15-to-1 distillation: **$16.1\times$ fewer physical qubits and $3.0\times$ faster runtime** at $p = 10^{-3}$.

## Cross-domain matched fault-tolerant landscape (all 10 handbook workloads)

To compare fault-tolerant resource bottlenecks **across every algorithm family in this handbook on strictly equal footing**, we run QDK 1.34.0 directly on the exact saved OpenQASM 3 circuits from all ten handbook domains under **one identical machine model** ($100\text{ ns}$ gate / $500\text{ ns}$ measurement, $p \in \{10^{-3}, 10^{-4}\}$, matched $1\%$ total failure target allocating $0.5\%$ physical failure across all $K$ serial trials via union bound, plus explicit additive $\varepsilon_{\mathrm{syn}} = 10^{-4}$ per-execution synthesis allowance via `ErrorComposition.UnionBound` whenever arbitrary $R_Z$ gates are present). On `grover-3q`, this unified rule reproduces the frozen baseline's exact minimum-qubit points (`26,092 q / 1.302 ms` at $p=10^{-3}$ and `3,204 q / 0.434 ms` at $p=10^{-4}$) bit-for-bit.

![Cross-domain matched fault-tolerant landscape across all ten handbook workloads comparing RoundBased distillation and GSJ24 cultivation](../../assets/generated/codesign/cross-domain-ft-landscape.svg)

| Handbook workload ($Q_{\mathrm{alg}}$, trials $K$) | Canonical $T$ / $R_Z$ / Meas (PSSPC tot $T$/run) | Bottleneck class | $p=10^{-3}$ `RoundBased` q (all-trial time) | $p=10^{-3}$ `GSJ24` q (time, gain) | $p=10^{-4}$ `RoundBased` q (time) | $p=10^{-4}$ `GSJ24` q (time, gain) |
|---|---:|---|---:|---:|---:|---:|
| **Simon $n=3$** (6q, $K=10$) | 0 / 0 / 6 (0) | Clifford-dominated | 1,940 (0.42 ms) | 1,940 (0.42 ms, $1.00\times$) | 340 (0.18 ms) | 340 (0.18 ms, $1.00\times$) |
| **Frozen Grover 3q** (3q, $K=2$) | 28 / 0 / 3 (28) | Exact-$T$-dominated | 26,092 (1.30 ms) | 1,618 (0.43 ms, **$16.13\times$**) | 3,204 (0.43 ms) | 658 (0.19 ms, **$4.87\times$**) |
| **Feistel-Grover 11q** (11q, $K=2$) | 420 / 0 / 11 (420) | Exact-$T$-dominated | 64,121 (14.65 ms) | 8,407 (9.48 ms, **$7.63\times$**) | 13,001 (6.03 ms) | 2,071 (4.31 ms, **$6.28\times$**) |
| **Hubbard Dimer JW** (4q, $K=1$) | 0 / 46 / 4 (690) | Rotation-synthesis | 70,255 (11.00 ms) | 2,869 (3.96 ms, **$24.49\times$**) | 12,895 (5.72 ms) | 1,189 (2.20 ms, **$10.85\times$**) |
| **Hubbard Dimer BK** (4q, $K=1$) | 0 / 46 / 4 (690) | Rotation-synthesis | 54,495 (13.57 ms) | 2,869 (5.31 ms, **$18.99\times$**) | 10,475 (6.49 ms) | 1,189 (2.95 ms, **$8.81\times$**) |
| **2D Jordan Gradient** (6q, $K=3$) | 12 / 26 / 6 (402) | Rotation-synthesis | 89,380 (14.55 ms) | 4,609 (5.24 ms, **$19.39\times$**) | 17,520 (7.57 ms) | 1,888 (2.91 ms, **$9.28\times$**) |
| **1D Poisson PDE 5q** (5q, $K=1$) | 5 / 164 / 5 (2,629) | Rotation-synthesis | 86,506 (54.42 ms) | 5,264 (26.03 ms, **$16.43\times$**) | 11,198 (26.03 ms) | 1,336 (11.83 ms, **$8.38\times$**) |
| **1D Poisson PDE 5q** (5q, $K=266{,}300$) | 5 / 164 / 5 (2,629) | Rotation-synthesis | 882,682 (15,752 s) | **Infeasible** ($p_L$ floor) | 111,366 (14,492 s) | **Infeasible** ($p_L$ floor) |
| **2q ZZ Quantum Kernel** (2q, $K=1{,}000$) | 0 / 11 / 2 (154) | Rotation-synthesis | 348,285 (2.78 s) | 4,885 (1.44 s, **$71.30\times$**) | 20,069 (2.11 s) | 1,799 (0.78 s, **$11.16\times$**) |
| **8q Option Pricing QAE** (8q, $K=15$) | 4,599 / 1,355 / 4 (28,989) | Rotation-synthesis | 297,425 (11.36 s) | 12,614 (6.82 s, **$23.58\times$**) | 21,545 (5.00 s) | 3,351 (3.18 s, **$6.43\times$**) |
| **8q TDA Hollow QPE** (8q, $K=200$) | 11 / 1,060 / 4 (19,091) | Rotation-synthesis | 381,385 (92.50 s) | 20,340 (70.30 s, **$18.75\times$**) | 40,185 (62.90 s) | 4,488 (33.30 s, **$8.95\times$**) |

Five overarching cross-domain lessons emerge directly from this equal-machine comparison:

1. **Bottleneck class governs architecture leverage:** Pure Clifford circuits like **Simon $n=3$** ($0$ $T$, $0$ $R_Z$) require zero magic-state factories, so `RoundBasedFactory` and `GSJ24Factory` yield identical physical footprints ($1{,}940$ qubits at $p = 10^{-3}$, $340$ at $p = 10^{-4}$). By contrast, every exact-$T$ and rotation-synthesis workload is overwhelmingly factory-dominated under 15-to-1 distillation.
2. **Shot count inflates peak hardware area via the union bound:** The tiny **2-qubit ZZ Quantum Kernel** ($11$ $R_Z$ gates/shot) demands **348,285 physical qubits** under `RoundBasedFactory` at $p = 10^{-3}$—*more* than the 8-qubit **Option Pricing QAE** circuit (297,425 qubits, 28,989 $T$/shot!)—strictly because running $K = 1{,}000$ serial shots tightens the per-trial physical fault cap to $5\times 10^{-6}$ and forces a deep multi-copy distillation block (96.8% factory qubits). Cultivation collapses that footprint by **$71.3\times$** to 4,885 qubits.
3. **Single-shot vs. full-budget divergence crosses cultivation's validity floor:** On the **5-qubit 1D Poisson PDE** circuit, a single execution ($K = 1$) runs cleanly under `GSJ24Factory` in just 5,264 qubits ($16.4\times$ smaller than `RoundBasedFactory`). Enforcing the full observable Hoeffding budget ($K = 266{,}300$ trials, $\sim 7.0 \times 10^8$ total $T$ states across the run, per-trial physical cap $1.88 \times 10^{-8}$) pushes required $T$-state fidelity below standalone cultivation's floor—rendering `GSJ24Factory` **infeasible at both $p = 10^{-3}$ and $p = 10^{-4}$** while `RoundBasedFactory` completes the full run in 882,682 qubits ($p = 10^{-3}$) or 111,366 qubits ($p = 10^{-4}$).
4. **Fermion-to-qubit mapping shapes spacetime tradeoffs even at matched $R_Z$ count:** The 4-qubit **Fermi-Hubbard Dimer** under Jordan–Wigner (JW) and Bravyi–Kitaev (BK) encodings compiles to identical canonical gate counts (`46 RZ`, `690` PSSPC $T$/run), yet their differing parallel rotation layering yields a clean qubit–time split under `RoundBasedFactory` ($70{,}255$ q / $11.00\text{ ms}$ for JW vs. $54{,}495$ q / $13.57\text{ ms}$ for BK at $p = 10^{-3}$).
5. **Continuous rotations dominate chemistry, finance, optimization, PDE, and TDA footprints:** Across all seven continuous-rotation workloads, PSSPC synthesis expands arbitrary $R_Z$ gates into $154$–$28{,}989$ $T$ states per shot, making rotation-count minimization and concrete synthesis accuracy the primary software levers before physical compilation even begins.

## Strictly separated parametric co-design sensitivity models

To probe architectural mechanisms beyond QDK's native planar surface-code engine without blurring model provenance, `src/openquantum/codesign_comparison.py` implements two transparent analytical sensitivity models tagged `model_tier = "parametric_sensitivity_model"`.

### Magic-state cultivation validity floor and postselection cost

Our parametric cultivation model explicitly parameterizes cultivation code distance $d_c \in \{3, 5\}$, graft distance $d_{\mathrm{graft}}$, postselection survival probability $p_{\mathrm{surv}} = \exp(-0.288\,d_c^2\,p/10^{-3})$, and enforces the Gidney–Shutty–Jones validity limit $p_{\mathrm{target}} \ge 10^{-9}$ {cite:p}`ft_gsj_2024`:

| Scenario ($100\text{ ns}/500\text{ ns}$, 2 cultivators) | $p$ | $d_c$ | Target $T$ error | Modeled $T$ error | Survival prob. | Within validity regime? | Total qubits | Modeled 2-trial runtime |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| Grover 3q ($d=11$) | $10^{-3}$ | 3 | $2.5\times 10^{-5}$ | $2.0\times 10^{-6}$ | 7.5% | **Yes** | 3,376 | 7.48 ms |
| Grover 3q ($d=11$) | $10^{-3}$ | 5 | $2.5\times 10^{-5}$ | $2.0\times 10^{-9}$ | 1.5% | **Yes** | 3,376 | 48.53 ms |
| Grover 3q ($d=5$) | $10^{-4}$ | 3 | $2.5\times 10^{-5}$ | $2.0\times 10^{-8}$ | 77.2% | **Yes** | 784 | 0.58 ms |
| Deep-circuit stress test ($d=19$) | $10^{-3}$ | 5 | $1.0\times 10^{-11}$ | $2.0\times 10^{-9}$ | 1.5% | **No** (needs distillation) | 10,096 | 63.47 ms |

Raising cultivation distance from $d_c = 3$ to $d_c = 5$ at $p = 10^{-3}$ suppresses $T$ error to $2 \times 10^{-9}$ at the cost of a $6.5\times$ postselection throughput slowdown; demanding $10^{-11}$ immediately breaches standalone cultivation's validity floor, flagging that secondary distillation is required.

### High-rate qLDPC / yoked memory + surface-code compute-bus hybrid

Our parametric hybrid memory model partitions $Q_{\mathrm{tot}}$ logical qubits into $(1 - f_{\mathrm{mem}}) Q_{\mathrm{tot}}$ active compute-bus qubits (encoded on rotated surface codes with $1.25\times$ routing overhead) and $f_{\mathrm{mem}} Q_{\mathrm{tot}}$ idle memory qubits encoded in bivariate-bicycle qLDPC blocks inspired by Bravyi et al.'s $\llbracket 144, 12, 12\rrbracket$ Gross code {cite:p}`ft_bravyi_bb_2024` (288 physical qubits per 12 logical qubits) or yoked surface codes {cite:p}`ft_gidney_yoked_2025`, while charging an explicit decoder-latency multiplier ($1.25\times$–$1.50\times$) and memory-to-bus transfer factor ($1 + 0.35 f_{\mathrm{mem}}$):

| Workload | Logical qubits | Memory share $f_{\mathrm{mem}}$ | $p$ | Pure surface code + factory | Hybrid memory + SC bus | Qubit reduction | Runtime (baseline $\to$ hybrid) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Grover 3q (compute-only) | 12 | 0% | $10^{-3}$ | 28,735 | 28,735 | **$1.00\times$** | 1.30 ms $\to$ 1.95 ms |
| Memory-heavy 100q (BB qLDPC) | 100 | 50% | $10^{-3}$ | 109,525 | 67,332 | **$1.63\times$** | 190.0 ms $\to$ 334.9 ms |
| Memory-heavy 100q (BB qLDPC) | 100 | 85% | $10^{-3}$ | 109,525 | 37,510 | **$2.92\times$** | 190.0 ms $\to$ 369.8 ms |
| Memory-heavy 100q (Yoked SC) | 100 | 85% | $10^{-4}$ | 33,525 | 9,071 | **$3.70\times$** | 110.0 ms $\to$ 178.4 ms |

This table makes the architectural tradeoff completely explicit:

- On compute-only small circuits such as 3-qubit Grover ($f_{\mathrm{mem}} = 0$), high-rate qLDPC memory offers **zero qubit savings** while incurring slower decoding.
- On wide memory-heavy workloads ($85\%$ idle storage), high-rate bivariate-bicycle or yoked memory cuts total physical footprint by **$2.9\times$–$3.7\times$**, paid for by a **$1.6\times$–$1.9\times$ wall-clock latency increase** from slower decoding and memory-bus teleportation.

## Compositional symbolic Bloq call-graph validation

Materializing full elementary-gate circuits becomes infeasible at cryptographic ($n = 256$) or industrial chemistry ($N = 54$–$100$) scales. Mirroring Qualtran's compositional `Bloq`/`CallGraph` methodology inside our locked Python environment, `src/openquantum/symbolic_bloq_resources.py` constructs hierarchical `SymbolicBloq` resource models and checks logical counts against 19 evaluated circuit instances before making separate model projections ([benchmark data (JSON)](../../assets/generated/frontiers-2026/symbolic-bloq-validation.json)):

- **19 / 19 circuit instances match the checked integer counts** (`symbolic == compiled` for logical qubits, `CCX`, and $T$-equivalent count), including Cuccaro adders ($n=4,8,16$), Gidney $4$-$T$ adders ($n=4,8,16$), Unary QROM ($M=16,64$), clean and dirty SelectSwap QROM ($M=64,256$), Hamming ($m=15,63$) and BCH $\ell=2$ ($m=15,31,63$) DQI decoders, and Renes–Costello–Batina projective EC adders ($n=3,4,8$: e.g., $203 \equiv 203$ qubits and $32{,}784 \equiv 32{,}784$ `CCX` at $n=8$).
- **Logical model evaluations and projections** (qubits and gates only):

| Compositional workload | Logical qubits | Exact Toffoli (`CCX`) | $4T$-AND equiv. | Call-graph nodes |
|---|---:|---:|---:|---:|
| SelectSwap QROM ($M=1024, w=16, \lambda=8$) | 159 | 728 | 2,912 | 3 |
| Unary QROM baseline ($M=1024, w=16$) | 35 | 2,044 | 8,176 | 2 |
| BCH $[63, 51, 5]$ $\ell=2$ DQI Decoder | 99 | 813 | 3,252 | 2 |
| P-256 Projective Shor ECDLP ($n=256$) | 6,404 | $1.37 \times 10^{10}$ | $5.47 \times 10^{10}$ | 11 |
| FeMoco THC QPE model ($N=54, M=350, \lambda=306\text{ Ha}$) | 541 | $1.62 \times 10^9$ | $6.48 \times 10^9$ | 5 |
| 100-orbital chemistry THC QPE model ($N=100, M=600, \lambda=650\text{ Ha}$) | 769 | $6.18 \times 10^9$ | $2.47 \times 10^{10}$ | 5 |

The exact agreement applies to the tabulated component counts. The large chemistry and elliptic-curve compositions do not inherit that verification; they are unscheduled logical projections, and the $4T$ column assumes a temporary-AND cost convention. No physical savings follow from those totals alone.

## Explicit assumption and provenance summary

| Model tier | Engine / source | Included costs | Excluded costs & caveats |
|---|---|---|---|
| **Frozen Grover baseline** | QDK 1.34.0 (`SurfaceCode` + `RoundBasedFactory`) | 28 exact $T$, 3 meas, 2 serial trials, 12 PSSPC logical patches, factories | Classical verification, compilation, external database loading |
| **QDK hardware & factory sweeps** | QDK 1.34.0 (`GateBased`, `Litinski19Factory`, `GSJ24Factory`) | Identical frozen QASM & failure budget across 8 timing/error profiles & 3 factories | Neutral-atom/ion shuttling transport, crosstalk, decoder hardware power |
| **QDK cross-domain landscape** | QDK 1.34.0 (`PSSPC`, `UnionBound`, `RoundBasedFactory`, `GSJ24Factory`) | Exact saved OpenQASM 3 circuits across all 10 handbook domains (11 scenarios), matched $100\text{ ns}/500\text{ ns}$, $1\%$ failure target | Classical postprocessing/decoding, external QRAM/data-loading costs; PSSPC mean-fit synthesis |
| **QDK vs. Ross–Selinger synthesis sweep** | QDK `PSSPC` + Qiskit `gridsynth_rz` | 4-qubit QPE with 9 arbitrary $R_Z$, 15 trials, $\varepsilon_{\mathrm{syn}} \in \{10^{-3}, 10^{-4}, 10^{-6}\}$ | PSSPC is a mean-fit model (no concrete words); RS counts exclude Clifford routing |
| **Parametric cultivation & qLDPC hybrids** | Analytical sensitivity formulas (`codesign_comparison.py`) | Explicit $p_L \ge 10^{-9}$ floor, survival retries, code rate $k/n$, $1.25\times$ bus routing, decoder latency | Not native QDK simulations; intended for sensitivity bounds, not hardware guarantees |

## Reproduce and verify

```bash
python scripts/generate_codesign.py
python scripts/verify_frozen_baseline.py
pytest tests/test_codesign.py tests/test_frozen_baseline.py
```

The verification suite confirms bit-exact preservation of the frozen Grover baseline, strict monotonicity across physical error rates and synthesis budgets, Pareto non-dominance within every hardware profile, full cross-domain landscape reproduction (including Simon Clifford invariance, Grover bit-exact identity, and Poisson full-budget cultivation infeasibility), validity-floor enforcement in the cultivation model, and zero gain for qLDPC memory on compute-only circuits.

## References

```{bibliography}
:filter: docname in docnames
```
