---
title: "Continuous-time marked hypercube search"
description: "An explicit equality-phase oracle, digital driver evolution, independent finite references and complete measured-trial accounting."
downloads:
  - file: ../../notebooks/quantum_walks_ct_search.ipynb
    title: "Executable continuous-time search notebook"
  - file: ../../assets/generated/openquantum-code.zip
    title: "Implementation, generator and tests"
---

## Motivation and intuition

The [unmarked hypercube walk](continuous-time.md) is a product of independent
qubit rotations. A marked-vertex potential changes that evolution: amplitudes
which revisit the supplied vertex acquire a different phase and can reinforce
its eventual readout. Continuous-time spatial search is an important quantum
walk family {cite:p}`walk_search_childs_goldstone2004`. This implementation
exposes the marking circuit and the cost of digitizing the evolution.

:::{note} Executed and conditional scope

The fixed three-position-bit example has actual preparation, an equality-phase
oracle, clean-work uncomputation and all five terminal measurements. Its ideal
state, clean-work operator and literal Clifford/rotation lowering have passed
independent checks. Separate generated size rows reach 32 position bits;
quantum-circuit validation remains bounded. Arbitrary rotations are
unsynthesized in these source records. Physical scheduling and the optional
surface-code synthesis model retain their stated conditions. A separate
complete-instrument record now contains actual Clifford+T words, a small
compiled-state replay and conditional physical accounting.

The constructor knows the supplied mark. This is an inspectable predicate,
with a small classical symmetry model; it is not an unknown-database benchmark
or an optimization-advantage experiment.
:::

## Fundamental algorithm and complexity

Let $N=2^n$ and $A=\sum_{j=0}^{n-1}X_j$ be the hypercube adjacency. The stated
Hamiltonian is

$$H=-\gamma A-P_m,\qquad P_m=|m\rangle\langle m|.$$

All position wires are reset and then prepared in the uniform state by $n$
Hadamards. The $n-1$ work wires are reset to zero. Our fixed $\gamma=1/n$ and
$T=\pi\sqrt N/2$ are prescribed teaching parameters; they are not a claim of
optimal finite-$n$ tuning. The cited continuous-time algorithm's search scaling
requires appropriate tuning and its own model assumptions. It does not price
our explicit digital circuit.

The input formulas are evaluated once to stored binary floating-point values.
The implemented Hamiltonian and the bounds below treat those represented
$T$ and $\gamma$ values as their exact input reals, rather than claiming exact
transcendental or rational parameter preparation on a processor.

For $L$ slices, $\Delta=T/L$, use the symmetric step

$$V_\Delta=e^{+i\gamma\Delta A/2}\,e^{+i\Delta P_m}\,
 e^{+i\gamma\Delta A/2},\qquad U_L=V_\Delta^L.$$

The chronological driver-half, oracle and driver-half operations match this
expression because the two boundary factors are equal. Each driver half uses
$R_X(-\gamma\Delta)$ on every position bit. Adjacent halves merge into
$R_X(-2\gamma\Delta)$, leaving exactly $n(L+1)$ driver rotations.

The equality oracle first X-masks every zero bit of $m$. A CCX conjunction
chain computes whether all position bits are one, applies $P(\Delta)$ to the
last flag, reverses every CCX and restores the X masks. Its clean-work action is
$e^{+i\Delta P_m}$. For $n\ge2$ each oracle contains $2(n-1)$ CCX gates,
$2(n-\operatorname{popcount}(m))$ X gates and one phase rotation. The single-bit
case applies that phase directly. The work outcomes are retained, not
postselected.

Each CCX is additionally lowered to an explicit six-CX, seven-T/T† sequence.
$R_X(\theta)=H R_Z(\theta)H$ and
$P(\theta)=e^{i\theta/2}R_Z(\theta)$ complete the lowering. Its scalar phase is
retained internally and checked without a global-phase fit. The source QASM
keeps explicit P gates; the primitive exporter can omit the separately recorded
scalar and must not be silently reused as a phase-preserving controlled oracle.

### Digital error and the query distinction

Writing $a=n\gamma$, the nested-commutator Strang estimate gives

$$\|U_L-e^{-iTH}\|\le
\min\!\left(2,\frac{T^3(a^2+2a)}{6L^2}\right)=b_L.$$

Here $\|\gamma A\|=a$, $\|P_m\|=1$,
$\|[A_0,[A_0,P_m]]\|\le4a^2$ and
$\|[P_m,[A_0,P_m]]\|\le4a$, with $A_0=\gamma A$.
The symmetric-product bound charges the two nested commutators with
coefficients $1/24$ and $1/12$, then sums $L$ unitary steps
{cite:p}`sim_strang_1968,sim_trotter_error_2021`.
The fixed-event probability bias is at most $\min(1,2b_L)$. This bound concerns
ideal digital evolution, separately from rotation synthesis, sampling and
physical faults.

The generator additionally charges representation of its RX and phase angles.
It interprets the stored input floats as exact dyadic reals, subtracts each
emitted angle from its rational ideal using exact fractions, and applies the
$1/2$-Lipschitz RX and $1$-Lipschitz marked-phase bounds. The summed result is
rounded upward before it joins $b_L$; their positive sum is rounded upward too.
It is independent of the floating-point
matrix-reference tolerance and of the later gate-synthesis allowance.

For fixed $a$ and requested operator error $\epsilon_U$, this conservative
construction needs $L=O(T^{3/2}/\sqrt{\epsilon_U})$ and $O(nL)$ source work.
Substituting a $\sqrt N$ continuous-time scale yields an $N^{3/4}$ digital-slice
dependence under this bound. An ideal continuous-time query statement therefore
does not establish a $\sqrt N$ gate count for these Trotter circuits. More
efficient Hamiltonian access is a separate comparison.

## Small actual circuit

The fixed input is $n=3,m=0,\gamma=1/3,T=\pi\sqrt8/2,L=128$, with five wires.
The original diagram includes initialization, uniform preparation and **one**
actual slice at $\Delta=T/128$, followed by illustrative readout. The complete
trial export contains all 128 slices and every terminal readout.

![Actual resets, H preparation, driver rotations, equality-phase compute/uncompute and readout for one slice.](../../assets/generated/quantum-walks/continuous-search/one-slice-circuit.svg)

The checked marked probability is **0.801173919693**. Independent continuous
evolution gives **0.801169620475**. The digital operator discrepancy is about
$1.15626\times10^{-4}$, below the conservative $b_L=0.00267636$. The largest
source/reference amplitude residual is approximately $1.16\times10^{-14}$;
the full literal lowering residual is $2.71\times10^{-13}$. Recorded work
leakage is zero. These are finite numerical checks with declared tolerance
$2\times10^{-11}$, not synthesis or hardware certificates.

![Continuous and digital marked probabilities at fixed gamma; the prescribed circuit is checked at its fixed T.](../../assets/generated/quantum-walks/continuous-search/probability-time.svg)

The scan is diagnostic. The displayed parameters were fixed before it;
success is not assumed monotone with time or identical at another size.

## Independent classical simulation and verification

One reference constructs every bit-flip edge directly and exponentiates its
$2^n\times2^n$ Hamiltonian. A second uses Hamming-distance shells about the
mark. In the normalized shell basis its only driver entries are

$$D_{k,k+1}=D_{k+1,k}=-\gamma\sqrt{(k+1)(n-k)},$$

with a $-1$ marked potential at shell zero and initial amplitudes
$\sqrt{\binom nk/N}$. This independent $(n+1)$-dimensional classical model
checks complex amplitudes after unfolding each shell into its individual
vertices. It also supports a bounded digital quotient reference. Its efficient
classical simulation is a property of this known, symmetric example.

The checker compares the full clean-work operator block, all prepared
amplitudes and the position marginal obtained by summing **every** work
outcome. It additionally compares the entire source and literal-lowered
operators, including their phase. Tests cover every clean-input basis column
for multiple marks, bit order, work leakage, independent Toffoli permutations,
phase/driver identities, incorrect references, Strang refinement and separate
materialization/checker limits.

No Lean proof is integrated for this implementation. The mathematical bounds
and numerical checks have distinct scope; a mechanized circuit theorem would
require a reproduced toolchain and an explicit link to these gates.

## End-to-end resource analysis

### Full measured trials and two output tasks

For $n\ge2$, logical width is $2n-1$. A nonzero-time trial has $n$ preparation H,
$n(L+1)$ RX, $L$ P, $2(n-1)L$ CCX and
$2(n-\operatorname{popcount}(m))L$ X gates. It initializes and measures all
$2n-1$ wires. The canonical trial contains **1,808 source instructions**.
The literal Clifford/rotation form contains **9,750 instructions**, including
**3,584 exact Toffoli T/T† states** and **515 unsynthesized RZ rotations**.
Its dependency depth is a circuit property, not a routed hardware runtime.

One output task estimates the fixed marked-event mean. Hoeffding with sampling
error .03 and failure .005 requires **3,329** independent complete trials.
The algorithmic probability allowance is $2b_L\simeq0.00535272$; a separate
conditional synthesis allowance .005 gives total absolute target
**0.04035272**. Physical-fault allowance .005 spans all trials. It is not an
additional coherent bias term.

The complete mean ledger consequently already charges **11,931,136** Toffoli
T/T† states, before arbitrary-rotation synthesis, and **16,645** initial resets
and **16,645** readouts. Compilation, parameter selection and comparison of
each returned $n$-bit position with $m$ are classical work; their latency and
communication remain unmeasured.

The supplied decoder explicitly evaluates every data-bit equality and combines
them without early exit. Its $n$ comparisons and $n-1$ ANDs give $2n-1$ Boolean
operations per measured outcome, ignoring work values without postselection.
The ledger records these controller operations separately from quantum gates;
an assumed controller dispatch time is a model input, not a CPU timing result.

A separate ideal at-least-one-mark task requires **three** complete trials at
the recorded ideal probability, yielding about **0.992140** success. It has a
different ledger from the mean-estimation task. It is conditional on the
floating ideal probability and independent repetitions; it is not a
whole-hardware confidence certificate. The generator also makes one seeded
classical multinomial draw from the checked marginal, explicitly labeled as
classical simulated readout rather than quantum shots.

The separate conditional **digital-search** contract splits random search
failure .005 from whole-run physical faults .005. Subtracting a .005 synthesis
probability margin and the numerical $2\times10^{-11}$ guard from the fixed
digital probability gives approximately .796174; four complete trials then
have conditional success above .99. This calculation assumes those margins
bound their errors and that the physical model covers all four attempts. It
is neither a certified hardware bound nor the 3,329-trial mean task.

### Important variant: hoisted known-predicate masks

The optional `oracle_masks="hoisted"` construction moves the constant X masks
to the beginning and end of the full evolution. Every X mask commutes with the
RX driver, so all intermediate mask pairs cancel. The generator retains both
boundary masks even for unprepared, occupied inputs. Independent full-operator
tests check the equivalence, including work inputs outside the clean logical
oracle domain.

This changes the X count from $2zL$ to $2z$, where
$z=n-\operatorname{popcount}(m)$, while keeping the oracle phase, Toffolis,
driver rotations, initialization and readout. For the default example, the
count falls from 768 to six X gates. The source-level saving does not establish
a physical speedup: actual compiled rotation words, routing and a matched
resource model must be compared at the same output/error conditions. The
published default remains the per-slice construction.

### Scaling and fault-tolerant boundaries

The [size ledger](../../assets/generated/quantum-walks/continuous-search/size-scaling.json)
contains actual generated and lowered counts at $n=1,2,3,4,6,8,16,32$, holding
$T,L,n\gamma$ and the mean's sample count fixed. Circuits through four position
bits have quantum operator/state checks in that sweep. Larger rows are
generation-only, with the separate quotient reference. They do not demonstrate
size-independent search success or a large physical implementation.

Each size row also exposes the ideal at-least-one repetition projection,
including every oracle call and readout. At fixed time, success can fall as
$n$ grows and the full search workload rises; the fixed mean sample count does
not hide that cost. The same absolute synthesis margin may exceed a rare
marked probability, in which case the conditional search projection reports
no supported repetition guarantee. Such a row needs a more precise compiled
algorithm or changed evolution parameters, rather than a claimed fixed-cost
search result.

The [complete logical report](../../assets/generated/quantum-walks/continuous-search/logical-resources.json)
retains every preparation, oracle, uncomputation, reset, rotation, readout and
repetition. Its [source QASM](../../assets/generated/quantum-walks/continuous-search/source-trial.qasm)
and [literal primitive QASM](../../assets/generated/quantum-walks/continuous-search/primitive-trial.qasm)
have explicitly different scalar-phase export contracts.

### Actual Clifford+T words and complete-instrument accounting

The [separate compilation record](../../assets/generated/quantum-walks/continuous-search-instrument/compilation.json)
starts from the literal lowered, reset-bearing five-wire trial. It restores the
wire mapping after every nonadjacent CNOT on a logical line and replaces all
515 RZ occurrences, with three distinct binary-angle targets, by actual
ancilla-free Ross--Selinger words
{cite:p}`resource_ross_selinger_2014,resource_qiskit_262,resource_rsgridsynth_022`.
The resulting circuit contains **181,501 instructions** and **66,438 T/T†
states per complete trial**. Resets and all five readouts remain present.

The per-trial operator allowance is .0025, implying at most .005 change in a
fixed event probability. The summed guarded numerical local errors are
**0.000748226057**. This is a floating-point matrix check with a $10^{-12}$
guard per local matrix, not an interval or Lean certificate. The
[small compiled replay](../../assets/generated/quantum-walks/continuous-search-instrument/compiled-small-check.json)
checks the prepared five-wire state without fitting its global phase: residual
**0.000106934182**, marked probability **0.801156132248** and work leakage
**$1.15943\times10^{-9}$**. Every work outcome contributes to the output
marginal. This prepared-state replay does not verify every occupied input of
the long compiled circuit.

The native synthesis API exposes no seed. Its actual words, scalar phases and
source hashes are retained. The
[phase-preserving QPY file](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/quantum-walks/continuous-search-instrument/phase-preserving-circuits.qpy)
stores the original lowered source, routed and compiled circuits. A separate
[plain-JSON supplement](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/quantum-walks/continuous-search-instrument-replay/saved-compilation.json)
now verifies source routing, every retained rotation word and scalar phase,
actual substitution, reset/readout events and summed numerical guards without
native synthesis or quantum simulation. Its
[verification report](../../assets/generated/quantum-walks/continuous-search-instrument-replay/verification.json)
also reproduces both full conditional physical reports exactly.

The corrected
[measured Clifford+T QASM](../../assets/generated/quantum-walks/continuous-search-instrument-replay/phase-preserving-compiled.qasm),
[lowered-source QASM](../../assets/generated/quantum-walks/continuous-search-instrument-replay/phase-preserving-source.qasm)
and [routed QASM](../../assets/generated/quantum-walks/continuous-search-instrument-replay/phase-preserving-routed.qasm)
contain explicit zero-wire `gphase` statements. Their exporter admits bounded
canonical standard gates and refuses custom/nested definitions, making every
accepted scalar phase explicit. A controlled-sign regression checks that the
emitted scalar retains its relative phase when the unitary is controlled.
This is a serialization regression, not a complete QASM3 importer theorem.
The original native-run packet and its generation-time manifest are preserved.

The physical calculation reuses hash-pinned QDK factory calibration in a
separate serialized surface-code scenario {cite:p}`resource_qdk_134`. It
charges source reset/readout, additional workspace initialization, active and
idle code exposure, T supply and injection, capped factory retries and the
five Boolean decoder operations per outcome. Five source wires reserve
19 logical data/workspace patches. The profile fixes physical error $10^{-4}$,
100 ns gates and initialization, 500 ns measurement, a 1 μs code cycle and
10 μs controller decisions. Whole-task physical faults and factory
availability each receive .0025, together fitting the .005 physical allowance.

The two independently specified workloads retain their own machine choice.
The table shows the minimum-space and minimum-time endpoints within the
supplied catalog; intermediate points remain in the full reports.

| Task and endpoint | Complete trials | Data distance | Peak physical qubits | Whole-task time (seconds) |
|---|---:|---:|---:|---:|
| Mean, minimum space | 3,329 | 15 | 161,191 | 1,111,808.80049 |
| Mean, minimum time | 3,329 | 15 | 245,154 | 1,032,186.84377 |
| Digital search, minimum space | 4 | 11 | 9,399 | 799.9249584 |
| Digital search, minimum time | 4 | 11 | 12,050 | 770.6922384 |

The [mean report](../../assets/generated/quantum-walks/continuous-search-instrument/physical-mean.json)
accounts for **221,172,102** supplied T/T† states across all trials, including
the unsuccessful outcomes; the
[digital-search report](../../assets/generated/quantum-walks/continuous-search-instrument/physical-digital-search.json)
accounts for **265,752**. The factory retry caps are six and five respectively.
These are conditional, worst-case serialized durations. They are not measured
hardware runtimes or claimed optimal layouts. Factory/data interfaces,
independent readout and residual initialization models retain their stated
assumptions. The catalog covers the supplied $10^{-4}$ profile and distances
11/15; there is no silent calibration extrapolation or new native factory
search. A later physical size sweep must compile and price each size under
matched task/error conditions, rather than scale this fixed point by $n$.

Known mark and evolution parameters are supplied inputs. Offline coefficient
loading, parameter selection, circuit/synthesis preprocessing and final
report-writing wall time remain excluded. The
[task contracts](../../assets/generated/quantum-walks/continuous-search-instrument/task-contracts.json)
keep those exclusions and the two output guarantees explicit. The original
Grover baseline and the legacy adapter below are unchanged.

The optional generator `--estimate` uses the unchanged QDK 1.34.0 static adapter,
physical errors $10^{-3}$/$10^{-4}$, 100ns gates and 500ns measurements. It prices
a separately stated clean-input circuit and **excludes physical initialization
and reset faults/timing**. Its PSSPC arbitrary-rotation cost is an empirical
mean fit; no concrete rotation approximation is certified by that adapter.
Routing, processor classical latency and a complete reset-bearing physical
instrument require a separate model. No static physical queries were run for
the records shown here. The [Grover surface-code baseline](../grover.md#end-to-end-resource-analysis)
remains frozen; its counts are not transferred to this graph or task.

## Reproduce and generate larger sources

The companion notebook contains the actual circuit, checks, repetition ledger
and optional bounded local/Binder controls. Use Python 3.12 with the public
locked environment:

```bash
python scripts/generate_continuous_search.py --replace-owned
pytest tests/test_quantum_walks_ct_search.py
python scripts/generate_continuous_search.py --qubits 16 --time .5 \
  --slices 4 --no-sim --no-scaling --output-dir artifacts/search-n16
python scripts/estimate_continuous_search_instrument.py \
  --output-dir artifacts/ct-search-fresh-compilation
python scripts/verify_continuous_search_instrument.py \
  --bundle assets/generated/quantum-walks/continuous-search-instrument-replay \
  --manifest-sha256 bf97d1bfdf14242149f02812ba7e874f4e972e81664cfd2f3d193d9803b70c20
```

Generation permits at most 32 position bits, 4,096 slices, time 64 and 250,000
source operations, subject to their joint guard. Literal lowering has a
separate one-million-operation ceiling. Quantum state checks stop at five
position bits and 256 slices; full clean-work operator checks stop at four.
Dense graph references stop at six position bits. The quotient model uses only
$n+1$ states and is not substituted for a claimed large quantum-circuit replay.
Generation-only rows and disabled checks remain explicitly labeled.

This is original MIT source and original circuit/plot work. Qiskit 2.6.2
constructs the circuit; NumPy 2.5.4 and SciPy 1.18.1 provide bounded numerical
references, and Matplotlib 3.11.2 produces the plots. Tagged repositories and
licenses are linked in the [parent walk chapter](../quantum-walks.md#reproduce-and-generate-larger-circuits).
The artifact manifest records source hashes, versions, CPU device and seed.
Fresh instrument compilation uses a new directory and retains its unseeded
native gate words. It does not overwrite the published compilation.
The routine retained-word verifier authenticates its independently supplied
manifest hash and all members, uses only local two-by-two word checks, checks
the complete primitive substitution and explicit scalar exports, then recounts
both physical workloads with native synthesis disabled.

## References

```{bibliography}
```
