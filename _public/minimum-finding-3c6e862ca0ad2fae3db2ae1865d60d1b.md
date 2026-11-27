---
title: "Minimum and maximum finding"
description: "A coherent table lookup and comparator inside a bounded adaptive quantum extremum finder."
---

## Motivation and intuition

Grover search can find an item better than a current candidate without knowing
how many improvements exist. Repeating that search while retaining each better
candidate turns marked-item search into minimum finding
{cite:p}`extremum_durr_hoyer_1996,extremum_boyer_1996`.
The threshold changes classically; the quantum circuit contains the actual
value lookup, comparison, phase marking and uncomputation.

Our input is an explicitly supplied table of $N=2^n$ nonnegative $b$-bit
integers. Equal values are ordered by index, so the minimum is unique. Maximum
finding reverses the value comparison and retains the same index tie-break.
Reading this whole classical table already permits a classical linear scan.
The example therefore demonstrates the algorithm and its costs, with no
input-loading or physical-advantage claim.

:::{note} Executed scope
The fixed table $(3,1,0,2)$ has eight circuit wires. Original literal
Clifford+T circuits, an exact rational reference and the adaptive controller
have executed bounded checks. The recorded seed-7 runs return minimum index
2/value 0 and maximum index0/value 3. Every initial, uniform-pretest and Grover
readout is retained and charged. These are modeled ideal Born records from
CPU simulation, not hardware shots. Larger QASM exports are generation only.
A separate conditional surface-code workload model has executed. Hardware
fault tolerance and a mechanized proof have not been reproduced.
:::

## Fundamental algorithm and supported confidence

Prepare and measure a uniform initial index. Given current index $y$, mark

$$f(x)<f(y)\quad\text{or}\quad [f(x)=f(y)\text{ and }x<y].$$

Each stage first draws and verifies a fresh uniform candidate. After a failed
pretest, choose $j$ uniformly from $0,\ldots,\lceil s\rceil-1$, prepare another
uniform state, apply $j$ Grover iterations, and verify its measured index.
Retain an improvement and set $s=1$; otherwise increase the **exact rational**
span by $6/5$, capped at $\lceil\sqrt N\rceil$.
Neither controller step calls the exhaustive optimum or rank reference.

One comparison/verification unit counts a complete comparison phase oracle
or a classical value query. A comparison oracle contains two actual quantum
value lookups. Preparation and measurement are charged separately in the
primitive ledger. We reserve

$$B(N)=\lceil264\sqrt N+2\rceil$$

units per independent run and stop before a pending trial would exceed that
budget. The integer implementation rounds this expression using an integer
square root, without floating-point budget admission.

The following conservative derivation applies to this uniform-pretest variant,
separately from the sharper constants of the original minimum-finding paper.
For $M$ better items, let $\sin^2\theta=M/N$. The average marked probability is

$$\bar p_q=\tfrac12-\frac{\sin(4q\theta)}{4q\sin(2\theta)}.$$

If $M\le N/2$, a span $s\ge1/\sin(2\theta)$ gives $q=\lceil s\rceil$
and $\bar p_q\ge1/4$. The geometric span costs at most
$16/\sin(2\theta)$ units before that threshold and
$28/\sin(2\theta)$ in expectation afterwards. If $M>N/2$, the uniform
pretest succeeds with probability at least $1/2$ and costs at most $6.5$
units in expectation. Thus finding an improvement costs at most
$44\sqrt{N/M}$ units in either case.

Conditional on an improvement, each lower rank is equally likely. Starting
uniformly, rank $r$ is visited with probability $1/(r+1)$. Consequently the
expected work until the unique best rank is first encountered is at most

$$1+44\sqrt N\sum_{r\ge1}\frac1{(r+1)\sqrt r}
\le1+132\sqrt N.$$

Markov's inequality at $B(N)$ gives failure at most $1/2$. Retaining the best
of $c$ independent runs gives failure at most $2^{-c}$. The default total
failure target is 0.05: five runs allocate an ideal bound 0.03125 within the
algorithm's 0.045 allowance; 0.005 is allocated to the conditional physical
and factory model below.
This is a mathematical ideal-gate bound, not a hardware guarantee. Custom
smaller budgets receive no transferred bound.

## Actual circuit and oracle

The source implements

$$U_f|x,v\rangle=|x,v\mathbin{\mathrm{xor}}f(x)\rangle.$$

Each nonzero word uses a literal equality conjunction on the index, CX gates
to its value bits and the inverse conjunction. A constant comparator toggles
a clean flag using disjoint binary-prefix predicates for the strict value
comparison and index tie-break. Z phases that flag, then the entire comparator
and lookup are uncomputed. There is no opaque arithmetic, Initialize or dense
unitary operation in the execution stream.

Grover's diffuser is $D=2|s\rangle\langle s|-I$. The source retains the global
minus sign needed to turn the usual zero-state phase construction into this
positive reflection. Independent complex-operator tests reject the opposite
sign. No transpiler assumes that occupied data wires are zero; every Toffoli
is expanded into the literal seven-T/six-CX circuit.
Exports add an explicit OpenQASM3 `gphase` statement for a nonzero numeric
circuit phase, preserving its relative-phase meaning if later controlled
{cite:p}`extremum_openqasm3_gphase`. A bounded serialization regression
checks this phase; no general QASM-import round-trip is claimed.

![Actual stage grouping; all boxes expand into the published literal primitives](../../assets/generated/optimization/extremum-finding/circuit.svg)

The grouped display represents the actual [complete measured trial](../../assets/generated/optimization/extremum-finding/complete-trial.qasm).
Its [comparison oracle](../../assets/generated/optimization/extremum-finding/comparison-oracle.qasm)
and [lookup](../../assets/generated/optimization/extremum-finding/literal-lookup.qasm)
remain fully expanded.

![Literal seven-T Toffoli used by clean conjunctions](../../assets/generated/optimization/extremum-finding/literal-toffoli.svg)

## Independent checks and empirical record

The independent reference starts scaled good and bad amplitudes at $g=b=1$.
For $r=M/N$, each iteration updates

$$g'=(1-2r)g+2(1-r)b,\qquad b'=-2rg+(1-2r)b.$$

All values are exact fractions, and $rg^2+(1-r)b^2=1$ is checked. A separate
rank-process propagation includes the random span choice, uniform pretests,
every failed trial, budget truncation and adaptive rank updates. Tests compare
the **whole finite output law** against propagation using the actual quantum
kernel probabilities, rather than just comparing one successful return.

The default generator records maximum actual/reference probability-entry
error $5.56\times10^{-16}$. Its exact finite one-run rank failure is approximately
$3.96\times10^{-124}$ for this very conservative $B(4)=530$ budget; this
fixed-size value is separate from the uniform $1/2$ bound above.

| Seed-7 recorded method | Measured preparations | Phase-oracle calls | Classical value queries | Literal primitives | Return |
|---|---:|---:|---:|---:|---|
| Minimum, five runs |2139|511|2139|199054|index2, value 0|
| Maximum, five runs |2119|530|2119|150502|index0, value 3|

![Every modeled readout, including unsuccessful trials](../../assets/generated/optimization/extremum-finding/modeled-readouts.svg)

The two [complete minimum](../../assets/generated/optimization/extremum-finding/minimum-run.json)
and [maximum](../../assets/generated/optimization/extremum-finding/maximum-run.json)
records preserve all trials and exact references. Ninety-six focused tests
passed, including dirty-value XOR loading, clean workspaces, occupied-index
reflection, dirty-input reset, equal-value ties, boundaries and refusal paths.
Resource tests also reject altered controller histories, input hashes,
source snapshots and failure allocations. Numerical checks are not a
mechanized proof.

## End-to-end size and fault-tolerant accounting

The actual register uses $n+b+2+\max(n+b-2,0)$ wires: index, value,
comparison/lookup flags and clean conjunction work. This explicit table lookup
costs $O(N(n+b))$ gates; the binary comparator adds $O((n+b)^2)$.
Five independent budgeted runs therefore have a conservative source bound

$$O\!\left(c\sqrt N\,[N(n+b)+(n+b)^2]\right),$$

plus $O(Nb)$ classical table loading and $O(c\sqrt N)$ classical value
queries, decisions and complete preparations/readouts. The bound includes
unsuccessful attempts. The records also give a componentwise primitive upper
envelope across every possible threshold, so provisioning need not assume
that a favorable observed path repeats. The complete source is Clifford+T;
its continuous-angle synthesis count is zero.

The [size study](../../assets/generated/optimization/extremum-finding/scaling.json)
exports actual one-iterate sources from one through eight index bits, with
value width matched to index width. Every size row is generation only; it is
not a successful large minimum-finding experiment. The separate materializer
accepts up to 2048 table entries,16 value bits and 64 total wires, subject to
500000 literal operations. Statevector validation stops at 12 total wires.
The exact rank reference stops at 16 items,1200 budget units and 100000 states.

### Conditional surface-code model and adaptive provisioning

Every reachable $(y,j)$ kernel of the default policy is actually routed to
Clifford+T, with `qubits_initially_zero=False`. Full complex operators on
occupied data are compared without fitting a global phase; final qubit-to-
classical mappings are included in the full readout-law comparison. The
largest operator-entry error is $6.28\times10^{-16}$ and the readout-entry
error is zero. All sixteen minimum/maximum fixed kernels are exported in the
[resource bundle](../../assets/generated/optimization/extremum-resources-20261118/README.md).

The model uses the existing serialized instrument equations and a restricted
hash-pinned catalog of retained QDK factory calibrations
{cite:p}`resource_qdk_134`. Surface-code and lattice-surgery papers supply
background, rather than a hardware certificate for these particular macro
schedules {cite:p}`resource_litinski_2019,resource_horsman_2012`.
This producer does not execute a new native QDK query. It preserves the
separate frozen Grover/PSSPC baseline.

Each physical point uses one common distance, factory and retry cap for the
whole workload. The retained-path model prices all recorded successful and
failed attempts **retrospectively**; its optimum is not a machine selected
before unknown measurements. The prior model covers every possible adaptive
circuit path under the declared budget and classical slot scenario.

Let $C_0$ be the actual compiled zero-iterate event counts, and choose a
componentwise $Q_{\max}$ with $C(y,j)\le C_0+jQ_{\max}$ for every reachable
kernel. Since the number of attempts and the total iteration count are each
at most $U=cB$, their complete quantum counts are bounded by
$U(C_0+Q_{\max})$. This is an event envelope, not a realized circuit. It
reserves reset, preparation and readout on every attempt; the physical
model adds workspace initialization and trial dispatch once per reservation.

Classical verification and threshold/budget/selection work reserve
$U[4(n+b)+16]+(c-1)[2(n+b)+4]$ bit-operation slots under an **explicit
controller scenario**. This is not a derived classical-network upper bound:
an addressable table-memory and random-number implementation has not been
priced. Offline table/circuit compilation is also excluded. These exclusions
qualify the physical results; the recorded Python wall time is not quantum
runtime or measured controller latency.

For physical error $10^{-4}$, a 100 ns physical gate, 500 ns physical
measurement, 1 μs code cycle and 10 μs controller slot, the points minimizing
physical qubit seconds **within the retained catalog** are:

| Complete workload | Reserved attempts | Data distance | Physical qubits | Time (s) | Qubit seconds |
|---|---:|---:|---:|---:|---:|
| Minimum retained path, retrospective | 2139 | 11 | 12291 | 424.355 | $5.216\times10^6$ |
| Maximum retained path, retrospective | 2119 | 11 | 12291 | 294.509 | $3.620\times10^6$ |
| Minimum prior all-path envelope | 2650 | 15 | 166579 | 4886.255 | $8.139\times10^8$ |
| Maximum prior all-path envelope | 2650 | 15 | 166579 | 5092.669 | $8.483\times10^8$ |

![Conditional retained-path and prior Pareto points](../../assets/generated/optimization/extremum-resources-20261118/conditional-pareto.svg)

The declared 0.005 physical allocation splits into 0.0025 for modeled physical
faults and 0.0025 for factory unavailability. Adding it to the ideal algorithm
bound gives 0.03625, below the requested 0.05, **conditional on the recorded
physical scenarios**. Reset/readout errors, T injection and transport,
factory retries, idle data/workspace exposure and declared controller slots
are charged. Factory/data layout certification and measured controller/decoder
throughput remain unavailable. These very conservative table costs establish
no quantum advantage.

The [prior size study](../../assets/generated/optimization/extremum-resources-20261118/prior-size-study.json)
compiles every reachable source class for $n=1,2,3$, with $b=n$, fixed failure
target and five runs. These are generation/accounting rows, with no larger
quantum-output or dense-operator check. Minimum prior qubit seconds are
$9.007\times10^5$, $8.139\times10^8$ and $7.223\times10^9$, respectively;
discrete changes reflect the restricted factory catalog as well as the
growing workload. At $n=4$, 64 reachable classes exceed the explicit
32-class resource bound, so both rows refuse before circuit materialization.
No larger physical value is extrapolated.

![Generation-only prior physical size models](../../assets/generated/optimization/extremum-resources-20261118/conditional-prior-size.svg)

The complete [minimum](../../assets/generated/optimization/extremum-resources-20261118/minimum/complete-resource-report.json)
and [maximum](../../assets/generated/optimization/extremum-resources-20261118/maximum/complete-resource-report.json)
reports retain the common-machine ledgers, actual kernel checks and prior
envelopes. Their [environment](../../assets/generated/optimization/extremum-resources-20261118/environment.json)
records exact local code, ideal-record and factory-calibration hashes;
source/calibration bytes are checked unchanged during the producer and their
initial snapshots are exported.

## Reproduce and inspect

```bash
python scripts/generate_extremum_finding.py --output-dir fresh-extremum-output
python scripts/generate_extremum_resources.py --output-dir fresh-extremum-resources
pytest tests/test_extremum_finding.py tests/test_extremum_resources.py
```

The [notebook](../../notebooks/extremum_finding.ipynb),
[source/provenance](../../assets/generated/optimization/extremum-finding/provenance.json),
[original implementation](../../assets/generated/optimization/extremum-finding/extremum_finding.py)
and [generation script](../../assets/generated/optimization/extremum-finding/generate_extremum_finding.py)
use locked Python 3.12, Qiskit 2.6.2 (Apache-2.0) and NumPy 2.5.4 (BSD-3-Clause).
The algorithm, oracle, exact reference and figures are original MIT code
{cite:p}`extremum_qiskit_262`. No external minimum-finding code or formal proof
has been adopted. The [verification appendix](../../verification.md) describes
the broader proof-availability distinctions.
