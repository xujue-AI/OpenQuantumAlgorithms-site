---
title: "Detailed-balanced measurements with Gibbs-copy reuse"
description: "Explicit finite diagonal/Pauli instruments, correlated sequential readouts and a complete ideal copy budget."
---

:::{note} Implementation status: finite access specialization

The Gaussian-filtered three-outcome measurement and complete Gibbs-copy
reuse sequence are implemented for a supplied diagonal Hamiltonian and
Hermitian Pauli observables. The retained historical snapshot passed forty-four
focused tests, two gate/history/reset cases, a twelve-case one-spin grid and
copied-source scientific replay. All outcomes are retained, including zero;
no hardware or SDK shots were run. The recorded 1,174 samples are CPU
trajectories of circuit-derived Kraus blocks from that snapshot.

Current source separately sets `qubits_initially_zero=False` during lowering
and passed 48 focused tests, including tiny occupied/coherent-input and
coherent-control operator regressions. No packet, trajectory or notebook
output below was regenerated with that source correction. The two source
identities and their verification scopes are distinguished below.

Spectral angle loading is exhaustive. General-H controlled evolution,
efficient Fourier-LCU access, nonlinear complement synthesis and the paper's
boost refinement remain unimplemented. Actual rotation synthesis, physical
confidence and hardware-resource estimates are excluded.
:::

## Task and method correspondence

Given one independent Gibbs copy per trial, estimate all requested Pauli means
within a common absolute error and simultaneous failure allowance. The same
system continues through several measurement positions before a new copy is
prepared. A conditioned system changes; its readouts are correlated.

Chen and Gilyén's preprint constructs detailed-balanced measurement
instruments so that averaging all outcomes preserves the Gibbs state
{cite:p}`frontier_thermal_observables_2026`. This implementation instantiates
its Section 3.1 instrument for diagonal energies and Pauli words. It does not
implement the general efficient access algorithm or inherit a physical
advantage. The retained citation is version 2; a peer-reviewed successor is
unverified.

System bit q0 is least significant. Pauli-word character i acts on q_i.
The checked one-spin case has $H=0.6Z$, $\beta=1$ and the sequence Z, X, Z.
The two-spin case has diagonal energies $(0.55,-0.15,-0.45,0.05)$,
$\beta=1.25$ and observables YZ, ZZ. Neither X nor Y is assumed to commute
with the Hamiltonian. All cases use weakness $w=1/2$ and
$\sigma=\max(1,\beta)$.

## Explicit spectral access and three-outcome circuit

A Pauli word P maps a basis state x to another basis state $\pi_P(x)$ with
its known Pauli phase. With the real positive filter

$$
g(\nu)=\exp[-(\sigma\nu+\beta/\sigma)^2/8],\qquad
c^2=w\exp[\beta^2/(8\sigma^2)],
$$

the accessed operator is
$A_f|x\rangle=g(E_{\pi_P(x)}-E_x)P|x\rangle$.
Its squared norm is diagonal. The instrument is

$$
K_\pm=\frac c2(I\pm A_f),\qquad
K_0=\sqrt{I-K_+^\dagger K_+-K_-^\dagger K_-}.
$$

The diagonal complement here equals the paper's detailed-balanced geometric
complement. This equality is specific to the diagonal/monomial access model;
it is not a general recipe for omitting the nonlinear complement.

Two environment qubits are F and A. Controlled RY gates first load a reject
amplitude on F=0, and identity/filtered amplitudes on F=1. Actual controlled
Pauli gates act on the filtered branch. RY(π/4), CX and RY(−π/4) implement
controlled H to combine identity and filtered branches. The two measured
environment bits give F=1,A=0 for $+1/w$, F=0,A=0 for zero, and F=1,A=1 for
$-1/w$. F=0,A=1 has zero probability in the ideal construction and is also
mapped to zero. Its circuit-derived block is retained in the numerical
checks and CPU trajectories rather than discarded. The circuit appends no dense channel,
isometry, state-preparation or Hamiltonian matrix.

```{figure} ../../assets/generated/simulation/thermal-observable-reuse-20261118/instrument.svg
:name: thermal-observable-reuse-instrument
:alt: Primitive one-system-qubit X instrument with two environment wires, explicit controlled rotations, CNOTs and controlled-H decomposition.

Original primitive drawing of the checked X instrument. The environment
starts in zero; this component figure excludes the separately counted Gibbs
preparation and measurement/reset schedule. Printed angles are rounded by the
drawer; the retained QASM contains stock-export expressions with the scope
limits below.
```

The independent reference assembles Pauli Kronecker products and entrywise
energy filters, then evaluates the geometric complement through a tiny
Hermitian eigendecomposition. It does not use the generator's loading angles
or gate matrices. All Kraus outcomes and all matrix-unit coherences are tested.

## Why reuse does not assume independent positions

The Gaussian relation $g(-\nu)=e^{\beta\nu/2}g(\nu)$ gives the modular-adjoint
identity $A_f\rho_\beta^{1/2}=\rho_\beta^{1/2}A_f^\dagger$.
The two transition Kraus operators inherit it; the diagonal complement
commutes with the Gibbs state. Completeness then gives
$\sum_a K_a\rho_\beta K_a^\dagger=\rho_\beta$.

The signed measurement effect has Gibbs mean $\operatorname{Tr}(P\rho_\beta)$,
using $c^2g(0)=w$. Therefore every observable position has the correct
unconditioned marginal after the earlier instruments. This does not make the
conditional histories independent. The Z,X,Z check has independent-reference
first/last Z covariance
**0.45189186573855716**, while both Z means equal $-\tanh(0.6)$.

For N independently prepared complete trajectories, average the outcome at
each position using denominator N. Zero outcomes stay in the average and
never trigger retries. The safe ideal copy budget is

$$
N=\left\lceil\frac{2\log(2M/\delta)}{w^2\varepsilon^2}\right\rceil .
$$

Hoeffding applies separately across independent copies, followed by a union
bound over positions. It does not require independence between positions.
At fixed w this has logarithmic-M copy dependence, with a larger constant
than the unimplemented boost refinement. The domain rejects unrepresentable
or over-cap statistical budgets rather than reporting an underflowed zero
failure bound. The mathematical contract is conditional on exact ideal
instruments/copies and independent complete readouts; numerical circuit
agreement is not a synthesis or physical confidence certificate.

## Executed checks and complete accounting

The saved historical checks include primitive versus independent Kraus comparisons,
KMS inner-product identities on all matrix units, complete deferred-history
gate evolutions, and actual averaged reset/density schedules. The deferred
check uses up to eight wires and retains every history. It is a separate
reference check from the measured source stream.

| Retained quantity | Result |
|---|---:|
| Maximum one-spin Kraus entry residual | $1.22\times10^{-15}$ |
| Maximum one-spin Gibbs stationarity residual | $1.55\times10^{-15}$ |
| Maximum full-history probability residual | $2.83\times10^{-15}$ |
| Maximum deferred-gate history residual | $3.33\times10^{-15}$ |
| Maximum complete reset-trial Gibbs residual | $6.28\times10^{-15}$ |

The consistency guard is $10^{-10}$ and does not certify floating-point SDK
arithmetic. Raw complex states, covariance and complete history probabilities
are retained in the [results](../../assets/generated/simulation/thermal-observable-reuse-20261118/results.json).

Each source resets every reserved wire, explicitly loads the Gibbs
purification, discards/resets its reference, then measures and resets both
environment wires after every instrument. The final system remains live;
the reported classical outputs are the environment labels. A new independent
trajectory includes a new full preparation. Classical Boltzmann loading costs
$O(n2^n)$ work, as does spectral angle construction for each observable.
The full sequence therefore costs $O((M+1)n2^n)$ classical work and uses
$O(2^n)$ coefficient workspace before output-circuit/control expansion.

For $\varepsilon=0.25$, $\delta=0.05$ and w=1/2:

| Complete task | Reserved wires / output bits | Instructions per copy | Resets / measurements per copy | Copies | Total source instructions |
|---|---:|---:|---:|---:|---:|
| One-spin Z,X,Z | 4 / 6 | 353 | 11 / 6 | 613 | 216,389 |
| Two-spin YZ,ZZ | 6 / 4 | 1,343 | 12 / 4 | 561 | 753,423 |

Seeded CPU unravelling of all 1,174 complete trajectories retained zero
outcomes, fixed denominators and conditional state updates. Its maximum
reported mean error was below 0.05745. These are classical draws from
circuit-derived Kraus probabilities, not SDK or hardware measurement shots.
The [ledger](../../assets/generated/simulation/thermal-observable-reuse-20261118/resources.json)
includes all preparation, reference/environment resets and readouts. Rotation
occurrence counts are RX/RY/RZ slots before special-angle classification;
they are not a synthesized T cost.

Actual Clifford+T sequences, coherent approximation enclosures, physical
faults/factories/runtime, routing, controller/idle/reset/readout timing and
noise are **excluded**. Separate classical enumeration/compilation/averaging
timing is unmeasured. The surface-code baseline is unchanged.

```{include} ../../fragments/resources/20261125/thermal-observable-copy-reuse-surface.md
```

```{include} ../../fragments/resources/20261125/thermal-observable-copy-reuse-replay-closure.md
```

## Source limits, reproduction and provenance
Source construction permits one to four system spins, one to four observable
positions and at most 100,000 lowered primitives. These bounds are distinct
from dense checks at two system spins and deferred checks at eight total
wires. The three-spin source has 3,137 primitives and eight reserved wires;
its state/channel/sampling checks were unperformed. These retained source
counts are not a revalidation of the current lowering policy at larger widths.

The separate [saved-only companion](../../notebooks/simulation_thermal_observable_reuse_saved.ipynb)
completed three metadata-only code cells after verifier extension `0afcd8a`
was committed. It invokes the fixed verifier for `--packet thermal-observable-reuse`
to authenticate retained bytes and historical source
bindings, then displays saved records. It imports no scientific producer and
does not renew any scientific or hardware result. Current-source supersession
is reported as provenance rather than an old-source execution guard.

The [original notebook download](../../notebooks/history/simulation_thermal_observable_reuse.ipynb)
retains three executed historical code cells. Its exact-source checks bind
the packet and imported historical module; they intentionally refuse a
different current module. Its saved outputs remain reading evidence, not an
executed scientific companion for the corrected source. A corrected scientific
notebook/producer execution has not been supplied.

The five files in the
[historical source snapshot](../../assets/generated/simulation/thermal-observable-reuse-20261118/manifest.json)
are `thermal_observable_reuse.py`, `gibbs.py`, the generator, lock and MIT
license. The recorded copied-source replay used Python 3.12 with that supplied
environment and rejected an existing output directory. Its historical command,
from their common folder, was:

```sh
python -B generate_thermal_observable_reuse.py --output new-reuse-results
```

That replay passed independently of the checkout and reported no borrowed
Git revision. The immutable packet binds historical module SHA256
`1a1639c504837b714f36f2919496be6046d6be0c00bcba5e0622500999b99864`.
Its lowering call omitted the explicit unknown-input setting. Current source,
committed as `6c409c2`, has SHA256
`90e33f8a61f08f61d077cad9b78a727f45655b7bd692be731f10a01a53da46f3`
and explicitly sets `qubits_initially_zero=False`.

The current tests compare full complex operators with nonzero global phases,
occupied/coherent inputs and a five-wire coherent control against an
independent block-matrix reference, without phase alignment. Those tiny
regressions are separate from the historical producer and do not validate
generic larger inputs, regenerate the saved workloads or certify compilation.
The packet's per-file SHA256 identifies its historical source independently
of the base revision.

The retained QASM files were emitted by stock `qasm3.dumps`. This export path
omits program/custom-gate global phase, so those files supply no full-phase
coherently controlled export or original-IEEE floating-value/operator equality
promise. The operator checks concern in-memory circuits, not serialized
round trips. Any export-validation or phase-restoration helper must reject
untested U-gate aliases; the retained rotation-domain checks do not validate
such conversions.

Recorded versions are Python 3.12.14, Qiskit 2.6.2, NumPy 2.5.4 and SciPy
1.18.1 {cite:p}`sim_qiskit_262,sim_scipy_1181`. The circuit and code are original
under the included MIT license; Qiskit is Apache-2.0 and SciPy BSD-3-Clause.
The [provenance](../../assets/generated/simulation/thermal-observable-reuse-20261118/provenance.json)
records the executed CPU source identity, seed and environment.

General-H efficient access/complement synthesis, the boost refinement,
arbitrary-observable implementation, certified end-to-end hardware accuracy
and a reproduced formal proof remain open. This example supplies no quantum
advantage or scalable low-temperature Gibbs-preparation claim.
