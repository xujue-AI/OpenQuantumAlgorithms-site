---
title: "Approximate Fourier arithmetic"
description: "Actual small-angle deletion, complete modular-arithmetic trials, and explicit coherent-error and workspace checks."
downloads:
  - file: ../../notebooks/shor_approximate.ipynb
    title: "Approximate-arithmetic notebook"
  - file: ../../assets/generated/shor/approximate-arithmetic/README.md
    title: "Sources and reproduction record"
---

## Motivation and intuition

Fourier addition encodes carries as phases rather than Boolean carry bits. The
smallest rotations become numerous as the register grows. Omitting sufficiently
small rotations can reduce the quantum circuit, but the relevant accuracy is
that of the **complete modular exponentiation**, including its inverse work,
not the appearance of one phase histogram {cite:p}`shor_draper_2000,shor_beauregard_2003`.

This original companion starts from the unchanged [exact-angle constructor](../shor.md#fundamental-algorithm-and-real-arithmetic).
It opens every arithmetic definition, removes selected P/controlled-P gates,
and keeps every other instruction and the coherent global phase. It constructs
no arithmetic table or dense unitary oracle. The full trials still contain
modular subtraction/restoration, borrow cleanup, controlled multiplication and
inverse multiplication.

:::{note} Implemented scope

The controlled-addition primitive and four complete $N=15,a=2,t=4$ examples
have executed bounded numerical checks. Their outputs retain all work-register
branches. Six size rows materialize complete prepared/measured circuits; those
larger rows are not full-state simulations. A separate complete fourteen-wire
fixed trial now has actual Clifford+T synthesis and conditional physical
accounting below. Full mechanized correspondence remains separate work.
The original Shor/ripple resource records and surface-code baseline are unchanged.
:::

## Fundamental approximation and complexity

The policy retains a phase at the threshold $2\pi/2^b$ and considers smaller
phases for omission. Negative phases and phases near a multiple of $2\pi$ are
handled by an exact rational distance enclosure. RZ is not treated as a
$2\pi$-periodic P gate: its global sign can matter under a later control.
Every omitted occurrence is charged, including phases in inverse arithmetic.

For a P gate, with any number of controls, replacing it by identity has
operator error

$$\|P(\theta)-I\|=|e^{i\theta}-1|
\leq \min_{k\in\mathbb Z}|\theta-2k\pi|.$$

The implementation converts each stored numerical angle exactly to a rational
number and encloses $\pi$. If $d_j$ bounds the distance for the $j$th omitted
gate, a telescoping product gives

$$\|U_b-U\|\leq B=\sum_jd_j.$$

Consequently a complete measurement distribution changes in total variation
by at most $\min(1,B)$. If the exact work registers end at zero, the probability
of nonzero work after the approximate circuit is at most $\min(1,B^2)$.
These are gate-model statements; SDK numerical evaluation, synthesis,
initialization/readout faults and stochastic physical faults are distinct.
The artifact also encloses the original stored angles versus their declared
exact dyadic-$\pi$ values and adds that parameter error when referring to the
ideal Fourier arithmetic. Tests check the $\pi$ enclosure independently with
Machin's formula and rational alternating series; no machine-checked theorem
for the complete algorithm is claimed.

The uniform cutoff reduces a QFT's controlled-phase count from $O(n^2)$ to
$O(n\min(n,b))$. The phase-level modular-exponentiation workload is therefore
$O(tn^2\min(n,b)+t\min(t,b))$, including its inverse arithmetic and final QFT.
The present **classical materializer still expands the original source** in
$O(tn^3+t^2)$ work before filtering it. Source construction and quantum gate
counts must not be confused. Lowered CX and rotation counts are measured
separately; synthesis can alter the physical conclusion.

## Important variant: a complete omission budget

A uniform cutoff alone can produce a large $B$. The budgeted policy processes
the actual source order and retains a candidate whenever omitting it would
exceed a supplied total allowance. It can therefore omit fewer gates than the
uniform policy at the same $b$. A small allowance may legitimately retain every
phase at these small widths.

For a batch of at most $K$ complete trials, an arithmetic allowance
$\epsilon_{\rm arith}$ can be allocated as
$\epsilon_{\rm arith}/K$ per trial. Actual synthesis needs its own allowance,
also accumulated over every retained rotation and trial. A high ideal factor
probability does not absorb arithmetic or synthesis error.

## Small circuit and complete-trial checks

The figure is an actual five-wire **controlled addition modulo 16** primitive,
with one phase omitted under a 0.45 omission allowance. It illustrates the
rotation policy, not the full modulo-$N$ add/subtract/borrow construction.
The full trial exports below contain that additional arithmetic.

![Actual controlled Fourier-addition gates, with one omitted phase.](../../assets/generated/shor/approximate-arithmetic/small-fourier-addition.svg)

Independent checks compare all 32 basis branches with classical controlled
addition and compare the full complex operator without fitting away a phase.
The full order-finding checks use independent FFTs of classical modular-power
residue amplitudes and the actual continued-fraction/period/gcd rule.

```python
from openquantum.shor_approximate import simulate_approximate_order_finding

result = simulate_approximate_order_finding(
    15, 2, 4, precision_bits=4, omission_budget=0.5
)
```

![Unconditional phase probabilities and separately retained workspace leakage.](../../assets/generated/shor/approximate-arithmetic/probabilities-and-leakage.svg)

| Fixed N15/t4 policy | Omitted phases | Work-register leakage | Total variation from exact phase law | Ideal factor probability |
|---|---:|---:|---:|---:|
| Exact limit, b=5 | 0 | below $10^{-12}$ | below $10^{-12}$ | 0.5 |
| Uniform b=4 | 108 | 0.25105 | $2.45\times10^{-5}$ | 0.4999755 |
| Uniform b=3 | 357 | 0.42516 | 0.003193 | 0.4968069 |
| Budgeted b=4, B≤0.5 | 2 | 0.0096074 | below $10^{-12}$ | 0.5 |

The nearly correct b=4 phase histogram hides substantial garbage. Its raw
omission sum is about 21.21, so its universal bound is trivial. It is not an
accurate coherent replacement merely because the fixed-input factoring rate
remains near one half. Nothing is postselected on clean work registers.

All four numerical laws require eight ideal independent complete trials for
the stated 0.005 sampling-failure target. This is a fixed-base numerical
sampling calculation, not a combined arithmetic/synthesis/physical confidence
certificate. The [raw checks](../../assets/generated/shor/approximate-arithmetic/small-checks.json)
retain full probabilities, leakage, bounds and exclusions.

## End-to-end source accounting and size scaling

Each exported trial resets **every quantum wire**, applies the actual input-$1$
and exponent preparation, runs all controlled modular powers and inverse work,
performs the final inverse QFT, and measures every exponent bit. Space remains
$t+2n+2$ quantum wires plus $t$ classical readout bits. Reset and readout count
per trial are respectively $t+2n+2$ and $t$.

The [six materialized rows](../../assets/generated/shor/approximate-arithmetic/logical-scaling.json)
hold $t=2n$ and base 2 for N15, N21 and N35. Their uniform rows show actual gate
reductions with explicitly loose error bounds. The matched strict rows hold a
whole-batch omission allowance 0.005 and prior cap $K=64$; they retain all phases
at these widths. These rows do not establish a physical improvement. Different
orders and identity multiplier constants still affect the instance costs.

| Integer/phase bits | Strict-budget lowered instructions per prepared/measured trial | Exact-reference trials |
|---|---:|---:|
| 4 / 8 (N15) | 8,815 | 8 |
| 5 / 10 (N21) | 75,574 | 14 |
| 6 / 12 (N35) | 144,070 | 14 |

The machine ledger also records conditional repetition counts using the full
omission/parameter bound and an **explicitly uncertified $10^{-10}$ numerical
allowance for its finite-Fourier reference probability**. Generation-only
rows are marked `not_run` for full-state simulation. These assumptions are
visible rather than silently treating reference repeats as validated repeats
of an approximate wide circuit.

Compilation and classical constant construction, continued fractions,
modular-period checks and gcd latency remain separate classical work. Native
synthesis, routing, factory provisioning, controller and physical-fault
accounting must use the complete reset/readout source. The older static PSSPC
reports are not transferred to these new instruments. Actual gate reductions
are not T-count reductions or physical spacetime measurements.

## Complete fixed-trial physical estimate

The [new resource packet](../../assets/generated/shor/approximate-physical/physical-resources.json)
prices the same $N=15,a=2,t=4$ task as **eight complete trials**. Each trial
resets fourteen wires and reads every phase bit. At the strict omission
allowance $0.005/64$, no phase is omitted; this row demonstrates complete
accounting and does not demonstrate an approximation saving.

The axis-specific compiler generates actual Ross–Selinger Clifford+T words
{cite:p}`resource_ross_selinger_2014,resource_qiskit_262,resource_rsgridsynth_022`.
It synthesizes RZ directly and uses exact Clifford conjugations for RX/RY.
It retains each native overall phase and checks the complete $2\times2$
matrix without fitting away a phase. The actual full trial contains **712,217
primitive instructions**, including **257,765 T/T-dagger gates**, 14 resets
and 4 readouts. Its 4,394 source rotation occurrences share 30 numerical
targets. Their summed guarded numerical operator-error estimate is
$8.48\times10^{-7}$, below the unchanged per-trial $10^{-5}$ allocation.
This floating-matrix guard is not an interval or formal synthesis theorem.

The [classical decoder](../../assets/generated/shor/approximate-physical/classical-recovery.json)
implements the actual continued fractions, binary modular powers and Euclid
gcds. It checks all sixteen possible bitstrings, including periods that yield
no factor, and verifies each returned factor by division and multiplication.
The batch decoder processes all eight outcomes and retains the first valid
witness. A padded 1,024 controller slots per trial plus 32 whole-task startup
and final-output slots cost **82.24 ms**. This is a declared 16-bit word-ALU
scenario: multiply/divmod/remainder each take one 10 μs controller slot. It
is not measured processor timing; processor area and power remain excluded.

The serialized surface-code instrument scenario holds physical error rate
$10^{-4}$, 100 ns physical gates, 500 ns measurements, 1 μs code cycles and
10 μs controller reaction time. One fixed machine serves the complete batch.
It reserves all source/workspace patches, reset/readout and idle exposure,
Clifford frames, protected CNOT transport, T injection and bounded factory
retries. The original whole-task physical allowance 0.005 is split into
0.0025 faults and 0.0025 factory exhaustion. The whole batch consumes 2,062,120
T states; five pipeline attempts per state give an exhaustion union bound
$2.063\times10^{-4}$.

| Retained common machine | Peak physical qubits | Capped serial runtime for all eight trials |
|---|---:|---:|
| Data distance 15, smaller factory configuration | 177,355 | 5.812 hours |
| Data distance 15, intermediate factory configuration | 256,379 | 5.726 hours |
| Data distance 15, faster factory configuration | 261,318 | 5.640 hours |

These are conditional model outputs from the four exact retained factory
calibrations. The search does not cover all possible factories or parallel
schedules. No fresh native QDK search or wide compiled quantum simulation ran.
Offline source construction and synthesis latency, certified factory/data
layout, measured decoder/controller throughput and full source-to-proof
correspondence remain excluded. The ideal-reference sampling failure is
$1/256$ for eight independent trials, but arithmetic, numerical synthesis and
physical assumptions retain their separate scope; no audited combined
hardware factoring-confidence certificate is claimed. The frozen
Grover/PSSPC baseline is not transferred to this new instrument model.

The [retained prepared-source QPY](../../assets/generated/shor/approximate-physical/prepared-source.qpy.gz),
[phase-preserving routed QASM](../../assets/generated/shor/approximate-physical-phase/routed-source-phase-preserved.qasm),
[actual phase-preserving Clifford+T QASM](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/shor/approximate-physical-phase/routed-clifford-t-phase-preserved.qasm),
[compressed full-phase QPY](../../assets/generated/shor/approximate-physical/routed-clifford-t.qpy.gz)
and [dependency-complete source archive](../../assets/generated/shor/approximate-physical-phase/sources.zip)
are bound by the [original artifact manifest](../../assets/generated/shor/approximate-physical/manifest.json)
and the [phase-companion manifest](../../assets/generated/shor/approximate-physical-phase/manifest.json).
The companions add the exact retained scalar as an explicit `gphase`, preserving
the old literal gate/reset/readout body byte-for-byte. The original QPY,
resource reports and native-export hashes remain unchanged. The phase-zero
prepared source contains native custom gate definitions; its raw QASM has a
separate scope from these two flat literal export checks.

The [saved-only verification record](../../assets/generated/shor/approximate-physical-phase/phase-transport.json)
checks immutable hashes, full-phase QPY identity, the actual source and
deterministic routing, and reproduces the complete physical estimate without
native synthesis or a wide quantum matrix. Tiny independent literal checks
compare full complex matrices and controlled signs without phase fitting.
They do not turn a complete reset/readout instrument into a unitary controlled
oracle or establish a wide-circuit formal theorem.
Run `python scripts/estimate_shor_approximate.py --output-dir artifacts/shor-physical-fresh`
in the locked environment for fresh synthesis, or
`python scripts/verify_shor_approximate_physical_saved.py` for saved-only
reconstruction and costing. Future prepared-source QASM uses occupied-wire-safe
literal lowering with a separate export signature/count while retaining the
original source QPY and estimator input. Native synthesis exposes no seed, so recheck
newly generated words and estimates rather than requiring byte-identical
regeneration.

## Classical simulation, formalization and reproducibility

The deterministic CPU simulator has a separate cap of 14 quantum wires and
150 million gate-amplitude applications. Source expansion permits at most
250,000 phase-level instructions and 50,000 omission records; inherited input
and lowered-circuit limits also apply. These caps are not promises to simulate
a wider export.

The numerical gate/input/operator checks and the analytic argument are distinct
evidence. No Lean/Rocq proof is reproduced for this approximation. Available
Shor formalization references retain their [separate scopes](../shor.md#available-external-formalization).

Original MIT code uses the pinned **Qiskit 2.6.2**, **NumPy 2.5.4** and
**Matplotlib 3.11.2** environment. The [source and environment record](../../assets/generated/shor/approximate-arithmetic/README.md)
provides hashes, exports, exact versions and the source dirtiness at generation.
The source commit alone is insufficient when the recorded new sources were
uncommitted; their actual byte hashes and copied source are retained.

```sh
python scripts/generate_shor_approximate.py --output-dir artifacts/shor-approximate-fresh
pytest -q tests/test_shor_approximate.py
```

Use a fresh output directory. `--no-sim` and `--no-scaling` disable the two
different workloads separately; skipped work remains marked unexecuted.
The [trial ledger](../../assets/generated/shor/approximate-arithmetic/trial-ledgers.json)
and [manifest](../../assets/generated/shor/approximate-arithmetic/manifest.json)
bind the complete circuits and every generated file.

## References

```{bibliography}
```
