---
title: "Rotation synthesis and error-budget accounting"
description: "Verified Clifford+T Ross-Selinger synthesis, separation of algorithmic, synthesis, sampling, and physical fault budgets, trial accounting, and PSSPC versus concrete synthesis models."
downloads:
  - file: ../../notebooks/synthesis_and_budgets.ipynb
    title: "Executable synthesis & 4-budget accounting notebook"
  - file: ../../assets/generated/ft-synthesis/synthesis-sweep.csv
    title: "Verified Ross-Selinger synthesis sweep (CSV)"
  - file: ../../assets/generated/ft-synthesis/budget-allocation.csv
    title: "Four-budget observable sensitivity table (CSV)"
  - file: ../../assets/generated/ft-synthesis/summary.json
    title: "Synthesis & error-budget report (JSON)"
---

## Why arbitrary rotations dominate logical-to-physical translation

Textbook quantum circuits—phase estimation, quantum Fourier transforms, Trotterized Hamiltonian dynamics, quantum signal processing, and quantum kernels—are written with continuous single-qubit rotations $R_Z(\theta) = \exp(-i\theta Z / 2)$ for arbitrary real angles $\theta \in [0, 2\pi)$. A fault-tolerant surface-code processor, however, natively executes only a **discrete universal gate set** such as $\text{Clifford}+T = \{H, S, CX, T\}$ {cite:p}`ft_dalzell_2025`. Every non-Clifford angle that is not an exact integer multiple of $\pi/4$ must be approximated to a target diamond-distance or operator-norm accuracy $\varepsilon_{\mathrm{rot}}$ by a finite sequence of Clifford and $T$ gates.

Ignoring rotation synthesis or assigning unit cost to continuous rotations distorts resource estimates by one to two orders of magnitude. On our 8-qubit TDA Laplacian QPE circuit in [Quantum machine learning and TDA](../qml-tda.md), 1,060 continuous rotations expand into **19,091 synthesized $T$ states per shot** under QDK's mean-fit model—more than $1{,}700\times$ larger than the 11 explicit $T$ gates in the un-synthesized circuit.

## Clifford+T synthesis: verified Ross–Selinger vs. probabilistic protocols

### Optimal ancilla-free synthesis (Ross–Selinger)

For deterministic, ancilla-free approximation of a single $R_Z(\theta)$ gate to operator-norm error $\varepsilon_{\mathrm{rot}}$, the Ross–Selinger grid algorithm (`gridsynth`) achieves the information-theoretic optimal asymptotic scaling {cite:p}`ft_ross_selinger_2016`:

$$
N_T^{\mathrm{RS}}(\varepsilon_{\mathrm{rot}}) \approx 3 \log_2\!\left(\frac{1}{\varepsilon_{\mathrm{rot}}}\right) + O\!\left(\log\log\frac{1}{\varepsilon_{\mathrm{rot}}}\right).
$$

Every compiled sequence consists exclusively of elementary single-qubit Clifford+$T$ gates in $\mathbb{Z}[1/\sqrt{2}, i]$ and can be independently verified by direct $2 \times 2$ unitary matrix multiplication.

### Ancilla-assisted repeat-until-success and mixed-fallback protocols

Allowing clean ancilla qubits, mid-circuit measurements, and classical randomness reduces the constant prefactor by up to $\sim 5.6\times$ asymptotically:

- **Repeat-until-success (RUS) and fallback protocols** {cite:p}`ft_bocharov_2015`: Achieve expected $T$-count $\approx 1.15 \log_2(1/\varepsilon_{\mathrm{rot}})$ at the cost of variable-length execution tails and conditional recovery branches.
- **Mixed-fallback / probabilistic synthesis** {cite:p}`ft_kliuchnikov_2023`: By randomly sampling between two nearby unitary approximations whose coherent errors cancel in expectation, the diamond-distance error scales quadratically in the unitary error, reducing expected $T$-count to roughly

$$
N_T^{\mathrm{PSSPC}}(\varepsilon_{\mathrm{rot}}) \approx 0.53 \log_2\!\left(\frac{1}{\varepsilon_{\mathrm{rot}}}\right) + 4.86.
$$

This mean linear fit (valid for $\varepsilon_{\mathrm{rot}} < 10^{-4}$) is the exact formula implemented inside QDK 1.34.0's `PSSPC` trace transform {cite:p}`ft_beverland_2022`.

### Direct verification across 8 orders of magnitude ($\varepsilon_{\mathrm{rot}} \in [10^{-2}, 10^{-10}]$)

To quantify the exact empirical gap between concrete ancilla-free synthesis and QDK's probabilistic mean fit, `src/openquantum/ft_architecture_budgets.py` invokes Qiskit's concrete `gridsynth_rz` across nine accuracies $\varepsilon_{\mathrm{rot}} \in \{10^{-2}, 10^{-3}, \dots, 10^{-10}\}$ on three irrational angles $\theta \in \{\pi/7,\; 1/\sqrt{11},\; \sqrt{2}\}$ ($27$ concrete Clifford+$T$ circuits). Every circuit is independently multiplied out as an exact $2 \times 2$ NumPy matrix product of elementary $\{H, S, T, X\}$ gates and checked against $R_Z(\theta)$ modulo optimal global phase:

$$
\varepsilon_{\mathrm{op}}(U, R_Z(\theta)) = \min_{\phi \in [0, 2\pi)} \bigl\lVert e^{-i\phi} U - R_Z(\theta) \bigr\rVert_2 \le \varepsilon_{\mathrm{rot}}.
$$

**All 27 / 27 synthesized sequences pass ($100\%$)** with measured operator-norm error strictly below $\varepsilon_{\mathrm{rot}}$ (typically $0.38\times$–$0.50\times\,\varepsilon_{\mathrm{rot}}$):

![Concrete Qiskit Ross-Selinger synthesis versus QDK PSSPC fit and independent 2x2 unitary verification](../../assets/generated/ft-synthesis/ross-selinger-vs-psspc.svg)

| Target $\varepsilon_{\mathrm{rot}}$ | Measured `gridsynth_rz` $T$ (min / mean / max) | $3\log_2(1/\varepsilon_{\mathrm{rot}})$ asymptote | QDK PSSPC fit $0.53\log_2(1/\varepsilon){+}4.86$ (int) | Ratio (RS / PSSPC cont.) | Worst verified $2\times 2$ error | 3/3 pass? |
|---:|---:|---:|---:|---:|---:|---|
| $10^{-2}$ | 20 / 21.00 / 23 | 19.93 | 8.38 (9) | $2.51\times$ | $4.97\times 10^{-3}$ | **Yes** |
| $10^{-3}$ | 31 / 32.00 / 33 | 29.90 | 10.14 (11) | $3.16\times$ | $4.96\times 10^{-4}$ | **Yes** |
| $10^{-4}$ | 40 / 41.33 / 43 | 39.86 | 11.90 (12) | $3.47\times$ | $3.80\times 10^{-5}$ | **Yes** |
| $10^{-5}$ | 51 / 52.33 / 54 | 49.83 | 13.66 (14) | $3.83\times$ | $4.36\times 10^{-6}$ | **Yes** |
| $10^{-6}$ | 62 / 62.67 / 63 | 59.79 | 15.42 (16) | $4.06\times$ | $3.88\times 10^{-7}$ | **Yes** |
| $10^{-7}$ | 72 / 73.00 / 74 | 69.76 | 17.18 (18) | $4.25\times$ | $4.64\times 10^{-8}$ | **Yes** |
| $10^{-8}$ | 81 / 82.67 / 84 | 79.73 | 18.94 (19) | $4.36\times$ | $4.60\times 10^{-9}$ | **Yes** |
| $10^{-9}$ | 90 / 93.00 / 95 | 89.69 | 20.71 (21) | $4.49\times$ | $4.25\times 10^{-10}$ | **Yes** |
| $10^{-10}$ | 101 / 102.33 / 104 | 99.66 | 22.47 (23) | $4.55\times$ | $4.95\times 10^{-11}$ | **Yes** |

Across all nine precision targets, concrete `gridsynth_rz` tracks the information-theoretic $3\log_2(1/\varepsilon_{\mathrm{rot}})$ asymptote tightly with a small $+1.1$ to $+3.3$ $T$-gate additive offset, while the ratio relative to QDK's PSSPC mean fit climbs monotonically from **$2.51\times$** at $\varepsilon_{\mathrm{rot}} = 10^{-2}$ to **$4.55\times$** at $\varepsilon_{\mathrm{rot}} = 10^{-10}$ (converging asymptotically toward $3 / 0.53 \approx 5.66\times$).

### Concrete circuit impact on a rotation-heavy 4-qubit QPE workload

To observe how synthesis precision feeds directly into physical surface-code sizing, we build a 4-qubit phase-estimation circuit (3 phase qubits, 1 target qubit, irrational eigenphase $1/\sqrt{11}$, explicit inverse QFT) containing **9 arbitrary-angle $R_Z$ rotations** per execution after lowering to the logical rotation basis. Running 15 serial trials under a $0.005$ whole-workload physical fault budget and sweeping the per-execution synthesis budget $\varepsilon_{\mathrm{syn}} \in \{10^{-3}, 10^{-4}, 10^{-6}\}$ (allocating $\varepsilon_{\mathrm{rot}} = \varepsilon_{\mathrm{syn}} / 9$ per rotation by the triangle-inequality union bound) yields:

![Rotation-heavy 4-qubit QPE synthesis T-count and QDK surface-code scaling](../../assets/generated/codesign/synthesis-budget-tradeoff.svg)

| Per-execution $\varepsilon_{\mathrm{syn}}$ | Per-rotation $\varepsilon_{\mathrm{rot}}$ | QDK PSSPC $T$/rot | PSSPC total $T$/run | Concrete Ross–Selinger (`gridsynth_rz`) $T$/run | Ratio (RS / PSSPC) | QDK min qubits ($p=10^{-3}$ / $10^{-4}$) | QDK 15-trial runtime ($p=10^{-3}$ / $10^{-4}$) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| $10^{-3}$ | $1.11\times 10^{-4}$ | 12 | 114 | 377 | $3.31\times$ | 48,055 / 9,275 | 43.47 ms / 17.01 ms |
| $10^{-4}$ | $1.11\times 10^{-5}$ | 14 | 132 | 466 | $3.53\times$ | 48,055 / 9,275 | 49.68 ms / 19.44 ms |
| $10^{-6}$ | $1.11\times 10^{-7}$ | 18 | 168 | 656 | $3.90\times$ | 73,695 / 9,275 | 62.10 ms / 24.30 ms |

Three quantitative lessons emerge directly from this matched sweep:

1. **Tightening synthesis precision jumps factory allocation:** At $p = 10^{-3}$, tightening $\varepsilon_{\mathrm{syn}}$ from $10^{-4}$ to $10^{-6}$ forces a larger magic-state factory allocation and pushes minimum physical qubits from **48,055 to 73,695** (+53%) while extending 15-trial runtime from 49.68 ms to 62.10 ms.
2. **PSSPC mean-fit vs. concrete ancilla-free synthesis differs by $3.3\times$–$3.9\times$:** QDK's `PSSPC` mean fit is an optimistic *cost model* assuming probabilistic mixed-fallback synthesis with ancillas and random angle distribution; it does **not** emit concrete Clifford+$T$ circuits or certify worst-case angles.
3. **Never mix models across competing algorithms:** Comparing Algorithm A priced under PSSPC against Algorithm B priced under concrete ancilla-free Ross–Selinger manufactures an artificial $3.5\times$–$4.5\times$ artifact unrelated to algorithmic merit.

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

### Optimal 4-budget split and serial-vs-parallel spacetime curves

Because sampling cost scales **quadratically** ($K \propto 1/\varepsilon_{\mathrm{stat}}^2$) while rotation-synthesis cost scales only **logarithmically** ($N_T \propto \log(1/\varepsilon_{\mathrm{syn}})$), an even 33%/33%/33% split wastes huge spacetime volume. Coupling our 4-budget allocator directly to QDK 1.34.0 (`RoundBasedFactory`, $p = 10^{-3}$) on a 10-logical-qubit, 100-$R_Z$ bounded-observable benchmark ($W = 2$, $\varepsilon_{\mathrm{abs}} = 0.05$, $\varepsilon_{\mathrm{alg}} = 10\%$, $\delta_{\mathrm{stat}} = \delta_{\mathrm{phys}} = 0.005$) exposes a sharp **interior spacetime-volume minimum** near $\varepsilon_{\mathrm{stat}} = 88\%,\; \varepsilon_{\mathrm{syn}} = 2\%$:

![Four-budget observable allocation sensitivity and serial versus P-parallel iso-spacetime curves](../../assets/generated/ft-synthesis/four-budget-allocation.svg)

| Budget split ($\varepsilon_{\mathrm{alg}} / \varepsilon_{\mathrm{syn}} / \varepsilon_{\mathrm{stat}}$) | Hoeffding shots $K$ | QDK PSSPC $T$/rot | QDK min physical qubits ($d=25$) | All-shot serial runtime | Spacetime volume ($Q \cdot T$) |
|---|---:|---:|---:|---:|---:|
| $10\% / 75\% / 15\%$ | 213,030 | 12 | 745,870 | 6,976.7 s | 5,203.7 Mqubit·s |
| $10\% / 50\% / 40\%$ | 29,958 | 12 | 653,670 | 981.1 s | 641.3 Mqubit·s |
| $10\% / 20\% / 70\%$ | 9,782 | 13 | 422,190 | 344.8 s | 145.6 Mqubit·s |
| **$10\% / 2\% / 88\%$ (optimum)** | **6,190** | **15** | **422,190** | **249.1 s** | **105.2 Mqubit·s** |
| $10\% / 0.1\% / 89.9\%$ | 5,931 | 17 | 422,190 | 268.4 s | 113.3 Mqubit·s |
| $10\% / 0.01\% / 89.99\%$ | 5,919 | 19 | 422,190 | 297.4 s | 125.6 Mqubit·s |

Shifting statistical share from $15\%$ to $88\%$ cuts Hoeffding shots by **$34.4\times$**, relaxes the per-shot union-bound fault cap enough to cut QDK peak physical qubits by **$1.77\times$** (745,870 $\to$ 422,190), and shrinks total spacetime volume by **$49.5\times$** (5,203.7 $\to$ 105.2 Mqubit·s). Over-tightening synthesis further ($\varepsilon_{\mathrm{syn}} = 0.01\%$) saves only $4\%$ in shots while inflating $T$/rot by $+27\%$, driving spacetime volume back up to 125.6 Mqubit·s.

## Serial vs. parallel trial accounting

When an algorithm requires $K$ independent executions to reach target confidence, two execution schedules define opposite ends of the qubit–time trade space (panel (b) above, computed for $K = 1{,}000$ trials on our 10-qubit / 100-$R_Z$ circuit at $p = 10^{-3}$):

- **Serial execution (handbook default, $P = 1$):** Run all $K$ trials sequentially on one quantum processor. Peak physical qubit count equals the single-trial footprint $Q_{\mathrm{peak}} = Q_1$ ($303{,}670$ qubits under `RoundBasedFactory`, $18{,}699$ qubits under `GSJ24Factory`), total wall-clock runtime scales linearly as $T_{\mathrm{all}} = K \cdot T_1$, and each trial must meet the tighter per-trial physical fault cap $\delta_{\mathrm{phys}}/K$.
- **Parallel execution across $P$ independent processors:** Peak physical qubits scale as $P \cdot Q_1$ while wall-clock runtime drops to $\lceil K / P\rceil T_1$. Crucially, the total spacetime volume $Q_{\mathrm{peak}} \cdot T_{\mathrm{all}} \ge K Q_1 T_1$ (with equality whenever $P \mid K$) and the union-bound per-trial fault cap $\delta_{\mathrm{phys}}/K$ remain unchanged—parallelism buys wall-clock latency strictly by purchasing additional hardware area.

## QDK PSSPC mean-fit vs. serialized Ross–Selinger instrument models

Throughout this handbook, two complementary resource-estimation instruments are kept strictly labeled:

1. **QDK `qdk.qre` PSSPC conditional model** (`src/openquantum/resource_estimation.py`): Parses lowered OpenQASM 3 traces, counts exact $T$ and arbitrary $R_Z$ instructions, selects a fixed `num_ts_per_rotation` from the PSSPC mixed-fallback mean fit, enforces explicit additive separation (`ErrorComposition.UnionBound`) between synthesis model error and physical fault probability, and enumerates rotated surface-code and magic-state factory Pareto frontiers. It is fast and consistent across chapters, but abstracts Clifford scheduling and emits no concrete synthesis sequence.
2. **Serialized Ross–Selinger instrument model** (`src/openquantum/instrument_resources.py`): Materializes concrete Clifford+$T$ gate words via `gridsynth_rz`, routes remote CNOT gates explicitly on a declared layout, and charges every reset, readout, idle wait, classical controller branch, and failed factory attempt. It provides tighter concrete-circuit accountability at higher computational cost.

Keeping these two tiers distinct ensures readers always know whether a reported physical count is a conditional mean-fit projection or a concrete synthesized-circuit ledger.

## Reproduce and verify

```bash
python scripts/generate_ft_architecture_budgets.py
pytest tests/test_ft_architecture_budgets.py
```

The automated test suite independently multiplies every synthesized `gridsynth_rz` Clifford+$T$ circuit in pure NumPy (verifying 27/27 operator-norm errors $\le \varepsilon_{\mathrm{rot}}$), checks consistency against Qiskit's `Operator` reference, validates decision-problem and Hoeffding 4-budget invariants, and confirms exact iso-spacetime-volume conservation across $P$-parallel schedules.

**Lean 4 formalization:** `formal/OpenQuantumFormal/FaultTolerance/ErrorBudgets.lean` (Lean 4 `v4.34.0-rc2`, zero `sorry`, zero custom axioms) mechanically proves over an exact signed rational ordered field `Q` the decision-problem union bound (`decision_union_bound_sound`, including the frozen 3-qubit Grover instance), the 4-budget observable triangle-inequality and confidence separation (`observable_four_budget_sound`), exact $P$-parallel iso-spacetime-volume conservation (`parallel_spacetime_conservation`, `parallel_spacetime_ge_serial`), rotated surface-code patch monotonicity (`rotated_patch_qubits_strict_mono`), and QDK PSSPC `computePatches` bounds (`psspc_compute_overhead_ge_two`, `computePatches 3 = 12`; see [verification receipt](../../assets/generated/formal-primitives/verification.json)). Concrete `gridsynth_rz` compilation, Hoeffding tail constants, and QDK factory searches remain verified numerically rather than in Lean.

## References

```{bibliography}
:filter: docname in docnames
```
