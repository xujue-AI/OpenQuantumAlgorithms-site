---
title: "Quantum complex exponential least squares"
description: "Explicit fresh Hamiltonian interference circuits, bounded complex fitting and complete source workloads, with separate empirical and conditional confidence labels."
downloads:
  - file: ../../notebooks/qcels.ipynb
    title: "QCELS notebook"
  - file: ../../assets/generated/qcels/download.zip
    title: "Circuits, data and original source"
---

## Motivation and intuition

A trial state can contain several energy eigenstates. Evolving it for time
$t$ produces the correlation $C(t)=\langle\psi|e^{-itH}|\psi\rangle$: a sum
of complex oscillations whose weights are the initial spectral probabilities.
If one weight dominates, fitting one oscillation can locate its energy without
a large coherent phase register. QCELS combines single-ancilla interference
experiments with classical complex least squares {cite:p}`qcels_ding_lin_2023`.

The paper explains a depth versus repetition tradeoff: a larger initial
overlap can permit shorter evolutions, while demanding more accurate
correlation measurements. Oracle evolution time, physical circuit depth and
total fault-tolerant runtime are different quantities. State preparation and
controlled Hamiltonian access must be implemented and counted before making
an application comparison.

:::{note} Executed scope and limitations

This implementation constructs an onsite Pauli Hamiltonian, actual input
preparation, controlled scalar and Pauli rotations, fresh resets and X/Y
readouts. Small full operators and dirty-input reset channels have independent
classical checks. A numerical reproduction of the unfiltered multilevel
procedure and a separately bounded finite-grid variant are supplied.

Samples are classical draws from numerically checked ideal circuit laws,
not QPU shots. The [filtered-QCELS companion](filtered-qcels.md) adds the
Fourier-filtered variant. General interacting access, arbitrary-rotation
synthesis, physical resource estimates and mechanized correspondence remain
separate requirements for this page's circuits. The conditional model relies on explicitly stated
uniform numerical premises; those premises are not formally certified.
:::

## Fundamental algorithm and actual access

For one level, choose $N$ times $t_k=k\tau$, and run $N_s$ fresh experiments
for **each** quadrature. An input circuit $A$ prepares $|\psi\rangle$.
Hadamard, controlled $e^{-it_kH}$ and a final basis change produce ancilla
outcomes $X_{s,k},Y_{s,k}\in\{-1,1\}$. The Y experiment uses $S^\dagger$
before its final Hadamard. Both quadratures share the same actual preparation
and evolution prefix. Their complex mean is

$$Z_k=\frac1{N_s}\sum_s(X_{s,k}+iY_{s,k}),\qquad
\mathbb E Z_k=C(t_k).$$

QCELS minimizes

$$L(r,\lambda)=\frac1N\sum_k|Z_k-r e^{-i\lambda t_k}|^2.
\tag{1}$$

At fixed $\lambda$, the optimal complex amplitude is

$$r(\lambda)=\frac1N\sum_kZ_k e^{+i\lambda t_k},\qquad
\min_rL=\frac1N\sum_k|Z_k|^2-|r(\lambda)|^2.
\tag{2}$$

Thus the classical search maximizes $|r(\lambda)|$. The implementation scans
an endpoint-inclusive mesh and refines every detected local peak, retaining
the best mesh candidate. Its numerical global-search allowance is explicit;
a local optimizer's success flag alone is not a global certificate.

One uniform time grid cannot distinguish energies separated by $2\pi/\tau$.
The multilevel procedure doubles $\tau$, searches the previously narrowed
interval, then centers the next interval at the estimate with half-width
$\pi/(2\tau)$. A coefficient-derived initial spectral enclosure and an
unwrapping margin are necessary; a circular phase error alone is insufficient.

The inspected methods source is the **March 2024 author manuscript v2**,
associated with the 2023 journal article {cite:p}`qcels_author_v2_2024`.
Its printed normalization, signal sign and lower-interval notation conflict
with its defining equations. Equations (1)–(2) above use the negative-evolution
signal and positive demodulation consistently. The implementation makes no
claim that the APS typeset article contains the same transcription issues.

### Supported Hamiltonian and preparation

The concrete family is

$$H_n=bI+\sum_{j=1}^{n}(zZ_j+xX_j),\qquad
|\psi\rangle=|1\rangle^{\otimes n}.$$

Every data wire is prepared by a literal X gate. Write
$\omega=\sqrt{z^2+x^2}$ and $\theta=\operatorname{atan2}(x,z)$.
Chronological target rotations $R_y(-\theta)$, controlled
$R_z(2\omega t)$ and $R_y(\theta)$ implement controlled evolution for each
onsite term. On control zero the frame rotations cancel. The scalar $bI$
requires $P(-bt)$ **on the control**, rather than an ignored global phase.
No matrix exponential, supplied eigenvector or known-eigenphase gate builds
the quantum circuit. Dense exponentials appear only in the independent check.

This commuting family is classically easy and fast-forwardable: evolution time changes rotation angles rather than the number of gates. Its maximum evolution time is a query metric, not measured circuit depth. Its independent energy and
correlation are

$$E_0=b-n\omega,\qquad
C(t)=e^{-ibt}\left(\cos\omega t+i\frac z\omega\sin\omega t\right)^n.$$

The checker compares these formulas with a separately constructed bit-flip
Hamiltonian matrix and the actual circuit. The decoder receives correlation
means, time coordinates and bounds; the reference energy is consulted only
afterward. An exact rational square-root enclosure bounds the ideal overlap
$p_0=[(1+z/\omega)/2]^n$. Wider instances cannot inherit a fixed overlap
promise without examining the preparation.

## Small circuit and empirical performance

The default has one data qubit, $z=1$, $x=0.25$, $b=0.125$ and input $|1\rangle$.

![Original fresh QCELS Y experiment, including actual scalar and onsite evolution](../../assets/generated/qcels/circuit.svg)

The [primitive program](../../assets/generated/qcels/empirical/circuits/l00-k01-Y.qasm)
and its [literal operations](../../assets/generated/qcels/empirical/circuits/l00-k01-Y.json)
include initialization and final readout. The X/Y probabilities, complete
controlled operator and lowered dirty-input reset channel agree with
independent references in the bounded tests. Lowering explicitly disables
the clean-input assumption with `qubits_initially_zero=False`.

The empirical procedure uses $N=16$, $N_s=256$, $\tau_0=0.4$, three doubled
levels and seed 17. It spends 24,576 preparations and 331,776 primitives,
with longest evolution 24. Its observed energy error is about $1.1\times10^{-4}$.
This is one numerical example, not a coverage estimate or a reproduced
Heisenberg-scaling theorem.

![Observed errors from two separately labeled finite procedures](../../assets/generated/qcels/empirical-performance.svg)

```{include} ../../assets/generated/qcels/summary.md
```

## Conditional finite-grid confidence and variants

The second procedure uses $N_s=8192$, six levels and the same seed and circuit
family. Its bound is derived separately from elementary concentration and
peak-separation inequalities, not from the paper's unspecified finite constants.

For coordinate radius $u$, coordinatewise Hoeffding gives the simultaneous
failure bound

$$\delta_{\rm means}\le4NJ\exp(-N_su^2/2).$$

The code evaluates a conservative upper bound using exact rational arithmetic
and a positive truncated series for $e^{N_su^2/2}$. With $u=1/20$, the retained
upper bound is about $0.013714$. This covers independent X/Y shots without
assuming that their joint complex outcomes have magnitude at most two.

Let $\eta_U$ bound the shared-prefix numerical/implementation discrepancy,
and let $g$ include the actual mesh-gap loss plus the stated amplitude-score
evaluation allowance. Define $e\le3u/2+2\eta_U$ and
$\epsilon_j=\kappa/(N\tau_j)$. A sufficient strict separation condition is

$$(3-q)p_{\min}-2-2e-g-\rho_{\rm time}>0,
\qquad q\le\frac{22}{7\kappa}.$$

Here $\rho_{\rm time}$ explicitly charges the difference between rounded
binary time coordinates and $k\tau$. Endpoint-inclusive mesh coverage,
preservation of its best candidate, and exact checks of the successive
floating interval margins accompany this inequality. The unwrapping
condition $3\kappa/N<\pi$ excludes an alternative energy alias.

With $\kappa=6$, the final conditional radius is about **0.029297**. This
procedure spends **1,572,864** preparations and **21,233,664** primitives.
Its actual longest evolution is **192**; $N\tau_J=204.8$ is a design proxy.
The conservative example establishes no circuit-depth improvement over QPE.
Uniform numerical-prefix and amplitude-score premises remain unproved
formally, so this is an **ideal model bound**, not hardware confidence.

The paper's large-overlap analysis uses $p_0>0.71$ and a depth preconstant
related to $\sqrt{1-p_0}$, with a compensating repetition increase. Its
filtered low-overlap variant also requires rough spectral intervals, filter
normalization and relative-overlap promises. The
[filtered-QCELS implementation](filtered-qcels.md) supplies an explicit
normalized Fourier filter, signed-query importance sampling, coefficient
phases and checks against an independent filtered correlation. Its finite
demonstration and conditional resource analysis are separate from this
unfiltered packet. Multiple-energy fitting and
spectral-CDF approaches remain separate families in the
[phase-estimation overview](../qft-qpe.md#important-variants).

## End-to-end resources and width scaling

**The original packet supplies no physical estimate for these arbitrary-rotation circuits; the separate complete-source study below evaluates conditional resource requests and their refusals.**
The [complete materialized ledger](../../assets/generated/qcels/conservative/materialized-resources.json)
counts actual gates, all repetitions, preparations, resets and readouts.
It supplies continuous-rotation counts, rather than synthesized T counts.

For $J$ levels, the number of preparations is $2NN_sJ$; initial resets are
$(n+1)2NN_sJ$ and flag readouts are $2NN_sJ$. Data is discarded and explicitly
reset before the next trial. Oracle construction, target-frame reversal and
controlled scalar phases are included. At the default size, a lowered X
trial contains 13 operations and a Y trial 14. Zero-angle operations remain
in this inspectable source rather than disappearing from its accounting.

Logical space is $n+1$, with no hidden supplied-data oracle. At fixed schedule,
actual source work grows linearly in $n$ per shot. Keeping energy accuracy
and success fixed additionally changes the initial timestep, number of
levels, overlap-dependent allowances and repetitions. The
[seven width rows](../../assets/generated/qcels/scaling.json) record those
parameters and actual generated programs. Their wider inference and physical
execution are explicitly unperformed. Sizes 24 and 32 retain refusal of the
sufficient workload plan; a separately generated one-trial source is not a
replacement full energy result.

Both quadratures are counted in the exact evolution sum
$2N_s\sum_{j,k}|t_{j,k}|$. It differs slightly from the uniform-grid proxy
$N_sN(N-1)\sum_j\tau_j$ because time coordinates are rounded. Recorded host
fitting times are separate from quantum hardware runtime. The empirical and
conditional runs record 249,456 and 593,232 complex exponential terms in their
mesh/local evaluations and final amplitude/loss calculations. Saved replay
recounts the reported optimizer trace; it does not authenticate the past
optimizer call history or reprice classical hardware. Peak logical space
times serial dependency depth is a source proxy, not a routed occupancy
integral.

A hardware validation of the separate conditional surface-code analysis must retain this Hamiltonian, preparation,
scalar accuracy and total failure target, synthesize the **shared** prefix
and include encoders/resets, factory throughput and failures, readout,
controller/fitter latency, routing and idle exposure. The existing
[fault-tolerance baseline](../../appendices/fault-tolerance.md) remains
unchanged. Symbolic $O(d^2(n+1))$ data space plus factories identifies
dependencies but is not a validated physical resource report.

## Reproduction, classical simulation and formalization
```bash
python scripts/generate_qcels.py --output-dir artifacts/qcels-fresh
python scripts/generate_qcels.py --n-data 16 --no-simulation --no-scaling \
  --output-dir artifacts/qcels-n16
python -m pytest -q tests/test_qcels.py
```

Generator and simulation caps are separate. Source supports up to 32 data
wires, 64 time nodes, twelve levels, 20,000 primitives per trial and 200,000
materialized primitives per schedule. The complete-preparation cap is
200 million and maximum evolution time 4096. Dense/state checks stop at four
data wires. The complete payload plus its compressed download is bounded to
32 MiB and 4096 files. These caps are not an efficient general-purpose
simulation claim.

The saved verifier requires independent manifest and archive SHA-256 values
for the exact downloaded packet. It replays its admitted circuits, readout
means, fitting objectives, conditional bounds and complete quantum ledgers
without new sampling or native synthesis:

```bash
python scripts/verify_qcels_saved.py --bundle assets/generated/qcels \
  --manifest-sha256 MANIFEST_SHA256 --archive-sha256 ARCHIVE_SHA256
```

This saved-data check is distinct from notebook execution, an experiment
on a quantum device, or a formal correctness proof.

The [notebook](../../notebooks/qcels.ipynb) has optional small kernel controls;
static readers need no Python server. Hosted interactive execution and actual
Jupyter-kernel publication checks remain separate from staged cell smoke
checks. Code, circuits and figures are original MIT work. Qiskit **2.6.2**,
NumPy **2.5.4**, SciPy **1.18.1** and Matplotlib **3.11.2** are credited at their
locked versions. The paper's [QCELS repository](https://github.com/zhiyanding/QCELS)
is a methodological reference; its immutable revision and license are not
adopted here. No Lean proof or Python-to-proof correspondence has been
reproduced. Source-level bounds, numerical circuit checks and full algorithm
correctness remain distinct claims.

```{include} ../../fragments/resources/20261125/qpe-local-qcels.md
```

## References

```{bibliography}
```
