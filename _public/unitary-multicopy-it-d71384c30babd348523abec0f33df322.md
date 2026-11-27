---
title: "Unitary multi-copy imaginary-time evolution"
description: "A bounded cooling tree with whole-register SWAP circuits, mixed-state checks, two complete output instruments and explicit copy costs."
downloads:
  - file: ../../notebooks/unitary_multicopy_ite.ipynb
    title: "Editable multi-copy ITE notebook"
  - file: ../../assets/generated/simulation/unitary-multicopy-ite-current58-20261119/download.zip
    title: "Current source, circuits and bounded evidence (58 members)"
  - file: ../../assets/generated/simulation/unitary-multicopy-ite/download.zip
    title: "Historical source and bounded evidence (51 members)"
---

## Motivation and intuition

Imaginary-time evolution reduces excited-state amplitudes. The normalized
map is nonlinear, so its exponential cannot simply be applied as an ordinary
unitary gate. Schwartzman, Zache, Pichler and Sadeghpour instead couple
independently prepared copies using real-time evolution and a SWAP-generated
unitary. One register cools and its partner heats; their joint evolution
remains unitary {cite:p}`multicopy_ite_schwartzman2026`.

This implementation constructs a finite tree for an exactly commuting
open-chain Hamiltonian. It includes actual input gates, forward and backward
evolution, whole-register controlled SWAPs, and complete output instruments.
The finite-layer retained state is generally mixed. Its convergence toward
normalized imaginary-time evolution does not remove the tree's exponential
copy requirement.

:::{note} Evidence and implementation scope

Locally executed bounded circuit and density-matrix checks support the small
example below. The notebook is supplied with empty outputs; genuine Jupyter
kernel execution, a current-source book build and public deployment are
separate acceptance steps. Saved-packet verification is also distinct from
rerunning the scientific producer. The canonical producer has run once to create a distinct 58-member packet
from 19 frozen input files and 21 public source aliases. That run includes the
bounded CPU checks and preserves its captured source bytes. The earlier
51-member packet remains a separate historical record. Saved-science, current
source-test, real-kernel and publication acceptance remain separate gates;
matching output bytes do not transfer historical acceptance.

General noncommuting access, arbitrary preparations, hedge and forward-only
variants are outside this original commuting-tree endpoint. The
[separate variants page](multicopy-variants.md) supplies bounded noncommuting,
hedge and forward-only constructions with their own input, accuracy and
evidence limits. Actual arbitrary-angle synthesis, physical pricing of
retained-state delivery and V6 variants, and Lean correspondence remain
separate work. The preserved
[conditional surface-code projection](#baseline-original-current58-mcite-conditional-resource)
below prices only the original current58 classical-observable task. No
physical improvement or hardware confidence claim is made by the source
gate ledger or the conditional projection.
:::

## Fundamental algorithm and task

For an explicitly prepared pure state
$A|0^n\rangle=|\psi_0\rangle$, the finite-time target is

$$
\rho_\beta^{\rm ITE}=
\frac{e^{-\beta H}|\psi_0\rangle\langle\psi_0|e^{-\beta H}}
{\langle\psi_0|e^{-2\beta H}|\psi_0\rangle},\qquad \beta\ge0.
$$

Positive $\beta$ means **cooling** throughout this chapter. The paper defines
its bookkeeping state $\phi_z$ using $e^{+zH}$, so our target corresponds to
$\phi_{-\beta}$. We retain the gate sign in its Eq. (11); Appendix C
deliberately reverses that sign when analyzing the opposite bookkeeping
branch, as explained in the paper's footnote 7
{cite:p}`multicopy_ite_schwartzman2026`.

The implemented family is

$$
H=\omega\sum_{q=0}^{n-1}Z_q+
J\sum_{q=0}^{n-2}Z_qZ_{q+1},
$$

with open boundaries. Each evolution $e^{-itH}$ is an explicit product of
$R_Z(2\omega t)$ and CX–$R_Z(2Jt)$–CX operations. All terms commute, so no
product-formula approximation is used for this family. The constructor
accepts the actual product preparations $|+\rangle^{\otimes n}$,
$|0\rangle^{\otimes n}$ and $|1\rangle^{\otimes n}$. Independent known-state
preparations provide the copies; no unknown-state cloning or general state
loader is assumed.

Two output contracts are provided: an unmeasured retained reduced state,
compared using $D(\rho,\sigma)=\|\rho-\sigma\|_1/2$, and an estimate of
$Z_0$ using fresh complete trials. The target above is a pure-state ITE
target, rather than a Gibbs state. Ground-state preparation additionally
depends on initial overlap, spectral gap and imaginary time. Finite $\beta$
and a finite tree do not establish high-fidelity ground-state preparation.

### Whole-register pair gate

Let $S_{ij}$ exchange the entire $n$-qubit registers $i,j$, and
$K_{ij}=H_i-H_j$. For $L$ layers set $\varepsilon=\beta/L$ and use

$$
U_{ij}(\varepsilon)=
e^{i\pi S_{ij}/4}e^{-i\varepsilon K_{ij}}e^{-i\pi S_{ij}/4}.
$$

Chronologically, the circuit applies the negative SWAP exponential,
$e^{-i\varepsilon H}$ to the first register, $e^{+i\varepsilon H}$ to the
second, and the positive SWAP exponential. **Both SWAP passes** are included
in this baseline.

The implementation of $e^{i\theta S}$ uses a clean ancilla. H–controlled
register SWAP–H encodes the $\pm1$ SWAP eigenvalue; $R_Z(-2\theta)$ supplies
the phase; reversing the encoding returns the ancilla to $|0\rangle$.
Each controlled register SWAP contains one controlled SWAP for each matching
data-wire pair. Applying separate exponentials of each local SWAP would
implement a different generator when $n>1$.

![Actual two-copy unitary with clean-ancilla whole-register SWAP encoding](../../assets/generated/simulation/unitary-multicopy-ite-current58-20261119/two-copy-circuit.svg)

Ancilla cleanup is an initial-zero-ancilla contract with arbitrary data
inputs. For identical reduced inputs, $\rho\otimes\rho$ commutes with $S$;
this observation does not make the right pass universally indispensable for
that reduced output. An output-specific simplification would need separate
operator/output checks and accounting before becoming a co-design result.

### Tree and exact reduced recurrence

The tree pairs equivalent cooling branches from disjoint subtrees. With
zero-based register labels, the default schedule is $U_{01}$ and $U_{23}$
in a disjoint first layer, then $U_{02}$. Two clean ancillas permit the
first-layer pair gates to run in parallel.

![Original register-level four-copy tree; the complete implementation has six wires](../../assets/generated/simulation/unitary-multicopy-ite-current58-20261119/four-copy-tree.svg)

Intermediate retained branches can be mixed and correlated with their own
unused histories. Their joint reduced input factorizes because the subtrees
are disjoint. For equal reduced inputs $\rho$, define

$$
a=e^{-i\varepsilon H}\rho e^{i\varepsilon H},\qquad
b=e^{i\varepsilon H}\rho e^{-i\varepsilon H}.
$$

The exact first-register recurrence is

$$\rho'=(a+b)/2-i(ab-ba)/2.$$

The small classical recurrence preserves the actual mixed reduced states.
It does not replace them with pure normalized ITE states, erase history
costs, or reduce the physical circuit's width. The full quantum tree retains
its histories until the specified final discard.

### Complexity and important variants

The implemented tree uses

$$
N_{\rm copies}=2^L,\qquad N_U=2^L-1,\qquad
W=n2^L+2^{L-1}.
$$

$W$ includes this implementation's parallel ancilla pool. The pool size is
an allocation choice, rather than a universal workspace lower bound. For
the local commuting family, actual elementary work is $O(n2^L)$ and the
unrouted parallel schedule has depth $O(nL)$, before rotation synthesis.
All $2^L$ input preparations remain charged.

The source's fixed-$\beta$ tree convergence is asymptotic. Translating
its Eq. (20) from full trace norm to this chapter's trace distance gives,
for $\|H\|>0$, the form

$$
D(\widetilde\rho_1^{(L)},\rho_\beta^{\rm ITE})
\le \frac{\beta\,\sigma_*(K^2)}{4L\|H\|}
\left(e^{4\beta\|H\|}-1\right)+O(L^{-2}),
$$

where $\sigma_*(K^2)$ is the maximum standard deviation of $K^2$ on the
ideal cooling trajectory's equal product inputs. The unspecified remainder
prevents treating the leading term as a finite-$L$ certificate. Its
coefficient can grow exponentially in $\beta\|H\|$; $H=0$ is handled directly
as unchanged evolution {cite:p}`multicopy_ite_schwartzman2026`.

The **hedge** schedule uses $2L$ copies and
$L(L+1)(2L+1)/6$ pair gates. Its convergence remains heuristic; it inherits
neither the tree's disjoint-input recurrence nor its theorem. Hedge,
forward-only phase tracking and noncommuting access have separately scoped
bounded constructions in the [variants page](multicopy-variants.md). The
hedge's overlapping histories require joint-state checks; noncommuting and
forward-only variants keep their own access approximation, frame and error
contracts. Postselection, virtual/measurement variants, thermal/Bell-input
extensions and arbitrary access beyond these bounded contracts remain
separate implementation work.

(unitary-multicopy-small-circuit)=
## Small circuit and complete output instruments

The default is $H=Z$, $|\psi_0\rangle=|+\rangle$, $\beta=1/2$,
$L=2$ and $\varepsilon=1/4$. It has four data copies and two ancillas:
**six wires**, with three full pair gates. The analytic ITE expectation is
$\langle Z\rangle_{\rm ITE}=-\tanh(1)$.

The source checks compare a full circuit statevector with the independent
reduced recurrence and normalized matrix ITE reference. A separate full
density-matrix check executes the retained-state reset channel. They report:

| Quantity | Bounded executed result |
|---|---:|
| Retained $Z_0$ | $-0.7447654169591318$ |
| Normalized ITE $Z_0$ | $-0.761594155955765$ |
| Trace distance to normalized ITE | $0.028720963185226673$ |
| Retained purity | $0.9532410213977027$ |
| Observable algorithm bias | $0.0168287389966$ |

The nonzero state error and purity below one are algorithm behavior, rather
than a failed check. For this example the actual ground population is about
$0.87238$; even the finite-time ideal ITE ground population is only
$1/(1+e^{-2})\approx0.88080$. An eigenstate input with zero ground overlap
is retained as a negative case: cooling does not create missing support.

The [retained-state trial](../../assets/generated/simulation/unitary-multicopy-ite-current58-20261119/retained-state-trial.qasm)
initially resets all six wires, prepares four copies, executes the full
tree, then resets the five nonretained wires. It contains **11 resets and
no measurement**. The first data wire remains a mixed quantum output;
the discarded histories and ancillas end in zero.

The [observable trial](../../assets/generated/simulation/unitary-multicopy-ite-current58-20261119/complete-observable.qasm)
initially resets all six, prepares and executes the same tree, measures
data bit zero, and resets all six. It contains **12 resets and one
measurement**. Its final reset destroys the quantum output because the
requested output is classical. Neither instrument postselects, rejects
trials, or applies amplification.

![Full six-wire observable trial including initialization, one data readout and final resets](../../assets/generated/simulation/unitary-multicopy-ite-current58-20261119/six-wire-observable-trial.svg)

The primitive exports preserve whole-circuit phases. The source verifier's
literal OpenQASM subset is distinct from a general importer round trip.
The [statevector record](../../assets/generated/simulation/unitary-multicopy-ite-current58-20261119/verification.json)
and [retained-channel record](../../assets/generated/simulation/unitary-multicopy-ite-current58-20261119/retained-state-verification.json)
keep these two checks separate.

(end-to-end-resource-analysis)=
## End-to-end resource and size analysis

The default prepared tree has 52 source operations at source depth 28.
Occupied-input-safe lowering gives 244 primitive operations at depth 107:

| Primitive | Count |
|---|---:|
| CX | 96 |
| H | 52 |
| $R_Z$ | 12 |
| T | 48 |
| T-dagger | 36 |

The 84 T/T-dagger gates arise from controlled-SWAP lowering. Of the twelve
$R_Z$ gates, six are fixed SWAP-encoding rotations at $\pm\pi/2$;
they are Clifford operations up to scalar phase. The other six are
Hamiltonian-evolution rotations at $\pm1/2$ radians. Finite synthesis of
those rotations is unexecuted. Any later folding of the fixed rotations
must preserve phase bookkeeping.

The source macro ledger includes four actual Hadamard copy preparations,
three pair gates, six SWAP exponentials, twelve controlled SWAPs, 24
ancilla Hadamards, six ancilla rotations and six evolution rotations.
Instrument reset/readout counts are added to the complete trial, rather
than inferred from the unitary tree alone.

At fixed $L$, $\beta$, $\omega$, $J$ and preparation, each pair uses $4n$
controlled SWAPs and eight encoding Hadamards. With both onsite and edge
couplings nonzero, it also uses $2(2n-1)$ evolution rotations and
$4(n-1)$ evolution CX gates. Generic application loading is outside this
implemented product-input family and is not assigned zero cost.

![System-size source ledger at fixed L=2; numerical rotations and unrestricted connectivity](../../assets/generated/simulation/unitary-multicopy-ite-current58-20261119/system-size-scaling.svg)

The producer requests materialized source rows at $n=1,2,4,8,16$ with
$L=2$, and $L=1,\ldots,6$ with $n=1$. Each saved row records source
generation and full-simulation status independently. The $L=8,16,32,64$
rows evaluate only the one-register reduced recurrence: they do not
materialize or simulate the full tree. At $L=16$, the formula requires
65,536 prepared copies and 98,304 allocated wires for $n=1$.

![Finite-layer trace-distance diagnostic and exponential copy cost; large layers use only reduced recurrence](../../assets/generated/simulation/unitary-multicopy-ite-current58-20261119/accuracy-copy-tradeoff.svg)

For the fixed one-qubit example, reduced-recurrence trace distance is about
$0.02872$ at $L=2$, $0.01862$ at $L=6$ and $0.00817$ at $L=16$.
These are numerical state diagnostics, not uniform error certificates or
full large-tree simulations. Individual observable biases need not decrease
monotonically with layer count.

### Sampling, synthesis and physical budgets

For ideal $\pm1$ outcomes, an additive sampling error $a$ and sampling
failure probability $\delta_s$ give

$$N=\left\lceil2\log(2/\delta_s)/a^2\right\rceil.$$

At $a=0.05$ and $\delta_s=0.01$, the workload has **4,239 fresh complete
trials**: 16,956 independently prepared copies, 12,717 pair gates, 50,868
initial/final resets and 4,239 measurements. The complete primitive ledger
is multiplied by these repetitions. No acceptance retries are hidden.

The seed-23018 ideal sampling diagnostic produces 3,694 ones and estimate
$-0.7428638829912715$, with observed sampling error about $0.001902$.
These are binomial samples from the computed circuit marginal, rather than
4,239 reexecuted gate streams or device shots. Combining the numerical
default bias with the sampling allocation gives $0.0668287389966$ as an
ideal target-error allowance. This uses the bounded circuit's measured
numerical bias; it supplies no uniform algorithm or hardware certificate.

The 4,239-trial ideal diagnostic above allocates no physical faults.
Algorithm approximation, floating-point/angle representation, coherent
synthesis, statistical error and physical failure require separate entries.
That source depth assumes unrestricted connectivity; long-range routing,
idle storage, factories, code distance, physical reset/readout and finite
synthesis costs remain excluded from the original current58 diagnostic.
Per-stage classical scheduling, compilation, reference calculations and
inference timing are unmeasured in that packet. The separate projection
below adds its specified line-routing and physical-model costs under a
conditional synthesis-cost hypothesis.

Actual arbitrary-angle synthesis and a fully checked physical implementation
remain pending. The preserved subsection below separately allocates
**4,242 complete trials** for the original current58 classical-observable
task and projects a frozen serialized surface-code scenario under empirical
synthesis-cost hypotheses. Retained-state delivery, V6 variants and generic
input loading need their own physical budgets. Keep the input, output,
accuracy, success and physical scenario fixed before comparing alternatives.
The [future physical contract](../../assets/generated/simulation/unitary-multicopy-ite-current58-20261119/future-physical-contract.json)
retains the original pending native and physical work. The new conditional
allocation preserves that record and supplies no new hardware validation.

(baseline-original-current58-mcite-conditional-resource)=
:::{note} Preserved original-source baseline

This subsection prices the original current58 cooling-tree source, H=sum Z, beta=1/2 and prepared plus inputs. Its captured
source is `e846d2eb13a811680aad72554bec040fcab5623dffeedf6101cd8ba573b0b739` in the v5 source/model packet.
The numerical tables and refusals belong to that source and complete
classical-observable task. Later broader variants have separate input,
output and resource contracts.
:::

### Conditional surface-code cost at matched observable accuracy

This preserved resource intake uses the original current58 cooling-tree source
and its **classical observable instrument**. It holds
$H=\sum_{q=0}^{n-1}Z_q$ ($\omega=1,J=0$), $\beta=1/2$ and actual
$|+\rangle^{\otimes n}$ preparation fixed. Both whole-register SWAP
passes, forward/backward evolution and all independent input copies remain
in the circuit. The protocol and exact package have their existing credits
{cite:p}`multicopy_ite_schwartzman2026,multicopy_ite_qiskit262`.

The task is to estimate the target normalized-ITE $Z_0$ expectation within
absolute error $0.1$, with declared failure ceiling $0.02$. A trial prepares
and executes the entire tree, measures bit zero, then resets every source
wire. There is no postselection or accepted-trial discount. The target is
finite-imaginary-time pure-state ITE, rather than a Gibbs or
general ground-state preparation promise.

Fixed $L=2$ is not a matched-accuracy scaling family. The independent
classical reference finds $Z_0$ bias $0.0168287389966$ at $n=1$, but
$0.2136886359$ at $n=2$. The latter already exceeds $0.1$, and the fixed
$n=4,8,16$ requests also fail the bias test. Those requests are retained as
accuracy refusals before a resource price is assigned.

The reference uses permutation symmetry: the plus input and $H=\sum Z$
stay in $n+1$ Dicke components, and $Z_0$ has the same expectation as
$\sum Z/n$. Its mixed-state recurrence is independently checked against
full small-data density recurrence. This is a classical calculation of the
reduced output, not a simulation of $n2^L$ quantum registers. Its numerical
bias is not a uniform formal or interval error certificate.

The adjusted requests select the first $L\in\{2,\ldots,64\}$ for which the
independent numerical bias plus $0.0005$ realization padding, $0.01$
synthesis-output allowance and $0.05$ sampling radius is at most $0.1$.
The underlying numerical and synthesis-error allowances remain assumptions;
meeting this test creates a conditional budget.

| $n$ | Selected layers $L$ | Required copies $2^L$ | Required source wires $n2^L+2^{L-1}$ | Outcome |
|---:|---:|---:|---:|---|
| 1 | 2 | 4 | 6 | Source and conditional model constructed |
| 2 | 5 | 32 | 80 | Source and conditional model constructed |
| 4 | 10 | 1,024 | 4,608 | Exceeds 128-wire materialization cap |
| 8 | 23 | 8,388,608 | 71,303,168 | Exceeds 128-wire materialization cap |
| 16 | 49 | 562,949,953,421,312 | 9,288,674,231,451,648 | Exceeds 128-wire materialization cap |

The adjusted $n=2,L=5$ bias is $0.0235688035138$, giving a total conditional
output allowance $0.0840688035138$. Its actual line-routed source has
**256,299 primitives** per full trial. The source's original limits of
128 wires, 25,000 source operations and 250,000 lowered primitives remain
separate from the added 500,000-routed-operation cap. The larger adjusted
rows are descriptors and classical-reference selections only. No quantum
source or physical price is materialized for them.

Each priced case uses **4,242 fresh complete trials**. The exact conservative
sampling certificate checks $2/(801/800)^{4242}\leq0.01$ for $\pm1$
outcomes and radius $0.05$, with independent identically distributed
outcomes as a premise. This slightly more conservative allocation is
separate from the current58 packet's 4,239-shot ideal-law diagnostic.
Physical-fault and factory-unavailability reserves are $0.0025$ each.

| Priced case | Source wires | Routed primitives per trial | Copies across all trials | Pair gates across all trials |
|---|---:|---:|---:|---:|
| $n=1,L=2$ | 6 | 929 | 16,968 | 12,726 |
| $n=2,L=5$ | 80 | 256,299 | 135,744 | 131,502 |

The frozen physical model is the serialized reset-aware instrument scenario,
distinct from the static Grover/PSSPC model. It reserves $4W-1$ logical
patches for source width $W$, at $2d^2-1$ physical qubits per patch, plus
one retained factory. All workspace startup, copy preparation, both SWAP
passes, literal line routing, final cleanup, readout/controller actions,
T transport/injection and idle exposure during factory waits are charged.
Its profile keeps the $1\,\mu\mathrm{s}$ cycle, $100\,\mathrm{ns}$
gate/initialization, $500\,\mathrm{ns}$ measurement and
$10\,\mu\mathrm{s}$ controller reaction fixed. QDK 1.34.0 supplies the
previously retained factory reports; this projection performs no new
QDK estimation {cite:p}`resource_qdk_134,resource_litinski_2019,resource_horsman_2012`.

Arbitrary rotations use the empirical PSSPC mixed-fallback mean T-cost fit
identified in [arXiv:2203.10064, Table 1](https://arxiv.org/abs/2203.10064).
The fit's scalar is not a proved operator bound. An explicit hypothetical
Clifford overhead is added, and all projected T demand is priced as T-dagger.
The saved $1\times,2\times,4\times$ demand scenarios retain higher-cost
sensitivity. Exact binary64 nominal quarter-turn matches produce literal
T/S/Z words with scalar-phase accounting and a rational $\pi$ discrepancy
bound. Remaining arbitrary rotations are unsynthesized: the model is neither
actual arbitrary-angle word generation nor a worst-case synthesis bound.

Minimum-area retained points under the $1\times$ T-demand assumption are:

| Case | Physical error $p$ | Distance $d$ | Physical qubits | Conditional complete runtime (s) |
|---|---:|---:|---:|---:|
| $n=1,L=2$ | $10^{-4}$ | 15 | 162,987 | $3.76264\times10^3$ |
| $n=1,L=2$ | $10^{-3}$ | 25 | 478,367 | $5.46088\times10^3$ |
| $n=2,L=5$ | $10^{-4}$ | 15 | 295,891 | $6.60990\times10^5$ |
| $n=2,L=5$ | $10^{-3}$ | — | No retained feasible candidate | — |

The fourteen retained calibrations contain distances $11,15$ at
$p=10^{-4}$ and $25,29,31$ at $p=10^{-3}$. Missing distances remain
unavailable; the configured maximum of $49$ does not supply a calibration.
One machine and a global exact-rational retry cap serve all trials.
Unavailable catalog points are kept as such rather than interpolated.

These runtimes are the capped complete trial/factory duration given fixed
hypothetical T demand, rounded to seconds. They include the specified
bounded readout scan/count/controller operations. Offline source generation,
reference calculation and resource arithmetic have separate host-wall-time
records; generic application loading and unprovided external I/O latency
are outside this product-input task.

The [case plan](../../downloads/baseline-instrument-v5/case-plan.json),
[study](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/downloads/baseline-instrument-v5/study.json),
[Pareto and sensitivity rows](../../downloads/baseline-instrument-v5/pareto.csv)
and [source/model archive](../../downloads/baseline-instrument-v5/packet.zip)
retain fixed-$L$ accuracy failures and adjusted width refusals. The
[scaling figure](../../downloads/baseline-instrument-v5/scaling.svg)
must identify the priced $L=2$ and $L=5$ points; joining them does not make
them a fixed-layer curve. Saved verification checks captured source and
model arithmetic, without rerunning a large quantum tree or native synthesis.

This allocation prices the classical observable instrument. Retained-state
delivery, tomography, hedge, forward-only, noncommuting access, thermal
extensions and general loading need their own circuits and budgets.
Keep coefficients, preparation, output/error/success targets and the
physical scenario frozen before comparing alternatives. No hardware
confidence, full ground-state guarantee or Lean correspondence is added.

(verification-and-formalization)=
## Reproduction, classical simulation and formalization

### Current and historical evidence

The [current 58-member packet](../../assets/generated/simulation/unitary-multicopy-ite-current58-20261119/download.zip) records the
canonical producer identity and explicit source-layout policy. Its manifest
and archive are separately bound; 56 payloads plus the manifest and archive
make 58 served files. The ZIP contains 57 members because it does not contain
itself. The [producer execution record](../../assets/generated/simulation/unitary-multicopy-ite-current58-producer-20261119.json) binds the original
19 input hashes and the bounded CPU run; it makes no commit-inclusion,
kernel, synthesis, physical or formal claim.

The [historical 51-member packet](../../assets/generated/simulation/unitary-multicopy-ite/download.zip) retains its
14 source snapshots and original manifest/archive. Run its captured reader
for historical verification, and use the current reader for the current
packet. The readers are distinct; a current source-layout checker cannot
silently relabel the historical packet.

The editable article and packet-test resolver now have separate current
source roles. Their new bytes do not replace the captured article or test
inside either immutable archive. The first current packet was generated
before these presentation/test-bootstrap updates; its original 19 input
bytes stay intact. Current executable core, producer, layout, literal exporter
and dependency bytes continue to be checked separately.

For the public code bundle, the packet tests discover the shipped current
directory. A missing packet fails instead of skipping. From the immutable
current packet's captured `source/` directory, select its own public parent
explicitly, so the original captured fixture also runs without private staging:

```bash
MULTICOPY_PACKET_ROOT=.. python -m pytest -c pytest.ini tests/test_multicopy_packet_verifier.py
```

This command checks captured source/evidence. A fresh producer run remains
a separate operation. The global public code bundle supplies the updated
no-skip bootstrap and both immutable evidence directories.


The [notebook](../../notebooks/unitary_multicopy_ite.ipynb) supplies editable
small parameters, both instrument checks, full observable circuit drawing,
logical resources, ideal sampling and bounded recurrence controls. Optional
widgets require a running Python kernel. Reading the prebuilt static book
does not require a server backend.

From a downloaded source bundle, use Python 3.12 with the included lock and
invoke the producer with a **new** output directory:

```bash
python -m pytest -c pytest.ini tests/test_unitary_multicopy_ite.py
python scripts/generate_multicopy_ite.py --output /tmp/multicopy-fresh --source-commit BASE_COMMIT
python scripts/check_multicopy_packet.py /tmp/multicopy-fresh
```

Replace `BASE_COMMIT` with the exact forty-character source commit in the
packet record. The producer records exact source bytes separately from the
commit of the private development checkout; an unpacked bundle contains no
Git metadata. Saved membership, hashes and ZIP verification do not rerun
the scientific computation.

Parameter admission allows 1–16 data qubits and 1–64 layers, with bounded
rational coefficients. Circuit materialization independently stops at
128 wires, 25,000 source operations and 250,000 primitives. Full statevector
checks stop at twelve wires, full retained-channel density checks at ten,
dense data references at four qubits. The source tests compare full pair
operators through seven wires; this describes tested coverage, rather than
an independently enforced operator-simulation API cap. The notebook's
optional complete-instrument controls stay at one data qubit and one or
two layers, and run only when their manual button is pressed. A valid
`Config` descriptor can still be refused by the generator or a particular
simulator's separate caps.

Qiskit core 2.6.2 supplies actual circuit construction, lowering and bounded
simulation under Apache-2.0 {cite:p}`multicopy_ite_qiskit262`.
The original module and figures are MIT work. NumPy 2.5.4, SciPy 1.18.1
and Matplotlib 3.11.2 supply the locked array/reference and plotting tools.
The project's phase-safe exporter is reused; no upstream multi-copy
algorithm repository or immutable implementation revision has been adopted.
The paper is credited as the protocol source, with original explanations
and circuit figures here.

No Lean proof, proof-toolchain run or Python-to-formal implementation
correspondence has been reproduced. Small operator, statevector,
density-matrix and analytic comparisons have their stated numerical scopes;
they do not constitute a formal theorem for the implementation.

## References

```{bibliography}
```
