---
title: "Phase estimation with partially randomized evolution"
description: "Literal deterministic layers and an unbiased randomized-Taylor tail, with fresh ancilla experiments and complete bounded accounting."
---

## Motivation and intuition

A Hamiltonian can have a few large coefficients and many small ones. Treating
every term deterministically makes each product-formula step long. Sampling
every term instead can increase the number of steps and samples. Partial
randomization keeps selected terms in the deterministic circuit and samples
the remaining tail {cite:p}`partial_qpe_guenther_2026`.

This implementation constructs actual controlled gates. It uses the paper's
randomized-Taylor expansion (RTE), so randomization attenuates the signal without
adding a splitting bias of its own. The deterministic partition still has a
product-formula bias. Its small onsite example is classically easy and makes
no chemistry or quantum-advantage claim.

## Fundamental construction and important variants

Write $H=H_D+H_R$, where $H_R=\lambda_R\sum_j p_jP_j$, signs absorbed into
the Paulis. Our partition sorts the explicit Pauli input by coefficient magnitude.
The symmetric step is

$$S_2(\delta)=D_{\rm reverse}(\delta/2)e^{-i\delta H_R}D_{\rm forward}(\delta/2).$$

For power $s$, replace each tail occurrence by $r$ independent RTE cells with
$\tau=\lambda_R\delta/r$. An even order $k$ has weight

$$w_k={|\tau|^k\over k!}\sqrt{1+{\tau^2\over(k+1)^2}},\qquad \mu=\sum_{k\text{ even}}w_k.$$

After drawing $k+1$ signed terms, a cell applies the chronological Pauli product
and then a rotation of angle $\arctan(\tau/(k+1))$. The $(-1)^{k/2}$ scalar
and any $\pm i$ phase from collapsing Pauli products act on the control flag;
they are retained. The Hadamard signal satisfies

$$B\,\mathbb E[X+iY]=\langle\psi|S_2(\delta)^s|\psi\rangle,\qquad B=\mu^{rs}.$$

We use $r=\max(1,\lceil2\lambda_R^2\delta^2s\rceil)$. The actual integer
rounding and normalization remain in the workload and sample plan.

The displayed negative rotation sign after Equation A21 is inconsistent with
its preceding $I-i\tau P/(k+1)$ algebra and $V(\phi)=e^{-i\phi P}$ definition.
Likewise, the displayed standard-S Hadamard circuit gives the negative imaginary
quadrature. We use positive Taylor angles and S-dagger for $+\operatorname{Im}$,
and independently check the full controlled matrices without fitting away phases.

The two boundary variants are fully randomized RTE ($H_D=0$) and fully
deterministic symmetric evolution ($H_R=0$). The independent finite tests cover
both. The saved matched-parameter plans are planning evidence; their full quantum
sampling runs and physical comparison have not executed.

## Small circuit and independent answer

The default is $H=Z+X/4+Y/8$, with $Z$ deterministic and $X/4+Y/8$ randomized.
These terms do not commute. The guiding state is constructed with an X gate:
$|\psi\rangle=|1\rangle$. It is an approximate ground state, not a free exact
eigenstate oracle. The independent ground energy is $-\sqrt{69/64}$.

![Original complete small circuit](../../assets/generated/partially-randomized-qpe/small-circuit.svg)

The [primitive QASM](../../assets/generated/partially-randomized-qpe/small.qasm)
contains the resets, guiding preparation, deterministic layers, tail rotation,
S-dagger, final Hadamard and readout. A separate
[order-two scalar example](../../assets/generated/partially-randomized-qpe/scalar.qasm)
exposes the relative flag phase.

![Actual sampled energy inference](../../assets/generated/partially-randomized-qpe/energy.svg)

The complete current dataset uses $\delta=1/8$, eight dyadic powers and seeded
independent binary outcomes from the literal bounded state-vector executor.
Every X/Y pair shares one sampled classical word but has two fresh reset and
preparation circuits. The independent reference replays every complete word and
checks its Born means, ground overlap and effective product-formula spectrum.
The [three-pair-per-round diagnostic](../../assets/generated/partially-randomized-qpe/low-shot-reference.json)
retains a failed estimate. It inherits no confidence claim.

## Error, repetitions and end-to-end cost

The finite confidence plan is our conservative sufficient allocation, rather
than the paper's asymptotic constants. It separately includes guiding-state
weight, deterministic splitting, random normalization, sampling error and a
declared complete numerical-mean premise. This simple allocation requires a positive margin
$1/2-2(1-\eta)-\epsilon_{\rm num}$, plus the stated finite work caps. It is
stronger than the paper's broad high-overlap regime; that full inference range
is not implemented here. The accepted demo checks its own guiding-state
promise. The initial phase is restricted to a small unaliased interval. Per-level phase error at most $\pi/6$ ensures the
nearest-branch dyadic recovery remains on the intended branch.

Directed rational intervals enclose the infinite normalization and integer
powers. The rejection sampler has infinite even-order support. An accepted
order above 12 or exhaustion of 256 proposals aborts the whole run; it is never
clipped or silently redrawn. The union-bound refusal allowance is separate
from the statistical failure budget. Default allocation targets energy error
below 0.1 and total failure below 0.05 **under the recorded ideal-sampler,
independent-Bernoulli and numerical-mean premises**. It is not a hardware,
floating-point or PRNG certificate.

For $N_m$ pairs at power $s=2^m$, all $2N_m$ experiments reset $n+1$ wires,
prepare the guiding state with $n$ X gates, apply the complete controlled word,
and read the flag. S-dagger occurs in the imaginary member. Actual per-axis
deterministic rotation costs are 4 primitives for Z, 6 for X and 8 for Y. Both
deterministic layers, Pauli cleanup, and collapsed scalar phases are charged.

The classical ledger includes input/partition/CDF preprocessing, every Poisson
and uniform draw, rejected proposals, Pauli-word scans/products, two source
materializers per pair, all emitted instruction records, mean rescaling and
phase recovery. External I/O latency, bit-level arithmetic/PRNG costs and
measured hardware controller latency are explicit exclusions. CPU simulation
and reference timings are diagnostics, not quantum hardware runtime.

For general support cost $C_P$, deterministic rotation cost $C_D$ and state
preparation $C_{\rm prep}$, the workload has the form

$$\sum_m2N_m\,[C_{\rm prep}+O(n)+2sL_DC_D+srC_P].$$

The paper's output-accuracy scaling separates
$O(L_DC_{\rm gs}^{1/2}\epsilon^{-3/2})$ deterministic evolutions and
$O(\lambda_R^2\epsilon^{-2})$ tail rotations. Partition choice changes both
$\lambda_R$ and the splitting constant; it cannot be optimized from query
counts alone.

![Actual large-source generation](../../assets/generated/partially-randomized-qpe/scaling.svg)

The source envelopes through 128 data wires materialize complete X/Y circuits
at $s=16$ and $\delta=1/(8n)$. Local couplings remain fixed, but absolute
energy resolution is not fixed in that plot. None of those larger states is
simulated. The generator and bounded simulator have separate admission caps.

### Frozen surface-code baseline

The native Clifford+T replacement and physical schedule are pending. A valid
mapping must charge every arbitrary RZ occurrence and its approximation budget,
all resets/readouts, routing, factories and controller steps at the same task
and failure target. The actual source ledger is ready for that mapping; it is
not a T-count or physical-qubit/runtime result. The book's frozen surface-code
assumptions are unchanged. No external chemistry Toffoli estimate or faster
co-design claim transfers to this demonstration.

```{include} ../../fragments/resources/20261125/qpe-randomized-prototype.md
```

## Reproduction, classical simulation and formalization
Use the locked Python3.12 environment and the
[notebook](../../notebooks/partially_randomized_qpe.ipynb). The generator supports
up to128 data wires and250,000 instruction records per materialized circuit;
the literal simulator allows at most4 data wires. The complete sampled-task
and operation caps are checked before simulation. A soft between-pair timer
is not a hard OS deadline; the recorded producer run has a separate supervisor.

```bash
python scripts/generate_partial_random_qpe.py --output-dir /tmp/partial-fresh
python scripts/generate_partial_random_qpe.py --no-sim --n-data 64 --power 16 --output-dir /tmp/partial-large
python scripts/verify_partial_random_qpe_saved.py --bundle assets/generated/partially-randomized-qpe
```

The saved reader checks byte closure, complete retained draws and classical
inference. Without external manifest/archive hash anchors it reports internal
consistency only. With those trusted anchors it also authenticates identity.
It performs no new circuit, reference, kernel or hardware run.

The implementation and figures are original MIT project work. Qiskit 2.6.2,
NumPy 2.5.4 and SciPy 1.18.1 provide the indicated gate/reference/numerical tools.
Matplotlib 3.11.2 draws the original circuit and numerical plots under its PSF-based license
{cite:p}`partial_qpe_qiskit,partial_qpe_numpy,partial_qpe_scipy,partial_qpe_matplotlib`. The manuscript's
supporting archive is credited as a reference, with no upstream experimental
source adopted {cite:p}`partial_qpe_supporting_archive`. No Lean/Rocq proof is
integrated. Real notebook-kernel, package/site and publication checks remain
separate coordinator gates.

```{bibliography}
```
