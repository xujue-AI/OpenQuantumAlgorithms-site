---
title: "Interaction-picture evolution with explicit Dyson words"
description: "An enumerable left-grid Dyson LCU with actual fast evolution, controlled Pauli access, independent small checks and complete logical workloads."
downloads:
  - file: ../../notebooks/interaction_dyson_left.ipynb
    title: "Interaction-picture notebook"
  - file: ../../assets/generated/simulation/interaction-dyson-left/download.zip
    title: "Source, circuits and bounded evidence"
---

## Motivation and intuition

A Hamiltonian can contain an easily implemented large part and a smaller
part that causes the difficult dynamics. Moving into the interaction picture
performs the large part directly and makes the remaining operator depend on
time. Quantum circuits must still implement that time dependence, prepare its
coherent selection registers and read the requested output
{cite:p}`dyson_left_low_wiebe_v2,dyson_left_kieferova2019`.

This construction explicitly enumerates a finite set of time-ordered Pauli
words. It is an inspectable LCU implementation, with a generic amplitude-table
loader. The papers' compressed time registers, sorting constructions,
segmentation and efficient oracle complexities are separate implementations.
Enumeration can be exponential, so this teaching construction does not
establish their asymptotic interaction-picture advantage.

:::{note} Evidence and output scope

The companion packet distinguishes generated circuits, independently checked
small instances and unexecuted larger simulations. Its measured trial returns
classical ancilla/data readout; zero ancilla output identifies an accepted
trial. An unmeasured data-output circuit is provided separately. A rejected
unknown input cannot be restored by simply repeating the algorithm. Repeated
attempts here require a fresh implementation of the specified input
preparation.

Actual arbitrary-angle synthesis, hardware confidence and Lean implementation
correspondence remain pending. The preserved
[conditional surface-code projection](#baseline-original-left-dyson-conditional-resource)
below prices a separately allocated accepted-observable task for this original
left-grid source. The [structured midpoint and reusable-clock construction](interaction-dyson-structured.md)
has separate source, output and resource contracts; these prices do not
transfer to its controlled access or OAA. The source and primitive ledgers
do not substitute for actual synthesis or hardware evidence.
:::

## Fundamental algorithm and explicit access

The input family is

$$
H=A+B,\qquad A=\omega\sum_{q=0}^{n-1}Z_q,\qquad
B=g\sum_{q=0}^{n-1}X_q+J\sum_{q=0}^{n-2}X_qX_{q+1}.
$$

Zero coefficients are removed. More generally write the implemented residual
as $B=\sum_{\ell=1}^{L}b_\ell P_\ell$, with real coefficients and literal
Pauli words. Here those words are $X_q$ and $X_qX_{q+1}$; arbitrary Pauli-list
input is not implemented. The coefficient representation, term count, time $t\ge0$, grid
size $M$ and truncation degree $K$ are explicit size parameters.

Fast evolution is an actual product of $R_Z$ gates:
$e^{-iAu}=\prod_qR_Z(2\omega u)_q$. Set $\Delta=t/M$ and use **left** grid
times $t_j=j\Delta$. The interaction terms are

$$
V_{j,\ell}=e^{iAt_j}P_\ell e^{-iAt_j},\qquad
B_j=\sum_\ell b_\ell V_{j,\ell}.
$$

One controlled term applies, chronologically, the actual controlled fast
evolution $e^{-iAt_j}$, controlled Pauli gates, then controlled
$e^{iAt_j}$. Inactive branches must remain identity. No dense evolution matrix
or phase angle standing in for a general Hamiltonian oracle constructs these
gates.

### Retained words and equal-time coefficients

Expand the piecewise-constant evolution

$$D_{\rm pc}=e^{-i\Delta B_{M-1}}\cdots e^{-i\Delta B_0}$$

and keep total degree at most $K$. A degree-$k$ word has nondecreasing times
$j_1\le\cdots\le j_k$ and an ordered Pauli-label sequence. If time $j$ occurs
$r_j$ times, its positive weight and phase are

$$
c_w=\frac{\Delta^k\prod_{a=1}^{k}|b_{\ell_a}|}{\prod_jr_j!},\qquad
\eta_w=(-i)^k\prod_{a=1}^{k}\operatorname{sign}(b_{\ell_a}).
$$

Its data operator is $W_w=V_{j_k,\ell_k}\cdots V_{j_1,\ell_1}$; the circuit
executes the earliest time first. All Pauli orders at an equal time are
retained. This X/XX residual commutes within one time cell, while operators at
different times usually do not. A general noncommuting Pauli-list extension
remains unimplemented. At $M=1$, degree two must reproduce
$-t^2B^2/2$. Assigning $1/k!$ to every sorted time word would give the wrong
coefficient for unequal times.

Define $\lambda_B=\sum_\ell|b_\ell|$, $x=\lambda_Bt$ and

$$s_K=\sum_{k=0}^{K}\frac{x^k}{k!}.$$

The multinomial identity gives $\sum_wc_w=s_K$. PREPARE implements the
amplitudes $\sqrt{c_w/s_K}$ with controlled $R_Y$ gates and explicit label
masks. Padded binary labels have zero loading amplitude. SELECT implements
each actual word and its **label-conditional** coefficient phase, followed by
UNPREPARE. Moving a coefficient phase to one unconditional global scalar
changes the LCU. The final fast $e^{-iAt}$ acts on the data.

The zero-label block is $G_K/s_K$, where
$G_K=e^{-iAt}\sum_wc_w\eta_wW_w$. Global phases in gate lowering and export
are retained explicitly. Coherent comparisons use full complex operators
without fitting an overall phase.

### Important variants

This repeated-time polynomial is the total-degree Taylor expansion of a
product of piecewise-constant exponentials. Low–Wiebe's displayed
distinct-index discretization discards equal-time collisions and has a
different error ledger. Its bound and efficient access theorem are not
transferred here {cite:p}`dyson_left_low_wiebe_v2`.

The [structured controlled-Dyson construction](interaction-dyson-structured.md)
provides bounded factor-register clocks, reversible sorting and segmented
LCU/OAA. It retains its own loading, workspace, approximation and output
contracts; compressed-access and optimal-query theorem claims remain separate. A classically computed Magnus
construction is another method, rather than a gate-count improvement inferred
from this Dyson example.

## Accuracy, success and requested readout

Let $\mu$ bound $\|[A,B]\|$. An input-coefficient triangle bound is

$$\mu\le2|\omega|\sum_\ell|b_\ell|\,|\operatorname{supp}_{X,Y}(P_\ell)|.$$

Unitary Duhamel comparison for the left grid gives
$\epsilon_{\rm grid}\le\mu t^2/(2M)$. When $x<K+2$, the omitted Taylor tail
has the rational bound

$$
\epsilon_{\rm tail}\le
\frac{x^{K+1}}{(K+1)!}\frac{1}{1-x/(K+2)}.
$$

The repeated-time terms are included, so this derivation needs no separate
collision-loss term. With $\delta=\epsilon_{\rm grid}+\epsilon_{\rm tail}<1$,
the ideal real-arithmetic operator error is at most $\delta$, and

$$
p_{\min}=\frac{(1-\delta)^2}{s_K^2},\qquad
D(\rho_{\rm accepted},\rho_{\rm target})\le\min(1,2\delta).
$$

A Pauli expectation can therefore differ by at most $\min(2,4\delta)$.
If the complete implemented LCU unitary has additional norm error $\zeta$,
the scaled success block adds $s_K\zeta$ to $\delta$. Numeric loading,
represented angles and synthesis need separate justified contributions.
Fixed small numerical residuals do not certify a uniform $\zeta$ bound.

The measured workload estimates $Z_0$ on accepted trials. Accepted-sample
Hoeffding allocation, a finite per-slot retry cap and every rejected trial
belong to its resource plan. Plans are refused when the declared bias already
consumes the requested error or the success premise is unsupported. A seeded
ideal-law transcript is a reproducible classical sampling diagnostic, not
hardware shots or an empirical confidence proof.

## Small circuit and independent classical answer

The prescribed example uses one data qubit, $\omega=2$, $g=1/5$, $J=0$,
$t=1/4$, $M=4$, $K=2$, and an actual Hadamard preparation of $|+\rangle$.
Its 15 words use four label bits. The exact coefficient normalization is
$s_K=841/800$. The real-arithmetic grid and tail bounds are $1/160$ and
$1/47400$, respectively.

```{include} ../../assets/generated/simulation/interaction-dyson-left/summary.md
```

![Complete three-wire M=2, K=1 circuit, including input resets and all readout](../../assets/generated/simulation/interaction-dyson-left/small-complete-circuit.svg)

The visible drawing uses a separate $M=2,K=1$ example; the full prescribed
$M=4,K=2$ [measured primitive trial](../../assets/generated/simulation/interaction-dyson-left/complete-trial.qasm)
is exported without cropping. The [heralded data trial](../../assets/generated/simulation/interaction-dyson-left/heralded-data-trial.qasm)
measures only the label register and retains the accepted data. Its contract
requires discarding rejected data and preparing a fresh input; a downstream
quantum consumer and hardware acceptance controller remain unimplemented.

The original circuit figure, complete measured primitive export and
unmeasured block circuit are generated by the companion producer. Independent
references use matrix exponential evolution and a polynomial convolution of
the separate time-cell exponentials. These matrices check the quantum gates;
they do not construct an opaque quantum gate. The produced target reference
uses matrix exponentiation. For a separate reader comparison, the one-qubit
$|+\rangle$ input has the analytic expression

$$\mathbb E[Z]=\frac{\omega g}{\omega^2+g^2}
\left(1-\cos\big(2t\sqrt{\omega^2+g^2}\big)\right),$$

when $\omega^2+g^2>0$. This expression is not an additional executed
validator in the current producer.

## End-to-end size and resource analysis

The explicit label count is

$$N_{\rm words}=\sum_{k=0}^{K}\binom{M+k-1}{k}L^k.$$

Logical space includes $n+\lceil\log_2N_{\rm words}\rceil$ data/label wires
and any actually allocated scratch. The full-table loader, inverse loader,
label masks, coefficient phases and every controlled fast/Pauli call are
counted. SELECT contains $\sum_w k_w$ time-indexed accesses, each with actual
$n$-dependent conjugation and Pauli-support work. Multi-controlled lowering
adds primitive gates; source query counts do not give their physical cost.

The scaling report separates fixed-parameter generated source rows from
accuracy-driven requests that exceed materialization limits. Increasing
$n$ changes $L$, $\lambda_B$, normalization and the commutator bound. Holding
the error fixed can increase both $M$ and $K$, making this enumerated table
large. Rejection/accepted-sampling costs multiply complete trial gates,
resets, preparation and readout.

The original packet records the exact coefficient table, quantum counts,
sampling trajectory and ideal-gate conditional allocation. Its individual
classical coefficient enumeration, factorials, loader-angle computation,
readout filtering and inference latency are unmeasured and excluded from
quantum processor duration. Total host time to that producer's record point
is a separate measurement. The conditional resource study below has its own
host records and charges its specified bounded readout/controller scan.
General application input loading is not supplied by the $|+\rangle$ fixture.

The original primitive circuit still has continuous rotations. Actual
arbitrary-angle Clifford+T words and their whole-phase error remain
unexecuted. The original packet's failure allocation covers ideal sampling
and acceptance only; it assigns no hardware fault reserve. The preserved
projection below instead uses a separate whole-LCU numerical/synthesis
hypothesis, accepted-sampling and retry allocation, and frozen serialized
instrument model. It reuses pinned factories without a new native synthesis
or QDK query. That empirical-cost scenario does not validate a synthesized
circuit or price midpoint grids, reusable clocks, OAA, quantum-state delivery
or a downstream quantum consumer. A symbolic distance/area formula or lower
interaction query count supplies no physical improvement.

(baseline-original-left-dyson-conditional-resource)=
:::{note} Preserved original-source baseline

This subsection prices the original enumerated repeated-time left-grid Dyson source, omega=2 and g=1/5. Its captured
source is `78c2df37408d29444c0faf02e3f05f122f6bb297c4132aebe41911f18620b287` in the v5 source/model packet.
The numerical tables and refusals belong to that source and complete
classical-observable task. Later broader variants have separate input,
output and resource contracts.
Current midpoint/reusable/OAA and mirror-subspace sources keep separate evidence and prices.
:::

### Conditional surface-code cost of the original left-grid trial

This preserved resource intake follows the original **enumerated left-grid,
repeated-time Dyson circuit**. It keeps $\omega=2$, $g=1/5$, $J=0$,
$t=1/4$ and actual $|+\rangle^{\otimes n}$ input preparation fixed. The
fixed-parameter requests use $M=4,K=2$. This is not the compressed-clock,
distinct-index, segmented or OAA construction in the source literature
{cite:p}`dyson_left_low_wiebe_v2,dyson_left_kieferova2019`.

The requested output is an estimate of $Z_0$ on accepted zero-label trials,
within absolute error $0.1$ and declared total failure ceiling $0.05$.
Every attempt resets the input and labels, prepares fresh data, runs the
actual table loader/SELECT/inverse loader, and reads every label and data
wire. Rejected data are discarded; both rejected and accepted attempts
are charged. The resource allocation does not prepare a general unknown
input again for free.

The existing exact-rational left-grid and Taylor-tail planner provides the
ideal algorithm bounds. The added whole-LCU norm-error allowance is $0.001$,
split into $0.0002$ numerical realization and $0.0008$ synthesis. These are
assumptions, not generated synthesis-error certificates. Accepted-sample
statistics and a finite retry cap are planned together, allocating $0.045$
to sampling/acceptance. The physical-fault and factory-unavailability
reserves are $0.0025$ each. The complete accepted-output guarantee remains
conditional on the block-error allowance, independent accepted samples and
the frozen physical model.

| Fixed request | Words | Source wires | Routed primitives per attempt | Maximum complete attempts | Outcome |
|---|---:|---:|---:|---:|---|
| $n=1,M=4,K=2$ | 15 | 5 | 22,080 | 9,654 | Source and conditional model constructed |
| $n=2,M=4,K=2$ | 49 | 8 | 381,598 | 35,901 | Source constructed; no retained physical candidate |
| $n=4,M=4,K=2$ | 177 | — | — | — | Requested accuracy refused before construction |

The $n=4$ row's word count is an exact table-plan count, not a materialized
circuit. The source has independent limits of 256 explicit words, 32 total
wires, 25,000 source operations and 200,000 lowered primitives. This added
line-routing stage separately caps routed tapes at 500,000 operations.
These implementation limits do not claim an efficient general oracle.

Holding the physical input coefficients fixed makes the commutator and
$\lambda_B$ grow with $n$. An additional bounded search varies
$M\in\{4,8,16,32\}$ and $K\in\{2,3,4,5\}$, choosing the smallest word
table among points meeting the same conditional accuracy plan, with grid
and degree used as tie-breaks. The selected descriptors are retained even
when circuit construction refuses them:

| $n$ | Selected $M,K$ | Exact required words | Construction outcome |
|---:|---:|---:|---|
| 4 | $8,2$ | 609 | Exceeds the 256-word cap |
| 8 | $16,3$ | 426,625 | Exceeds the 256-word cap |
| 16 | $32,4$ | 3,456,111,105 | Exceeds the 256-word cap |

For this $J=0$ family the residual term count is $n$, so
$N_{\mathrm{words}}=\sum_{k=0}^K\binom{M+k-1}{k}n^k$.
The formula describes the explicit table, including repeated times. It
exposes the cost of this representation; it is not the papers' compressed
access complexity. None of the refused adjusted rows has a physical price
or a full simulated quantum output.

The physical cost uses the separately frozen serialized instrument model.
For source width $W$, its area is $(4W-1)(2d^2-1)$ data/workspace qubits plus
one retained factory. It charges workspace startup, all literal line-routing
gates, reset/readout and controller actions, T-state transport/injection,
and data/workspace idle exposure through supply waits. The retained profile
uses a $1\,\mu\mathrm{s}$ cycle, $100\,\mathrm{ns}$ gates/initialization,
$500\,\mathrm{ns}$ measurement and $10\,\mu\mathrm{s}$ controller reaction.
Qiskit 2.6.2 supplies source construction and occupied-input-safe lowering
under Apache-2.0; original project code supplies this Dyson implementation.
The QDK 1.34.0 factory reports are reused as pinned inputs, with no fresh
QDK query {cite:p}`dyson_left_qiskit262,resource_qdk_134,resource_litinski_2019,resource_horsman_2012`.

Arbitrary rotations are priced by the empirical PSSPC mixed-fallback mean
T-cost fit identified in [arXiv:2203.10064, Table 1](https://arxiv.org/abs/2203.10064),
with explicit hypothetical Clifford slots and projected states priced as
T-dagger. The saved $1\times,2\times,4\times$ T-demand scenarios retain
higher-cost alternatives. The fit's scalar is not a verified operator bound,
and these prices contain neither actual arbitrary-angle synthesis words
nor a worst-case synthesis guarantee. Scalar-phase bookkeeping remains
explicit through lowering, P-to-$R_Z$ normalization, exact binary64 nominal
quarter-turn recognition and routing.

At $n=1$, the minimum-area retained points in the $1\times$ T scenario are:

| Physical error $p$ | Distance $d$ | Physical qubits | Conditional complete runtime (s) |
|---:|---:|---:|---:|
| $10^{-4}$ | 15 | 161,191 | $1.15394\times10^6$ |
| $10^{-3}$ | 31 | 728,059 | $2.03076\times10^6$ |

The $n=2$ workload has no feasible candidate at either physical error rate
in the fourteen retained calibrations. Distances $11,15$ are available at
$10^{-4}$, and $25,29,31$ at $10^{-3}$; no missing-distance calibration is
inferred from the configured maximum of $49$. The global exact-rational
factory retry cap covers all demanded T states on one common machine.
This is a finite-catalog outcome, rather than a physical impossibility claim.

Runtime is the capped trial/factory duration given the fixed hypothetical
T demand. Bounded readout scans, filtering and controller decisions are
charged. Offline coefficient enumeration, angle generation, reference
calculations and resource arithmetic remain host computation; their
recorded wall times are separate from the quantum-processor duration.
No generic application loader or unprovided external I/O latency is modeled.

The [study](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/downloads/baseline-instrument-v5/study.json),
[case plan](../../downloads/baseline-instrument-v5/case-plan.json),
[Pareto/sensitivity table](../../downloads/baseline-instrument-v5/pareto.csv)
and [source/model archive](../../downloads/baseline-instrument-v5/packet.zip)
retain successful construction, failed accuracy plans and materialization
refusals. The [scaling figure](../../downloads/baseline-instrument-v5/scaling.svg)
shows retained prices without assigning prices to refused requests.
Saved readers check tape transformations and declared resource arithmetic;
they do not rerun synthesis or simulate the wider source.

This measured-output intake does not price quantum-state delivery,
tomography, a downstream quantum consumer, midpoint grids, reusable clocks
or OAA. Those variants need separate circuits and output contracts. Keep
the original coefficients, output/error/success target, input preparation
and physical scenario frozen before comparing co-design alternatives.
Hardware confidence and Lean implementation correspondence remain open.

## Reproduction and formalization

```bash
python scripts/generate_interaction_dyson_left.py --output-dir artifacts/dyson-left-fresh
python -m pytest -q tests/test_interaction_dyson_left.py
```

The generator's independent materialization and simulator limits are recorded
in the manifest. Larger source rows explicitly carry unexecuted simulation
status; incompatible error or table requests retain their refusal. The
notebook supplies editable bounded parameters in a local kernel. Public
static rendering does not require a Python server.

Construction stops at 20 data wires, 32 grid cells, degree five, 256 explicit
words, 32 total wires, 25,000 source operations and 200,000 lowered primitives.
Dense references stop at three data wires, block simulation at eight total
wires and full operator comparisons at six. The planner caps accepted samples
at 10,000 and attempts per slot at 100. Packet payloads and their stored ZIP
remain within 128 files and 32 MiB total file bytes; this packet limit is
separate from circuit materialization. These are implementation admissions,
not a compiler peak-memory or arbitrary-runtime guarantee.

Qiskit core 2.6.2 supplies circuit construction/lowering, with
`qubits_initially_zero=False` for occupied-input reuse. NumPy 2.5.4 and SciPy
1.18.1 supply reference arrays and exponentials; Matplotlib 3.11.2 supplies
original figures. The implementation, figures and tests are original MIT
work in the project's locked Python 3.12 environment. Qiskit is used under its
Apache-2.0 license; its exact-version source is credited separately
{cite:p}`dyson_left_qiskit262`. The papers are credited
as sources, with no copied text, figures or upstream implementation.

No Lean proof, proof-toolchain reproduction or Python-to-proof correspondence
has been established for this construction. Analytic bounds, exact
coefficient arithmetic and small numerical circuit checks retain their
separate scopes. The Hamiltonian chapter's contextual simulation tutorials
are useful background; they are not verification artifacts for this source.

## References

```{bibliography}
```
