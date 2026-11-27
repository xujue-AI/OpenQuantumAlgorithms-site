---
title: "Uniform ideal-channel GKSL workloads"
description: "Exact step selection and simultaneous Z-mean workloads for the explicit pumped/dephasing chain."
---

:::{note} Executed source workloads with an ideal-channel bound
The exact-arithmetic planner and its independent mathematical review establish
the ideal-channel bound below for the existing
[pumped/dephasing collision family](gksl-collision.md). Author tests check
exact arithmetic, coefficient matching, source caps, complete repetitions and
two tiny independent gate/reference examples. The full 88-test author run
passed; the final saved-reader-only suite passed 52 cases with 48 unchanged
mathematical/numerical/compiler tests deselected. The tests include bounded
lowering-policy regressions and synthetic saved-verifier negative fixtures.
The size/time/accuracy sweep ran once from source commit `dbc1d46`:
eight source circuits were emitted and five tiny numerical comparisons
completed. The three wider rows remain source-only. The corrected saved-only
checker authenticated the preserved 28-payload packet without scientific
replay; the original producer and current checker identities are recorded
separately below.

The bound is for exact reduced semigroup substeps with canonical binary64
input parameters viewed as exact rationals. It does not certify emitted
machine angles, synthesis or physical faults. The general arbitrary-
Liouvillian access row remains open.
:::

## Task and canonical parameters

Use the same time-independent local Hamiltonian and jumps as the collision
article, with nonnegative rates and $\hbar=1$
{cite:p}`sim_gks_1976,sim_lindblad_1976`. The output contract here is **all n
system Z means simultaneously** after the specified evolution and known
product-state preparation. The source generator prepares those inputs,
constructs every collision and reset, then measures every system in Z.
It has no postselection or algorithm retry.

Each supplied coefficient and time is first converted individually to
binary64. The exact mathematical parameters are then formed with
`Fraction.from_float` on each converted value **before any sum**. Other
intended rational/decimal inputs need their own conversion correction; they
are not silently identified with this canonical target. Budgets accept exact
Fraction/rational text; a supplied float budget is its exact binary value.

For example, the default one-system generator envelope is
$7/2-2^{-54}$, not a floating sum subsequently labeled exactly $7/2$.
The emitted old source still computes time/step division, rate sums, bath
ratios, hypot, exp, sqrt and atan in machine arithmetic. Their errors belong
to a separate realization contract.

## A uniform generator envelope

For the standard unhalved diamond norm,
$$
\|-i[H,\cdot]\|_\diamond\le2\|H\|_\infty,
\qquad \|\mathcal D[L]\|_\diamond\le2\|L\|_\infty^2.
$$
The Hamiltonian bound follows by the triangle inequality for left/right
multiplication. The dissipator has one jump term and two half-weighted
multiplication terms. Local tensor embeddings have the same operator norms.
Thus the sum of the four reduced-layer generator norm bounds is at most
$$
A=2\left[n\bigl(|h_x|+|h_z|+\gamma_\downarrow+
\gamma_\uparrow+\gamma_\phi\bigr)+(n-1)|J|\right].
$$
This scalar is computed exactly from the canonical parameters. It is a
conservative envelope, not an evaluated exact diamond norm.

The four reduced layers are fields F, bonds B, combined generalized damping
C and dephasing D. Their ideal maps are exact positive-time semigroups;
the explicit dilations/reset construction supplies the channel realization
{cite:p}`sim_stinespring_1955`. Expand these **reduced maps**, not the raw
square-root-time bath rotation angles.

## Exact coefficient and tail argument

The chronological symmetric step is
F(delta/2), B(delta/2), C(delta/2), D(delta), C(delta/2), B(delta/2), F(delta/2).
Write its scaled generators as a palindromic list $Y_1,\ldots,Y_s$, whose sum
is the full generator G. Its degree-one coefficient is G. At degree two,
$$
S_2-\tfrac12G^2=\tfrac12\sum_{i>j}[Y_i,Y_j]=0.
$$
Reflection of the palindrome pairs each commutator with its negative;
self-paired equal generators have zero commutator. Degrees zero, one and two
therefore match $e^{\delta G}$, without assuming that the different layers
commute {cite:p}`sim_strang_1968`.

The norm of either series' degree-k coefficient is at most $A^k/k!$.
For the product this is the multinomial majorant using the sum of scaled
generator norms; for the exact exponential it follows from $\|G\|\le A$.
For $x=\delta A\le1$, terms after degree two obey
$$
2\sum_{k\ge3}\frac{x^k}{k!}
\le 2x^3\frac{1/6}{1-1/4}=\frac49x^3.
$$
The ratio of consecutive factorial terms starting at k=3 is at most 1/4.
Both the exact step and the product are CPTP maps with diamond norm one.
Telescoping r steps therefore gives the uniform bound
$$
B_2(r)=\frac{4(tA)^3}{9r^2},\qquad tA/r\le1.
$$
This holds for every system input, including inputs entangled with a reference.
Common ideal preparation and readout channels preserve the bound by
contractivity. Local unit-norm Pauli mean bias is at most B, and state trace
distance at most B/2. These are exact ideal-channel statements, not numerical
diagnostics or a copied external theorem.

Lie splitting matches degrees zero and one. Its remaining factorial ratio
is at most 1/3, yielding
$$
B_1(r)=\frac{3(tA)^2}{2r},\qquad tA/r\le1.
$$
The product-formula references supply context
{cite:p}`sim_trotter_1959,sim_liouvillian_trotter_2011,sim_liouvillian_trotter_erratum_2012`.
Our standard dissipator convention and the stated positive-time factors are
part of the assumptions. The constants are conservative, with no optimality
or physical-advantage claim.

## Exact accuracy-driven step selection

For an algorithmic mean-bias allowance $\epsilon_{\rm alg}>0$, choose
$$
r_2=\max\!\left(1,\lceil tA\rceil,
\left\lceil\sqrt{\frac{4(tA)^3}{9\epsilon_{\rm alg}}}\right\rceil\right),
$$
or
$$
r_1=\max\!\left(1,\lceil tA\rceil,
\left\lceil\frac{3(tA)^2}{2\epsilon_{\rm alg}}\right\rceil\right).
$$
All operations use integers/Fractions. For a rational p/q, ceiling square
root uses `isqrt(p//q)` and an exact square comparison, never a float sqrt.
The old generator's r<=256 and 100,000-operation bounds remain unchanged.
If the required r exceeds them, admission fails; the planner never clamps
the step count or relaxes accuracy to produce a circuit.

The declared sweep varies size, time and accuracy:

| n | Time | Algorithm allowance | Order | Chosen r | Executed check role |
|---:|---:|---:|---:|---:|---|
| 1 | 0.5 | 0.02 | 2 | 11 | Tiny reference completed |
| 1 | 1 | 0.02 | 2 | 31 | Tiny reference completed |
| 1 | 0.25 | 0.05 | 1 | 23 | Tiny reference completed |
| 2 | 0.5 | 0.02 | 2 | 34 | Tiny reference completed |
| 2 | 1 | 0.05 | 2 | 60 | Tiny reference completed |
| 4 | 0.5 | 0.05 | 2 | 62 | Source only |
| 8 | 0.25 | 0.05 | 2 | 63 | Source only |
| 12 | 0.25 | 0.1 | 2 | 82 | Source only |

All eight accuracy-selected sources were materialized in the
[saved sweep](../../assets/generated/simulation/gksl-workload-bounds-20261118-checked/results.json).
Dense checks inherit n<=2/r<=64/exposure<=100; wider rows allocated no
density matrix. Among the five checked rows, the largest stored site-Z bias
was $8.482\times10^{-5}$ and largest selected-state trace distance
$2.449\times10^{-4}$. These are numerical diagnostics for the saved source,
not certified emitted-angle error enclosures or the mathematical proof.

## Simultaneous all-Z sampling and complete source work

Each complete preparation supplies all n commuting Z outcomes. For a
per-mean sampling allowance $\epsilon_s$ and joint failure $\eta_s$, union
bound and Hoeffding give $2n\exp[-N\epsilon_s^2/2]$; within-trial bit
correlations are allowed, while separate preparations must be independent.

Let $2n/\eta_s=P/Q$ and compute the least integer m with $P\le Q2^m$
using bit lengths and an exact shift comparison. No numerical logarithm
is used. The identity
$$
\ln2=2\operatorname{atanh}(1/3)
=\frac23+2\sum_{k\ge1}\frac{(1/3)^{2k+1}}{2k+1}
<\frac23+\frac{(2/3)(1/27)}{1-1/9}=\frac{25}{36}
$$
therefore supplies the exact conservative count
$$
N=\left\lceil\frac{25m}{18\epsilon_s^2}\right\rceil.
$$
With $\epsilon_s=0.03$ and $\eta_s=0.01$, n=1/2/12 requires
12,346/13,889/18,519 full preparations. These are calculated workloads;
no shot population is claimed. Use **N**, not nN, preparations. Every trial
includes input initialization, bath purification, all forward fields/bonds,
exchange/dephasing controls, all auxiliary resets and all n readouts.

The source ledger counts the actual old-module circuit at the chosen r,
then multiplies every primitive by N. Dependency depth is not physical time.
The allowances satisfy
$\epsilon_{\rm alg}+\epsilon_{\rm realization}+\epsilon_s\le\epsilon_{\rm total}$;
the realization allowance is reserved but its certified bound remains absent.
No full emitted/hardware accuracy claim is inferred from that allocation.

The executed source counts and calculated complete-preparation workloads are:

| n | Time | r | N | Primitives per preparation | Primitives across N preparations |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.5 | 11 | 12,346 | 666 | 8,222,436 |
| 1 | 1 | 31 | 12,346 | 1,866 | 23,037,636 |
| 1 | 0.25 | 23 | 12,346 | 765 | 9,444,690 |
| 2 | 0.5 | 34 | 13,889 | 4,294 | 59,639,366 |
| 2 | 1 | 60 | 13,889 | 7,570 | 105,139,730 |
| 4 | 0.5 | 62 | 15,433 | 16,014 | 247,144,062 |
| 8 | 0.25 | 63 | 16,976 | 32,920 | 558,849,920 |
| 12 | 0.25 | 82 | 18,519 | 64,502 | 1,194,512,538 |

The [logical ledger](../../assets/generated/simulation/gksl-workload-bounds-20261118-checked/logical-workloads.json)
also records primitive categories, reset/readout counts, logical width and
dependency depth. Only one source per row was constructed; the N-fold
populations are cost projections and no shots were drawn.

```{include} ../../fragments/resources/20261125/gksl-workload-bounds-surface.md
```

## Export, realization and remaining contracts
The naive source QASM remains separate from a new phase-aware companion.
The old collision source uses flat standard primitives and zero circuit
global phase. Its complete reset/readout instrument is not a coherent
controlled unitary oracle; that reuse is explicitly unsupported. The parent
phase exporter records explicit phases without resynthesis. Old collision
exports and evidence remain untouched.

The stock Python exporter in pinned Qiskit2.6.2 omits circuit global phase
in program and gate-definition scopes. Its native importer rejects `gphase`;
the optional reference importer is not required here. The parent helper's
`loader_for_regression` accepts a guarded **unitary-only** subset with at
most three qubits and refuses classical operations, aliases, modifiers and
unsupported expressions. It is not a general importer, an instrument
runner or a correctness certificate. No complete reset/readout workload is
claimed to have passed through that loader. The raw controlled regression
below compares direct Qiskit matrices.

The [manifest](../../assets/generated/simulation/gksl-workload-bounds-20261118-checked/manifest.json)
binds **28 payloads / 4,345,613 bytes**: eight naive sources, eight phase-aware
companions, six source snapshots, the environment lock and license, and
stored result/workload/phase records. Every selected source, helper, lock and
license matched actual producer commit
`dbc1d4620e6705fa72b8a3c399d7621b2bf4ae49` before and after its one bounded
CPU run. The [n=1 complete source](../../assets/generated/simulation/gksl-workload-bounds-20261118-checked/n1-t0p5-e0p02-pf2.qasm)
and its [phase-aware companion](../../assets/generated/simulation/gksl-workload-bounds-20261118-checked/n1-t0p5-e0p02-pf2.phase-aware.qasm)
include actual input preparation, resets and terminal readout.

The archived checker snapshot belongs to that producer commit. It rejected
the helper's harmless space in `gphase(0.0) ;`. The reader-only correction at
`ec93678276286d6bc18547901c72ea57a470eb59` accepts horizontal whitespace
before this semicolon and records the archived checker as **superseded**.
The [saved-check record](../../assets/generated/simulation/gksl-workload-bounds-saved-check-20261118.json)
reports current checker SHA `f3c98bb0309a9f403b422c86df32fb5bd38bd402b443a5f3fcf3b79f4ecdef15`
and historical checker SHA `cb520c9773ba5730b47c46a996d7cb01bcddfa6fc590459aa6f65227c13c6f5f`.
The packet was not rewritten or regenerated; all nonchecker source/helper,
lock and license correspondence remains exact. This repair does not renew
source-physics, ideal-angle or synthesis acceptance.

The [executed companion notebook](../../notebooks/simulation_gksl_workload_bounds.ipynb)
authenticates the saved packet and receipt and displays stored workloads and
diagnostics. Its four cells run without reconstructing circuits or invoking
the scientific producer or saved checker again.

The production constructor directly assembles fresh primitives and performs
no generic transpilation. Any future lowering must explicitly set
`qubits_initially_zero=False`. A bounded compiler regression extracts a
three-wire raw unitary body for testing only, compares it with that policy's
lowered form as a **full complex matrix including global phase**, then checks
occupied/coherent inputs and four-wire controlled reuse. No phase alignment
is used. Removing resets in this fixture is not a replacement for the GKSL
channel. The old Clifford+T words are retained and read with their original
phase records; this regression does not resynthesize or relabel them.

Tiny gate/reference comparisons test numerical consistency of the chosen
steps. They do not prove the exact bound above, enclose emitted angles, or
replace an input/angle/synthesis bridge. Different r changes the rotations
and multiplicities; the old fixed16-step Clifford+T words and budget cannot
be scaled into a synthesis certificate for these workloads.

New synthesis, physical reset/readout/routing/controller/idle faults and
timing, factories, code distance and physical resources remain excluded.
Classical coefficient construction, compilation and averaging time are
unpriced. General arbitrary jump/Liouvillian access and Gibbs/mixing theorems
remain separate work; the frozen surface-code baseline is unchanged.

The generator uses the locked Python3.12/Qiskit2.6.2/SciPy1.18.1 environment
{cite:p}`sim_qiskit_262,sim_scipy_1181`. From the complete checkout, after the
parent-owned phase helper and this source are committed, choose an absent
output directory:

```sh
python -B scripts/generate_gksl_workload_bounds.py --output new-gksl-workloads --sweep
```

The fixed sweep uses the declared cases and allocations. Single-case flags
provide n/time/order and rational error allocations, and refuse source-cap
violations. The generator is bounded to eight cases, 150 internal wall
seconds and 20 MiB of payload; an external bounded command is still required.
The preserved run completed within its 180-wall/175-CPU-second external
limits; its measured outer wall time was 8.819 seconds. This measured bounded
run is not a scaling or physical-runtime claim.

The [current saved-only checker](../../assets/generated/simulation/gksl-workload-bounds-current-verifier-20261118.py)
is a separate stdlib script, supplied outside the immutable producer packet.
Its isolated recheck
passed with the trusted manifest digest:

```sh
python -B -I -S scripts/verify_gksl_workload_bounds_saved.py \
  --bundle assets/generated/simulation/gksl-workload-bounds-20261118-checked \
  --manifest-sha256 e40a2b9163b070a46b75a43daf63e9f561ab29e54ac376a1dcf69bf8e768af48 \
  --source-root .
```

It authenticates the closed source/QASM/phase inventory and exact stored
step/repetition witnesses. Its accepted source grammar has only the declared
registers, finite real rotation expressions, the listed flat primitives and
same-index terminal system readout; unknown operations or definitions and
extra directories fail. Exact bias and trace-distance witnesses, integer
counts and proof/sampling scope flags are rejoined to their defining values.
Naive/companion rotation expressions have an ordered finite binary64 witness
join with no tolerance; this checks agreement between the saved bodies and
does not bridge either body to the exact ideal-channel angles.
It runs without importing the producer or replaying circuits, matrix
exponentials, synthesis or shots. The successful isolated check used no site
packages, completed in 0.671 wall seconds and 0.634 CPU seconds, and remained
within 15-wall/10-CPU-second limits. It authenticates the historical checker
inside the closed packet and reports its identity separately from the
current reviewed validator.
