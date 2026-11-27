---
title: "Matched co-design comparisons"
description: "Equal-task fault-tolerant comparisons anchored to the frozen Grover surface-code baseline across error rates, hardware timing profiles, magic-state cultivation, and qLDPC hybrids."
downloads:
  - file: ../../notebooks/codesign_comparison.ipynb
    title: "Executable co-design comparison notebook"
  - file: ../../assets/generated/codesign/codesign-summary.csv
    title: "Matched co-design summary (CSV)"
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

## Explicit assumption and provenance summary

| Model tier | Engine / source | Included costs | Excluded costs & caveats |
|---|---|---|---|
| **Frozen Grover baseline** | QDK 1.34.0 (`SurfaceCode` + `RoundBasedFactory`) | 28 exact $T$, 3 meas, 2 serial trials, 12 PSSPC logical patches, factories | Classical verification, compilation, external database loading |
| **QDK hardware & factory sweeps** | QDK 1.34.0 (`GateBased`, `Litinski19Factory`, `GSJ24Factory`) | Identical frozen QASM & failure budget across 8 timing/error profiles & 3 factories | Neutral-atom/ion shuttling transport, crosstalk, decoder hardware power |
| **QDK vs. Ross–Selinger synthesis sweep** | QDK `PSSPC` + Qiskit `gridsynth_rz` | 4-qubit QPE with 9 arbitrary $R_Z$, 15 trials, $\varepsilon_{\mathrm{syn}} \in \{10^{-3}, 10^{-4}, 10^{-6}\}$ | PSSPC is a mean-fit model (no concrete words); RS counts exclude Clifford routing |
| **Parametric cultivation & qLDPC hybrids** | Analytical sensitivity formulas (`codesign_comparison.py`) | Explicit $p_L \ge 10^{-9}$ floor, survival retries, code rate $k/n$, $1.25\times$ bus routing, decoder latency | Not native QDK simulations; intended for sensitivity bounds, not hardware guarantees |

## Reproduce and verify

```bash
python scripts/generate_codesign.py
python scripts/verify_frozen_baseline.py
pytest tests/test_codesign.py
```

The verification suite confirms bit-exact preservation of the frozen Grover baseline, strict monotonicity across physical error rates and synthesis budgets, Pareto non-dominance within every hardware profile, validity-floor enforcement in the cultivation model, and zero gain for qLDPC memory on compute-only circuits.

## References

```{bibliography}
:filter: docname in docnames
```
