---
title: "Rotation synthesis and error-budget accounting"
description: "Clifford+T Ross-Selinger synthesis, separation of algorithmic, synthesis, sampling, and physical fault budgets, trial accounting, and PSSPC versus concrete synthesis models."
---

## Why arbitrary rotations dominate logical-to-physical translation

Textbook quantum circuits—phase estimation, quantum Fourier transforms, Trotterized Hamiltonian dynamics, quantum signal processing, and quantum kernels—are written with continuous single-qubit rotations $R_Z(\theta) = \exp(-i\theta Z / 2)$ for arbitrary real angles $\theta \in [0, 2\pi)$. A fault-tolerant surface-code processor, however, natively executes only a **discrete universal gate set** such as $\text{Clifford}+T = \{H, S, CX, T\}$ {cite:p}`ft_dalzell_2025`. Every non-Clifford angle that is not an exact integer multiple of $\pi/4$ must be approximated to a target diamond-distance accuracy $\varepsilon_{\mathrm{rot}}$ by a finite sequence of Clifford and $T$ gates.

Ignoring rotation synthesis or assigning unit cost to continuous rotations distorts resource estimates by one to two orders of magnitude. On our 8-qubit TDA Laplacian QPE circuit in [Quantum machine learning and TDA](../qml-tda.md), 1,060 continuous rotations expand into **19,091 synthesized $T$ states per shot** under QDK's mean-fit model—more than $50\times$ larger than the underlying discrete Clifford+$T$ baseline.

## Clifford+T synthesis: Ross–Selinger vs. probabilistic protocols

### Optimal ancilla-free synthesis (Ross–Selinger)

For deterministic, ancilla-free approximation of a single $R_Z(\theta)$ gate to operator-norm (or diamond-distance) error $\varepsilon_{\mathrm{rot}}$, the Ross–Selinger grid algorithm (`gridsynth`) achieves the information-theoretic optimal asymptotic scaling {cite:p}`ft_ross_selinger_2016`:

$$
N_T^{\mathrm{RS}}(\varepsilon_{\mathrm{rot}}) \approx 3 \log_2\!\left(\frac{1}{\varepsilon_{\mathrm{rot}}}\right) + O\!\left(\log\log\frac{1}{\varepsilon_{\mathrm{rot}}}\right).
$$

For a typical target $\varepsilon_{\mathrm{rot}} = 10^{-6}$, ancilla-free Ross–Selinger synthesis requires roughly $60$–$70$ $T$ gates per rotation; at $\varepsilon_{\mathrm{rot}} = 10^{-10}$, roughly $100$–$110$ $T$ gates. Every compiled sequence is concrete, exact in $\mathbb{Z}[1/\sqrt{2}, i]$, and verifiable directly by matrix multiplication.

### Ancilla-assisted repeat-until-success and mixed-fallback protocols

Allowing clean ancilla qubits, mid-circuit measurements, and classical randomness reduces the constant prefactor by up to $6\times$:

- **Repeat-until-success (RUS) and fallback protocols** {cite:p}`ft_bocharov_2015`: Achieve expected $T$-count $\approx 1.15 \log_2(1/\varepsilon_{\mathrm{rot}})$ at the cost of variable-length execution tails and conditional recovery branches.
- **Mixed-fallback / probabilistic synthesis** {cite:p}`ft_kliuchnikov_2023`: By randomly sampling between two nearby unitary approximations whose coherent errors cancel in expectation, the diamond-distance error scales quadratically in the unitary error, reducing expected $T$-count to roughly

$$
N_T^{\mathrm{PSSPC}}(\varepsilon_{\mathrm{rot}}) \approx 0.53 \log_2\!\left(\frac{1}{\varepsilon_{\mathrm{rot}}}\right) + 4.86.
$$

This mean linear fit (valid for $\varepsilon_{\mathrm{rot}} < 10^{-4}$) is the exact formula implemented inside QDK 1.34.0's `PSSPC` trace transform {cite:p}`ft_beverland_2022`.

### Concrete comparison on a rotation-heavy 4-qubit QPE workload

To make the gap between resource models and concrete gate synthesis transparent, we build a 4-qubit phase-estimation circuit (3 phase qubits, 1 target qubit, irrational eigenphase $1/\sqrt{11}$, explicit inverse QFT) containing **9 arbitrary-angle $R_Z$ rotations** per execution after lowering to the logical rotation basis. Running 15 serial trials under a $0.005$ whole-workload physical fault budget and sweeping the per-execution synthesis budget $\varepsilon_{\mathrm{syn}} \in \{10^{-3}, 10^{-4}, 10^{-6}\}$ (allocating $\varepsilon_{\mathrm{rot}} = \varepsilon_{\mathrm{syn}} / 9$ per rotation by the triangle-inequality union bound) yields:

![Rotation-heavy 4-qubit QPE synthesis T-count and QDK surface-code scaling](../../assets/generated/codesign/synthesis-budget-tradeoff.svg)

| Per-execution $\varepsilon_{\mathrm{syn}}$ | Per-rotation $\varepsilon_{\mathrm{rot}}$ | QDK PSSPC $T$/rot | PSSPC total $T$/run | Concrete Ross–Selinger (`gridsynth_rz`) $T$/run | Ratio (RS / PSSPC) | QDK min qubits ($p=10^{-3}$ / $10^{-4}$) | QDK 15-trial runtime ($p=10^{-3}$ / $10^{-4}$) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| $10^{-3}$ | $1.11\times 10^{-4}$ | 12 | 114 | 377 | $3.31\times$ | 48,055 / 9,275 | 43.47 ms / 17.01 ms |
| $10^{-4}$ | $1.11\times 10^{-5}$ | 14 | 132 | 466 | $3.53\times$ | 48,055 / 9,275 | 49.68 ms / 19.44 ms |
| $10^{-6}$ | $1.11\times 10^{-7}$ | 18 | 168 | 656 | $3.90\times$ | 73,695 / 9,275 | 62.10 ms / 24.30 ms |

Three quantitative lessons emerge directly from this matched sweep:

1. **Tightening synthesis precision jumps factory allocation:** At $p = 10^{-3}$, tightening $\varepsilon_{\mathrm{syn}}$ from $10^{-4}$ to $10^{-6}$ forces a larger magic-state factory allocation and pushes minimum physical qubits from **48,055 to 73,695** (+53%) while extending 15-trial runtime from 49.68 ms to 62.10 ms.
2. **PSSPC mean-fit vs. concrete ancilla-free synthesis differs by $3.3\times$–$3.9\times$:** QDK's `PSSPC` mean fit is an optimistic *cost model* assuming probabilistic mixed-fallback synthesis with ancillas and random angle distribution; it does **not** emit concrete Clifford+$T$ circuits or certify worst-case angles. Concrete ancilla-free Ross–Selinger synthesis (`gridsynth_rz`) produces verifiable exact gate streams at $3.3\times$–$3.9\times$ more $T$ gates.
3. **Never mix models across competing algorithms:** Comparing Algorithm A priced under PSSPC against Algorithm B priced under concrete ancilla-free Ross–Selinger manufactures an artificial $3.5\times$ artifact unrelated to algorithmic merit.

## Separating the four error budgets

A sound end-to-end fault-tolerant ledger never lumps distinct mathematical quantities into a single generic "$\varepsilon$." Four separate error sources must be tracked and combined explicitly:

| Error source | Mathematical type | Examples | How it accumulates across $K$ serial trials |
|---|---|---|---|
| **1. Algorithmic approximation** ($\varepsilon_{\mathrm{alg}}$) | Deterministic bias / operator norm | Trotter error, QSP polynomial truncation, QPE bin width | Fixed per circuit; does not vanish with more shots |
| **2. Coherent synthesis error** ($\varepsilon_{\mathrm{syn}}$) | Operator / diamond distance | Clifford+$T$ approximation of $N_{\mathrm{rot}}$ arbitrary angles | Adds linearly across gates ($\sum_j \varepsilon_j \le \varepsilon_{\mathrm{syn}}$); fixed coherent bias per shot |
| **3. Sampling / statistical error** ($\varepsilon_{\mathrm{stat}}, \delta_{\mathrm{stat}}$) | Tail probability for precision $\varepsilon_{\mathrm{stat}}$ | Missed Grover marked state, Hoeffding mean estimation interval | Shrinks exponentially with trials $K$: e.g. $(1 - p_{\mathrm{succ}})^K \le \delta_{\mathrm{stat}}$ |
| **4. Physical QEC & factory faults** ($\delta_{\mathrm{phys}}$) | Event probability of logical failure | Uncorrected surface-code error chain or faulty distilled $T$ state | Union bound across all $K$ trials: $K \cdot p_{\mathrm{phys,trial}} \le \delta_{\mathrm{phys}}$ |

### Decision-problem vs. observable-estimation budgets

- **Decision / search problems (e.g., Grover, Shor factoring):** The output is a classically verifiable bitstring. Total failure probability $\delta_{\mathrm{total}}$ is split via a union bound between sampling failure and physical faults:

$$
\delta_{\mathrm{total}} \ge \delta_{\mathrm{stat}} + \delta_{\mathrm{phys}},
\qquad
K = \left\lceil \frac{\ln \delta_{\mathrm{stat}}}{\ln(1 - p_{\mathrm{succ}})} \right\rceil,
\qquad
p_{\mathrm{phys,trial}} \le \frac{\delta_{\mathrm{phys}}}{K}.
$$

  In the frozen 3-qubit Grover baseline ($\delta_{\mathrm{total}} = 0.01$, $p_{\mathrm{succ}} = 121/128 = 0.9453125$), reserving $\delta_{\mathrm{stat}} = 0.005$ and $\delta_{\mathrm{phys}} = 0.005$ requires $K = 2$ serial trials (actual ideal sampling failure $(7/128)^2 \approx 0.002991$), assigning each trial a physical-failure cap of $0.0025$.

- **Scalar observable estimation (e.g., expectation value $\langle O\rangle \in [a, b]$ with width $W = b - a$):** Bias and statistical precision must fit inside the additive accuracy target $\varepsilon_{\mathrm{abs}}$:

$$
\varepsilon_{\mathrm{alg}} + \varepsilon_{\mathrm{syn,obs}} + \varepsilon_{\mathrm{stat}} \le \varepsilon_{\mathrm{abs}},
$$

  where Hoeffding's inequality fixes the shot count $K = \bigl\lceil \frac{W^2 \ln(2/\delta_{\mathrm{stat}})}{2 \varepsilon_{\mathrm{stat}}^2} \bigr\rceil$ and the per-trial synthesis allowance satisfies $W \cdot \varepsilon_{\mathrm{syn}} \le \varepsilon_{\mathrm{syn,obs}}$ (under the conditioning hypothesis that $\varepsilon_{\mathrm{syn}}$ upper-bounds output total variation distance). The physical failure budget $\delta_{\mathrm{phys}}$ remains a separate *confidence* probability, never traded against observable bias.

## Serial vs. parallel trial accounting

When an algorithm requires $K$ independent executions to reach target confidence, two execution schedules define opposite ends of the qubit–time trade space:

- **Serial execution (handbook default):** Run all $K$ trials sequentially on one quantum processor. Peak physical qubit count equals the single-trial footprint $Q_{\mathrm{peak}} = Q_1$, total wall-clock runtime scales linearly as $T_{\mathrm{all}} = K \cdot T_1$, and each trial must meet the tighter per-trial physical fault cap $\delta_{\mathrm{phys}}/K$ (which can slightly increase required code distance $d$ and factory depth compared to a single-trial estimate!).
- **Parallel execution across $P$ independent processors:** Peak physical qubits scale as $P \cdot Q_1$ while wall-clock runtime drops to $\lceil K / P\rceil T_1$. Crucially, the total spacetime volume $Q_{\mathrm{peak}} \cdot T_{\mathrm{all}}$ and the union-bound per-trial fault cap $\delta_{\mathrm{phys}}/K$ remain unchanged—parallelism buys wall-clock latency strictly by purchasing additional hardware area.

## QDK PSSPC mean-fit vs. serialized Ross–Selinger instrument models

Throughout this handbook, two complementary resource-estimation instruments are kept strictly labeled:

1. **QDK `qdk.qre` PSSPC conditional model** (`src/openquantum/resource_estimation.py`): Parses lowered OpenQASM 3 traces, counts exact $T$ and arbitrary $R_Z$ instructions, selects a fixed `num_ts_per_rotation` from the PSSPC mixed-fallback mean fit, enforces explicit additive separation (`ErrorComposition.UnionBound`) between synthesis model error and physical fault probability, and enumerates rotated surface-code and round-based factory Pareto frontiers. It is fast and consistent across chapters, but abstracts Clifford scheduling and emits no concrete synthesis sequence.
2. **Serialized Ross–Selinger instrument model** (`src/openquantum/instrument_resources.py`): Materializes concrete Clifford+$T$ gate words via `gridsynth_rz`, routes remote CNOT gates explicitly on a declared layout, and charges every reset, readout, idle wait, classical controller branch, and failed factory attempt. It provides tighter concrete-circuit accountability at higher computational cost.

Keeping these two tiers distinct ensures readers always know whether a reported physical count is a conditional mean-fit projection or a concrete synthesized-circuit ledger.

## References

```{bibliography}
:filter: docname in docnames
```
