---
title: "General Pauli filtered-jump correction"
description: "An explicit time-LCU correction, finite weak channel and complete known-input instrument, with general Gibbs accuracy still open."
---

:::{note} Implementation status: bounded general-input components

The source accepts noncommuting real Pauli Hamiltonians and constructs the
coherent correction from actual weighted-decay access. It emits a complete
finite known-input weak-channel/correction instrument, including every reset,
correction herald and final data readout. Small checks compare actual
primitive columns with an independently assembled matrix reference.

This is an original finite digital implementation route within
*Efficient quantum thermal simulation* {cite:p}`frontier_thermal_chen_2025`.
It does not implement that paper's compressed near-linear simulator. Uniform
filter/Gibbs error, a general mixing bound, numerical-angle certification,
Clifford+T synthesis and physical costs remain **open**. In particular, the
success-conditioned finite output below is not a certified Gibbs state.
:::

:::{note} Historical packet and current lowering policy

The saved packet below preserves the corrected historical source from
`e8dd0b17`, recorded at producer commit `f83d7188`. Its data, notebook and
source snapshot are unchanged. A later source policy correction in
`6c409c2` explicitly sets `qubits_initially_zero=False`; separate full
complex-Operator checks compare raw and lowered six-wire one-system C
circuits, occupied/coherent inputs and seven-wire controlled reuse without
global-phase alignment. Those tests are new evidence for their fixed
fixtures, rather than a reclassification of this historical packet or
uniform validation of larger controls. They do not establish phase-sensitive
controlled semantics for historical raw QASM exports.

The retained stock QASM downloads omit program and custom-definition
global-phase semantics. They do not inherit the new phase-safe helper or a
full coherent controlled-export certificate; object-level checks are not a
claim that external QASM equals the original floating-point circuit.
:::

## Task, access and output

The input is an explicit real weighted Pauli list
$H=\sum_b h_bP_b$ on $n$ systems, and one, two or four Hermitian unitary Pauli
proposals. The proposal amplitudes implement $A_a=P_a/\sqrt{J}$, with
$\sum_aA_a^\dagger A_a=I$. The source uses the existing primitive Gaussian
clock preparation, signed product-formula evolution, Pauli SELECT and exact
inverse access described on the [detailed-balance page](detailed-balance-gibbs.md).
No Hamiltonian, decay or correction matrix is inserted as a quantum gate.

The actual finite Fourier blocks define the physical weighted decay

$$
D_{\rm fin}=\eta\sum_{a,l}\gamma_lB_{a,l}^{\dagger}B_{a,l},\qquad
\alpha=\eta\max_l\gamma_l.
$$

The [weighted-decay construction](detailed-balance-gibbs.md#gibbs-decay-block)
exposes $D_{\rm fin}/\alpha$ only when **all** of its auxiliaries project onto
zero. The mesh mass $\eta$ is retained. This page extends that access to a
time-LCU correction for arbitrary admitted Pauli input, rather than assuming
that $[H,D_{\rm fin}]=0$.

The complete trial starts from a fresh known zero, one or plus input. Each
reached round applies the full weak reset channel, then a heralded correction.
All-zero correction heralds permit continuation. A failure ends that
trajectory; another attempt resets and prepares the original known input.
The final Z readout is retained only for complete successes. The supported
observable contract is the Z mean of this **finite conditional output**;
its distance from a Gibbs target is reported separately.

## Hermitian correction from positive time pairs

Equation 19 specifies the Hermitian correction in H's energy basis:

$$
C_{ij}=\frac{i}{2}\tanh\!\left(\frac{\beta(E_i-E_j)}4\right)D_{ij}.
$$

The consistent positive-time kernel is

$$
C=\int_0^\infty
\frac{e^{i\beta Ht}De^{-i\beta Ht}
      -e^{-i\beta Ht}De^{i\beta Ht}}{\sinh(2\pi t)}\,dt.
$$

There is **no additional leading i**: both conjugated operators are
Hermitian, as is their real weighted difference. The scalar identity
$\int_0^\infty\sin(bt)/\sinh(2\pi t)\,dt=\tfrac14\tanh(b/4)$ gives the
spectral formula directly. This convention agrees with the Hermitian
specification; the original source construction records it explicitly.

For $N$ midpoint nodes $t_j=(j+1/2)h$, $R=Nh$ and
$w_j=h/\sinh(2\pi t_j)$, one positive-time Pauli product circuit $V_j$ and
its **exact inverse** implement

$$
C_{N,{\rm PF}}=\sum_jw_j
(V_j^\dagger D_{\rm fin}V_j-V_jD_{\rm fin}V_j^\dagger),\qquad
\lambda=2\alpha\sum_jw_j.
$$

The time selector has branch probabilities $w_j/(2\sum_kw_k)$. Each branch
contains complete $D/\alpha$ access between the two conjugating evolutions.
The negative orientation carries a real minus sign implemented as a
controlled phase. PREPARE, all selected circuits and PREPARE inverse give a
selected block $C_{N,{\rm PF}}/\lambda$. This requires every decay and time
auxiliary to be zero, not merely the time selector. Lowering preserves
relative phases through each control and expands defined circuits into
explicit Clifford/rotation primitives.

## Finite approximation and correction heralds

The original exact-arithmetic correction bound separates kernel truncation,
midpoint error and conjugation error. Put $d\le\alpha$ and
$a=2\beta\sum_b|h_b|$. A conservative bound is

$$
\epsilon_{\rm tail}\le-\frac d\pi\log\tanh(\pi R),\qquad
\epsilon_{\rm midpoint}\le\frac{Rh^2}{24}\,2ad
\left(\frac{2\pi}{3}+\frac{2a\log2}{\pi}+\frac{a^2}{6\pi}\right).
$$

If $\|V_j-e^{-i\beta Ht_j}\|\le e_j$, the additional error is at most
$4d\sum_jw_je_j$. The source uses the conservative Lie bound
$e_j\le(\beta t_j)^2(\sum_b|h_b|)^2/(2r)$. These expressions concern the
correction of the **same finite-access D**, not the continuum filtered decay.
Their recorded floating evaluations are not outward-rounded certificates.
The actual numeric gate realization has separate independent checks.

One Euler LCU adds a selector with probabilities proportional to $1,\delta
\lambda$ and supplies the selected operator

$$
T=\frac{I-i\delta C_{N,{\rm PF}}}{1+\delta\lambda}.
$$

Every other auxiliary outcome is retained as a failure Kraus operator. The
ideal success lower bound is $(1+\delta\lambda)^{-2}$ without assuming
input independence. For a general correction, success can depend on the
input. A single success has a conservative trace-norm perturbation bound
$(2+\delta\lambda)(\delta\lambda)^2$ relative to its intended unitary
correction, capped at two. The complete trajectory ledger also supplies a
conditional bound using its all-round success lower bound. These are
correction-only bounds: weak-channel, filter, continuum and mixing errors
still require their own contracts.

## Complete circuit and independent checks

```{figure} ../../assets/generated/simulation/general-filtered-jump-20261118/circuit-macro.svg
:name: general-filtered-jump-macro
:alt: Original macro with system and environment reset, Gaussian weak access and flag-zero inverse, unobserved weak-environment discard, time-LCU Euler correction and all-zero correction continuation.

Original one-round macro of the emitted primitive program. Successful
trajectories repeat this structure. The grouped boxes are expanded in the
QASM, not opaque matrix gates. Weak labels are discarded without success
conditioning; only correction heralds govern continuation.
```

The [results](../../assets/generated/simulation/general-filtered-jump-20261118/results.json)
and [manifest](../../assets/generated/simulation/general-filtered-jump-20261118/manifest.json)
retain the exact checked parameters, every Euler and weak Kraus operator,
raw complete terminal probabilities, kernel/reference discrepancies and
resource ledgers. The fixed grid includes a four-point tilted one-spin
filter and a four-point complex two-spin filter with noncommuting decay.
A two-point case checks the zero-correction consistency and additional
time-selector controls; it is not used as nonzero-correction evidence.

| Saved finite case | $\|[H,D]\|$ | Kernel operator discrepancy versus Eq.19 | Accepted Z | Gibbs reference Z |
|---|---:|---:|---:|---:|
| Tilted one-spin, M=4, two rounds | 0.29983248 | 0.00917625 | −0.00025441 | −0.45695649 |
| Complex two-spin, M=4, one round | 0.16227266 | 0.00556561 | −0.04523102 | −0.57461940 |

The largest saved accepted-state/reference entry discrepancy is about
$2.52\times10^{-13}$, and all-terminal probability residual is at most
$5.46\times10^{-12}$. These passed the fixed $10^{-9}$ numerical guard.
The poor Gibbs-target agreement is retained: the checks establish the
specified finite implementation, not thermal preparation quality.

The independent reference constructs Pauli products, finite signed Fourier
access, weighted-decay completion and conjugations without importing the
source gate builder. Actual Statevector columns recover **all** primitive
Kraus outcomes. Their measured/reset instrument compositions include every
early-failure data outcome and successful continuation. No shots are drawn.
The literal dynamic gate/readout program is emitted and counted, but it is
not directly simulated by an SDK dynamic-circuit backend; that limitation is
retained in every record. The
[saved-only companion](../../notebooks/simulation_general_filtered_jump_saved.ipynb)
authenticates and presents the saved evidence through the fixed metadata
verifier rather than reclassifying its scope. Its three reader cells ran in
1.11 seconds without scientific replay. The
[original executed notebook](../../notebooks/history/simulation_general_filtered_jump.ipynb)
remains an unchanged historical download.

The historical notebook moved from
`notebooks/simulation_general_filtered_jump.ipynb` to
`notebooks/history/simulation_general_filtered_jump.ipynb`. Both old and new
file identities are
`bb0b2d128235ab6092957462038e3c7314489466028ddff88e11556a73aa28dc`;
its code and outputs are byte-identical, and it leaves the current root
notebook execution set.

## Growing generator and complete observable workload

`build_correction_access`, `build_euler_correction` and `build_attempt`
accept at most 12 systems, 24 explicit terms, two clock bits, four positive
time nodes, eight product steps and eight trajectory rounds. These maxima
are intersected with 24 total wires and 250,000 primitive instructions:
they cannot all be selected together. A conservative control-expansion
preflight is checked before controlled definitions are constructed, and
actual lowered counts are checked separately. Tiny references stop at two
systems and nine total wires. A larger source-only example performs no
state, channel or target check.

Each reached round includes auxiliary preparation/reset, the whole weak
access/flag-zero inverse, all weak-environment discard, time-LCU preparation
and inverse, controlled weighted-D/conjugation access, Euler selector,
correction heralds and final auxiliary reset. Every attempt has fresh input
preparation and final data readout. The ledger distinguishes literal and
maximum executed primitive work, resets, measurements and classical
continuation decisions. Failure readouts are observed but excluded from the
accepted mean; no outcome is fabricated.

In the saved attempt ledger, inherited `source_operations` and
`primitive_counts` describe the Euler subcircuit. Complete-trial accounting
uses `max_executed_primitive_operations` and
`reserved_literal_operations_including_conditional_bodies`, together with
the explicit reset, measurement and continuation counts.

For a finite accepted Z mean, the evaluated Hoeffding/union workload uses
$N=\lceil2\log(2/\delta_s)/\epsilon_s^2\rceil$ accepted samples and a cap
$R=\lceil\log(\delta_h/N)/\log(1-p_{\min})\rceil$ whole attempts per slot.
Every capped attempt is charged, including failures. These are projected
repetitions, not a sampling experiment or a Gibbs-accuracy certificate.

Actual arbitrary-angle words remain unsynthesized. Physical initialization/reset/readout, factory, routing, controller/idle and classical coefficient/compilation/selection costs were unpriced in the original packet; the separate study below evaluates conditional candidates and preserves missing-target and inadmissible records. The
[fault-tolerance contracts](../../appendices/fault-tolerance.md) require an
instrument model for those costs. No feasible target-cost point, hardware confidence or advantage is claimed; the frozen surface-code baseline is
unchanged.

```{include} ../../fragments/resources/20261125/general-filtered-jump-surface.md
```

## Reproduction and source credits
Use the locked Python 3.12 environment. The saved closure includes exact
new source and independent-reference bytes, the three unchanged access/
decay/weak helper sources, generator, MIT license and lock. Run the adjacent
generator with a **new** output directory; its isolated source snapshot is
selected ahead of a parent installation. The original code and circuit are
project constructions. This supplied adjacent scientific replay route was
not executed as a downloaded package in this delivery. Qiskit 2.6.2 and
SciPy 1.18.1 remain credited at their
recorded revisions and licenses {cite:p}`sim_qiskit_262,sim_scipy_1181`.
The paper's general rapid-mixing assumptions and compressed simulation
complexity are not inherited by this bounded finite implementation.
