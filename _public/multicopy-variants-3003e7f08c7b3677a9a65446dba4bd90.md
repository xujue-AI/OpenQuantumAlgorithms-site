---
title: "Noncommuting, hedge and forward-only multi-copy ITE"
description: "Constructed input copies, literal Pauli access, correlated hedge circuits, explicit forward frames and complete bounded readout accounting."
downloads:
  - file: ../../notebooks/multicopy_variants.ipynb
    title: "Editable multi-copy variants notebook"
  - file: ../../assets/generated/multicopy-variants/packet.zip
    title: "Frozen V6 source, circuits and bounded evidence"
  - file: ../../assets/generated/multicopy-variants/manifest.json
    title: "Frozen V6 identity manifest"
---

## Motivation and intuition

A multi-copy circuit can cool one register while heating its partners without
postselection. Its finite output is generally mixed. The tree uses many
independently prepared copies; the hedge reuses a smaller collection through
overlapping pair gates. This page implements both schedules with noncommuting
Pauli Hamiltonians and a separate forward-only access contract
{cite:p}`multicopy_broader_schwartzman2026`.

The implementation, diagrams and demonstrations are original MIT project work.
The primary manuscript's hedge schedule and phase-padding rule are followed
explicitly. This extends the separate commuting-tree endpoint; it does not
change that endpoint's retained source or evidence.

:::{note} Evidence scope
The contribution supplies literal small circuits, independently checked joint
states, complete reset and readout instruments, actual CPU Born-law samples,
and separately materialized larger sources. Continuous-angle Clifford+T
synthesis, physical fault-tolerant mapping, actual Jupyter kernel execution and
publication are separate gates. A finite hedge demonstration supplies empirical
performance; it does not establish a convergence theorem.
:::

## Fundamental algorithm and constructed inputs

For a supplied preparation circuit $A$, the input is
$A|0^n\rangle=|\psi_0\rangle$. The target is the normalized pure-state ITE
output

$$\rho_\beta=\frac{e^{-\beta H}|\psi_0\rangle\langle\psi_0|e^{-\beta H}}
{\langle\psi_0|e^{-2\beta H}|\psi_0\rangle},\qquad\beta\ge0.$$

Every copy is prepared separately by the supplied H, Pauli, RY, RZ and CX
instructions. The interface accepts a constructed, bounded gate sequence;
it supplies neither unknown-state cloning nor an arbitrary amplitude loader.
The scalable example has actual RY/RZ input gates and a CX chain, which gives
an entangled two-spin input. No preparation inverse is required by these
deterministic schedules.

The access table contains signed Pauli words
$H=\sum_j a_jP_j$. The first character of a word names data wire zero.
X/Y basis changes, a parity compute, RZ and parity uncompute implement every
Pauli exponential. Identity terms retain their scalar phase. Thus no dense
unitary instruction or power oracle replaces Hamiltonian access.

For $\epsilon=\beta/L$, the implemented positive-time word is

$$R=\left[\prod_{j\text{ in chronological input order}}
e^{-i(\epsilon/r)a_jP_j}\right]^r.$$

This is a first-order product formula. A negative access uses the exact
reversed inverse of that word. It does not independently approximate a
different negative-time evolution.

Write $P=e^{i\pi S/4}$, where $S$ swaps the entire two data registers. The
compiled pair is

$$U_R=P(R\otimes R^\dagger)P^\dagger.$$

Our matrices use the first register as the least significant data register;
the tensor expression above labels registers mathematically. Chronologically,
the circuit applies $P^\dagger$, one $R$ on the first register, its inverse on
the second, and then $P$. Each whole-register SWAP exponential is constructed
with a clean flag, two controlled-SWAP passes and its flag rotation. The flag
returns to zero for arbitrary data inputs. Replacing a whole-register
exponential by separate local SWAP exponentials changes the operation.

## Important variants

### Disjoint tree

At each level the tree pairs outputs of identical disjoint subtrees. It uses
$C=2^L$ input copies and $G=2^L-1$ pair gates. The exact reduced recurrence
for the compiled word is

$$a=R\rho R^\dagger,\quad b=R^\dagger\rho R,\qquad
\rho'=(a+b)/2-i(ab-ba)/2.$$

This preserves mixed reduced states. It is an independent reference for the
tree, not a replacement for the physical preparation or history registers.
The source paper's tree theorem remains an asymptotic statement with a
specified trajectory-dependent coefficient and remainder. We do not turn its
leading term into a universal finite-$L$ certificate.

### Correlated hedge

The hedge uses $C=2L$ copies. In one-based paper notation define
$v_k^p=(k,\ldots,p,2L-p+1,\ldots,2L-k+1)$ and pair consecutive elements.
Block $p$ runs the parallel layers with
$k=p,p-1,\ldots,1,2,\ldots,p$. Blocks run in order $p=1,\ldots,L$.
There are $D=L^2$ parallel pair layers and

$$G=\sum_{p=1}^{L}p^2=\frac{L(L+1)(2L+1)}6.$$

For $L=2$, the zero-based chronology is $(0,3)$; $(1,2)$;
$(0,1)$ and $(2,3)$ in parallel; then $(1,2)$. The ideal bookkeeping labels
end at $(-2,-1,1,2)$. These labels do not assert that the actual intermediate
copies are independent or exactly equal. The implementation retains the full
joint state and compares it with an independent full-joint pair calculation.
It never applies the tree recurrence to overlapping hedge histories.

The paper leaves analytical hedge convergence open. The retained small studies
include a large-step failure, and the performance collection compares tree and
hedge only at the same target state and requested output accuracy.

![Original chronological hedge schedule](../../assets/generated/multicopy-variants/hedge-schedule.svg)

### Forward-only access and its output frame

The forward pair uses **the same** $R$ twice on the first register:

$$V_R=P(R^2\otimes I)P^\dagger=(R\otimes R)U_R.$$

The identity holds for any unitary $R$. Compiling a fresh approximation at
$2\epsilon$ need not produce $R^2$, and is a retained negative test.
Within every parallel hedge layer, each idle copy also receives one $R$.
That padding keeps the copies in the same compiled real-time frame. It is
included in the source and resource ledger. Omitting it is another retained
failure. The tree's subsequently paired active branches already have equal
frames; its discarded branches need no padding.

The retained state satisfies

$$\rho_V=R^d\rho_U(R^\dagger)^d,\qquad
d=L\ \text{for the tree},\quad d=L^2\ \text{for the hedge}.$$

The forward-only state output therefore includes its declared frame. A raw
generic Pauli observable is not automatically the unrotated answer. An
unrotated observable would require its separately constructed transformation
$O_V=R^dO(R^\dagger)^d$ and measurement cost, which this endpoint does not
silently assign zero work.

For ideal exact $R=e^{-i\epsilon H}$, that frame preserves H-energy and
ground-state population. A finite noncommuting product formula need not
commute with $H$. The actual raw energy of the compiled forward circuit is
measured and reported; its drift is retained rather than labeled exact
invariance. State errors use the declared ideal forward frame
$e^{-id\epsilon H}\rho_\beta e^{id\epsilon H}$.

## Small circuits and independent performance checks

The principal local family is the open chain

$$H_n=\sum_q Z_q+\frac25\sum_qX_q+\frac15\sum_qZ_qZ_{q+1}.$$

It has noncommuting terms. Its input uses RY(0.8), RZ(0.3) on each spin and
an actual nearest-neighbor CX chain. These binary64 angles are supplied input
parameters. The one- and two-spin studies run all four tree/hedge and
forward/backward-access combinations. Small clean pair operators are checked
on every data basis column, without a fitted global phase, against independent
Pauli matrices and matrix exponentials. Full primitive joint states, discarded
history channels and measured Pauli laws have independent references.

![Actual small forward pair with explicit preparation and Pauli access](../../assets/generated/multicopy-variants/small-circuit.svg)

This light figure is the one-spin, one-layer, $\beta=1/2$, $r=1$ forward pair
with RY(0.8)/RZ(0.3) input gates. Its [configuration and primitive-state check](../../assets/generated/multicopy-variants/small-circuit-record.json)
and [literal QASM](../../assets/generated/multicopy-variants/small-circuit.qasm)
are provided separately. The principal experiments below use two layers and
$r=8$; they are distinct captured sources.

The [complete study](../../assets/generated/multicopy-variants/study.json)
retains all observed outcomes. Each energy term gets fresh complete trials,
including initial resets, every copy preparation, the whole schedule, its
readout basis, all measured bits and final resets. CPU probabilities are
evaluated once per source class and sampled from that Born law; this does not
discount any of the logical experiments. These are CPU observations, not
device shots or separate gate-stream executions for every sampled bit.

The one-spin $H=Z$, $|+\rangle$, four-copy comparison retains the original
problem and normalized ITE target. Additional accuracy rows use the same
$\beta$, Hamiltonian, input and access precision. The matched-accuracy record
retains a failed threshold instead of declaring every schedule successful.
It lists both the unitary body and the complete retained-state instrument,
including initial and final discard resets. Those reset counts are included
when selecting a source cost at a matched state-output accuracy.
An eigenstate input with zero ground overlap remains a negative case: a
ground-state promise cannot be created by cooling absent support.

![Finite trace-distance and copy diagnostic](../../assets/generated/multicopy-variants/accuracy-copies.svg)

## End-to-end source and size accounting

With the parallel flag pool, peak space is $n2^L+2^{L-1}$ for the tree and
$2Ln+L$ for the hedge. Each pair uses two whole-register SWAP exponentials,
$4n$ controlled SWAPs, eight encoding H gates, two encoding RZ gates and two
compiled epsilon words. The supplied exact input gate sequence runs $C$ times.
Histories remain present until the final specified discard.

The backward-access source has $G$ positive and $G$ inverse epsilon words.
The forward tree has $2G$ positive words. The padded forward hedge has
$CD=2L^3$ positive words, including its idle-copy padding. Thus the smaller
hedge width does not make its forward padding free.

For the local family, an epsilon word has $r(7n-3)$ source gates and the input
has $3n-1$ gates per copy. At fixed $L,\beta,r$, this gives linear source
growth with system size. These are logical source counts, with continuous
rotations, not T-synthesis or physical runtime claims.

The unitary product-formula bound is

$$\eta_R\le\frac{\epsilon^2}{r}
\sum_{j<k:\,P_jP_k=-P_kP_j}|a_ja_k|.$$

For the local family the coefficient sum is $(14n-4)/25$. A hybrid argument
bounds the compiled U-schedule state distance by $2G\eta_R$; comparison with
the ideal forward frame additionally charges $d\eta_R$. These bounds refer
to exact real-angle product-formula gates. Floating-point angle discrepancy,
finite rotation synthesis and physical faults remain separate allocations.
At fixed access-error allocation, $r$ grows as $O(n)$ for this family, so
the corresponding gate-source cost can grow as $O(n^2)$. The
[size collection](../../assets/generated/multicopy-variants/source-scaling.json)
separates fixed-step and fixed-access-error rows and records any source-cap
refusal. Generated large rows allocate no simulator state.

For energy $H=\sum_j a_jP_j$, $M$ shots per nonidentity term and independent
$\pm1$ outcomes give the conditional sampling radius

$$a_s=\left(\sum_j|a_j|\right)
\sqrt{\frac{2\log(2m/\delta_s)}{M}}.$$

All $mM$ complete trials and $CmM$ copy preparations are charged. The radius
controls sampling around the actual circuit energy under its ideal independent
experiment model. Algorithm bias, frame drift, numerical realization and
physical failure are additional terms. Ground-state quality further depends
on initial overlap, gap, Hamiltonian norm and imaginary time; those quantities
are reported for the small examples rather than held implicit.

The [complete uniform energy-workload plans](../../assets/generated/multicopy-variants/sampling-workload-scaling.json)
count the actual generated source, all readout basis gates, resets, measured
bits, positive/inverse access words and preparations, then multiply by the
planned repetitions. A rational upper bound on the logarithm makes the
Hoeffding shot allocation conservative. These large repetition counts are
plans, not executed observations or physical estimates.

The planner compiles the body. Its readout/reset increments are counted
compositionally and checked against the complete per-class source and
primitive quotas before body construction; large complete class circuits
are not claimed as materialized by this planner. The small tests compare
those counters with the actual complete readout circuits.

For this separate-term measurement baseline, $m=\Theta(n)$ and the measured
coefficient one-norm is $\lambda=(8n-1)/5$. At fixed $\beta,L,r$, fixed
absolute H-energy sampling error and fixed sampling failure, the plan has
$M=O(n^2\log n)$ shots per term, $O(n^3\log n)$ fresh preparations and
$O(n^4\log n)$ primitive work. With $r=O(n)$ to maintain the stated access
**state trace-distance access** allocation, the primitive plan grows as
$O(n^5\log n)$. This is the metric of the `fixed_access_error` rows. Using
the $2\|H\|D$ conversion for fixed **absolute H-energy access error** gives
a conservative sufficient allocation $r=O(n^2)$ and a conditional
$O(n^6\log n)$ primitive plan. This allocation is not a necessity or lower
bound. The separate `fixed_energy_access_error` rows
apply that conversion and retain all source-step or size refusals. Fixed error in
energy per spin instead gives $M=O(\log n)$, with corresponding primitive
plans $O(n^2\log n)$ or $O(n^3\log n)$. These are conditional algebraic
extrapolations of the declared logical baseline; the materialized rows have
the source limits above, and no measurement grouping is silently assumed.

Those sampling and access allocations alone do not keep the complete target
error fixed as $n$ grows. H-energy bias obeys
$|\operatorname{Tr}(H(\rho-\sigma))|\le2\|H\|D(\rho,\sigma)$; algorithm state
error, forward-frame drift, imaginary time, input overlap and physical faults
therefore still need allocation at the requested total energy accuracy.

Classical work includes loading the full Pauli and preparation tables,
constructing all source instructions, scheduling copies and flags, computing
the readout histograms and weighted energy, and performing the bounded
reference calculations. External delivery and calibrated controller latency
are unmeasured. Source depth uses unrestricted connectivity. Rotation
synthesis, routing, factory supply, code distance, idle exposure and physical
reset/readout timing must still be mapped under the unchanged surface-code
baseline before a physical comparison is claimed.

```{include} ../../fragments/resources/20261125/mcite-original-procedure-fidelity.md
```

```{include} ../../fragments/resources/20261125/multicopy-variants-surface.md
```

## Reproduction, simulation and formal availability
The [editable notebook](../../notebooks/multicopy_variants.ipynb) executes a
small circuit and sampled readout study. Its outputs start empty; optional
widgets require a Python kernel and stay within the one-spin simulation cap.
The immutable packet includes the original code, tests, exact source tapes,
all observation records, figures and environment lock. A stdlib saved reader
checks those retained artifacts and source ledgers; it does not rerun a quantum
circuit or establish a formal theorem.

Large instruction/value streams use deterministic gzip with both served and
decoded byte counts and SHA256 pins. Every original instruction and outcome
is retained. The reader resolves those compressed sources directly, avoiding
large duplicate payloads in the static website.

For a standalone extracted packet, keep the original downloaded `packet.zip`
beside its extracted `manifest.json`. The source lives in `code/`; from that
directory its saved tests can use `MCITE_VARIANTS_PACKET=..`. The notebook
discovers the parent study, while `OPENQUANTUM_PACKET_ROOT` supplies an explicit
alternative. The full website code bundle uses its shipped assets directory.

Source materialization is capped separately at 128 wires, 100,000 source
instructions and 500,000 primitives. Primitive expansion is checked before
transpilation. Statevector verification stops at 12 total wires; full density
reset-channel checks stop at eight; independent data matrices stop at three
spins and independent joint-system vectors at eight data wires. The input
gate and Pauli-table sizes have their own admission limits. These finite
limits are part of the reproducible implementation.

No MCITE-specific Lean or Rocq proof is adopted or reproduced. The primary
tree theorem, the heuristic hedge, numerical implementation checks and
source hashes have distinct scopes. Qiskit 2.6.2 supplies standard circuit
gates, logical decomposition and CPU simulation under Apache-2.0. NumPy
2.5.4 supplies arrays and seeded sampling; SciPy 1.18.1 supplies independent
matrix exponentials; Matplotlib 3.11.2 draws the original figures. Their
licenses remain separate from this project's MIT code
{cite:p}`multicopy_broader_qiskit,multicopy_broader_numpy,multicopy_broader_scipy,multicopy_broader_matplotlib`.

```bash
PYTHONPATH=src python -B scripts/generate_multicopy_variants.py --output /tmp/mcite-fresh
pytest tests/test_multicopy_variants.py tests/test_multicopy_variants_experiments.py
python -I -S -B scripts/verify_multicopy_variants_saved.py --bundle /tmp/mcite-fresh
```

```{bibliography}
```
