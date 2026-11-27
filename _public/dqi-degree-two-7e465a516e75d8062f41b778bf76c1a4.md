---
title: "Degree-two DQI on graph cycle codes"
description: "An explicit weight-two preparation and clean decoder, checked on a five-cycle, with a generation-only figure-eight and complete source-level accounting."
---

## Motivation and scope

Decoded quantum interferometry (DQI) prepares a small collection of clause-error words, encodes their syndromes, and coherently erases the error register. A final Fourier transform combines the signed contributions into an objective-shaped assignment distribution {cite:p}`frontier_dqi2025`. Including pairs of clauses gives a quadratic filter: it changes the prepared state, the counter that controls preparation, and the decoder that must erase each pair.

This page implements those degree-two ingredients for binary graph cycle codes. The small example is a frustrated five-cycle, with every edge asking its endpoints to differ. Its optimum is available by a linear classical scan. The example makes coherent preparation, decoding and interference inspectable; it establishes no optimization advantage.

:::{note} Accepted finite component and separate saved companion

On 14 November 2026, 170 focused pure tests passed, the five-cycle source circuit was generated, and its independent verifier completed one twelve-wire forward evolution, 512 Boolean clean-target decoder mappings and one small phase-exact CCX reference. A figure-eight circuit was exported separately without simulation. The original combined sequence then **failed at its notebook stage**, because serialized source arrays reached a client expecting text.

A separately reviewed saved-only continuation completed four ordinary Python notebook cells with execution counts 1–4. It joined source arrays in memory, preserved the original cell IDs/types and source projection, and displayed existing evidence. It repeated no tests, circuit generation, state evolution, decoder check or phase reference. The original failed sequence remains failed and spent. Acceptance covers the finite C5 component and this separate genuine companion; it is not a reclassification of the original whole sequence.

The [accepted component record](../../assets/generated/optimization/dqi-degree-two-public/accepted-components.json) records these separate events. Larger supported inputs remain generator scope; actual synthesis, hardware execution and local formal proof remain unavailable. Separate conditional resource estimates for the retained C5 and figure-eight sources are supplied below.
:::

## Task, coordinates and decoding promise

Let a simple connected graph have $N\geq5$ vertices, $m\geq N$ ordered edges and girth at least five. Fix vertex zero to $x_0=0$, leaving $n=N-1$ gauge variables. Each edge is one clause, with target bit $v_i$. The reduced incidence matrix $B\in\mathbb F_2^{m\times n}$ has ones at the edge's nonroot endpoints. The requested output is an assignment with a high number of satisfied edge equations,

$$
f(x)=\sum_{i=0}^{m-1}\mathbf1[B_i x=v_i],
\qquad S(x)=\sum_i(-1)^{v_i+B_i x}=2f(x)-m.
$$

All-one targets give MaxCut. Edge and sign data are compiled into actual CX and Z gates. There is no free matrix-loading or coherent-memory oracle.

For the checked C5 input,

$$
E=(01,12,23,34,40),\quad v=(1,1,1,1,1),\quad N=5,\quad m=5,\quad n=4,
\qquad
B=\begin{pmatrix}
1&0&0&0\\
1&1&0&0\\
0&1&1&0\\
0&0&1&1\\
0&0&0&1
\end{pmatrix}.
$$

Integer bit $j$ stores $x_{j+1}$; displayed strings read $x_4x_3x_2x_1$. Appending the known root bit produces a five-vertex cut, with that additional classical output write charged explicitly. The [C5 input](../../assets/generated/optimization/dqi-degree-two/input-c5.json) preserves this edge order and the [figure-eight input](../../assets/generated/optimization/dqi-degree-two/input-figure-eight.json) supplies a second graph.

An even-degree edge subgraph is a cycle-code word. Deleting the dependent root incidence check leaves the cycle-space kernel, of dimension $m-n$, and its minimum nonzero weight is the graph girth {cite:p}`frontier_dqi_cycle_codes_2026`. Define the prepared domain

$$
D_2=\{y\in\mathbb F_2^m:|y|\leq2\}.
$$

Two different words in $D_2$ sharing a syndrome would differ by a nonzero kernel word of weight at most four. Girth at least five excludes that collision. The generator checks the simple/connected/cyclic graph promise, rejects triangles and four-cycles, and independently rejects low-weight syndrome collisions.

The total decoder has $d(B^T y)=y$ on $D_2$, with $d(s)=0$ for unmatched syndromes. Its implemented contract is

$$
U_d|s,t,0_w\rangle=|s,t\oplus d(s),0_w\rangle
$$

for every syndrome and arbitrary clause target $t$, with scratch initially clean. A target-action law for dirty scratch is not supplied. C5 has sixteen prepared words and sixteen syndromes, so the domain exhausts its syndrome space; larger graphs can have unmatched syndromes.

## Explicit degree-two circuit

The fixed per-pattern coefficients are

$$
(a_0,a_1,a_2)=(m,m,2),\qquad
Z^2=\sum_{k=0}^2\binom mk a_k^2=m^3+3m^2-2m,
\qquad
|\psi\rangle=\frac1Z\sum_{|y|\leq2}a_{|y|}|y\rangle.
$$

This is an entire weight-two shell, with nonzero amplitude for every pair. The coefficients are fixed before construction; no optimizer fits them. For C5, $Z^2=190$ and the probabilities in the weight-zero/one/two sectors are $5/38$, $25/38$ and $4/19$.

Preparation needs two counter bits and one comparison flag; decoding needs $n-2$ clean scratch bits. Sharing this space after erasure gives

$$
w=\max(3,n-2),\qquad Q=m+n+w=O(m+n)
$$

quantum wires. Classical storage for the compiled decoder list is separate and grows as $O(m^2n)$ bits. Serially repeating complete draws preserves this peak quantum width.

| C5 register | Wires | Role |
|---|---|---|
| Clause/error | 0–4 | Stores the weight-at-most-two word |
| Syndrome, then assignment | 5–8 | Stores $B^T y$, then the four output bits |
| Prefix counter | 9–10 | Tracks the prepared prefix weight |
| Comparison flag | 11 | Controls a rotation; remains clean during C5 decoding |
| Classical readout | 0–3 | Receives assignment wires 5–8 |

Every complete draw starts with twelve resets. Preparation, sign access, syndrome computation and decoding are followed by four assignment Hadamards and four individual readouts. C5 decoding reuses the first two workspace wires, 9–10, after preparation has uncomputed their counter contents. Wire 11 stays clean and unused by that decoder.

### Counter-controlled preparation

Before clause position $i$, the two-bit counter stores prefix weight $j\in\{0,1,2\}$. With $r=m-i$ positions remaining, set

$$
W(r,j)=\sum_{t=0}^{2-j}\binom rt a_{j+t}^2,
\qquad
\sin^2(\theta_{i,j}/2)=\frac{W(r-1,j+1)}{W(r,j)},\quad j=0,1.
$$

The first position uses one direct RY. Each later position rotates under counter value zero and then value one; the controls are disjoint. Counter value two leaves the next clause bit zero. X gates convert zero literals to positive controls, an exact CCX computes their conjunction into the flag, and a controlled rotation expands into `RY(theta/2), CX, RY(-theta/2), CX`. Reversing the CCX and X gates clears the flag.

After each position except the last, `CCX(y_i,c0,c1); CX(y_i,c0)` increments the counter. The last position needs no update. Reversing the earlier increments in reverse position order, as `CX; CCX`, restores both counter bits. The branch masses telescope to the required leaf amplitudes $a_{|y|}/Z$ without measuring or discarding an auxiliary register.

The C5 binary rotations were evaluated during the accepted source emission. Their integer sine-squared ratios, recorded in the [preparation ledger](../../assets/generated/optimization/dqi-degree-two/c5/ledger.json), are:

| Position | Counter zero | Counter one |
|---:|---:|---:|
| 0, direct | $41/190$ | Unused |
| 1 | $37/149$ | $4/41$ |
| 2 | $33/112$ | $4/37$ |
| 3 | $29/79$ | $4/33$ |
| 4 | $1/2$ | $4/29$ |

Finite binary values and lossless controlled-angle halving are checked by the source. These representation checks do not synthesize an irrational rotation or certify its approximation by an interval bound.

### Phase, syndrome and clean decoding

Apply Z to each clause with target one. Then apply CX from that clause to each nonroot endpoint's syndrome wire: $A=2m-d_0$ CX gates, where $d_0$ is the root degree. C5 uses five Z and eight syndrome CX gates.

Compile the $m+\binom m2$ singleton/pair candidates once. Each entry stores an $n$-bit syndrome mask and one or two edge indices. For each candidate, X-conjugate the zero syndrome literals, compute an AND chain through clean scratch, toggle the candidate's one or two clause targets, and reverse the chain and X conjugations. The comparison does not depend on the target contents. Injectivity permits at most one true predicate, and scratch returns to zero after every predicate.

Every CCX expands into the full fifteen-primitive H/CX/T/T-dagger sequence. For example, the actual beginning of C5 preparation below implements the first controlled counter increment. The full [QASM](../../assets/generated/optimization/dqi-degree-two/c5/circuit.qasm) and [operation stream](../../assets/generated/optimization/dqi-degree-two/c5/operations.ndjson) expose all later preparation, decoding and inverse gates.

```text
// After the twelve input resets: prepare clause zero.
ry(0.96621088472105321) q[0];
// Phase-exact CCX(q[0], q[9], q[10]).
h q[10];
cx q[9],q[10];
tdg q[10];
cx q[0],q[10];
t q[10];
cx q[9],q[10];
tdg q[10];
cx q[0],q[10];
t q[9];
t q[10];
h q[10];
cx q[0],q[9];
t q[0];
tdg q[9];
cx q[0],q[9];
// Complete the controlled increment by toggling the low counter bit.
cx q[0],q[9];
```

The CCX has H/CX/T/T-dagger counts $2/6/4/3$ and preserves the required phases. No relative-phase AND or opaque decoder replaces it. The decoded clause register and all counter/comparison scratch are clean before the assignment Hadamards. The final probabilities are unconditional marginals over all clause/workspace values; cleanup is checked rather than postselected.

## Signed output and finite verification

DQI's low-weight character sum gives the ideal assignment amplitude

$$
A(x)=\frac{\sum_{|y|\leq2}a_{|y|}(-1)^{v\cdot y+x\cdot B^Ty}}
{\sqrt{2^n Z^2}}
=\frac{S(x)^2+mS(x)}{\sqrt{2^n Z^2}}
=\frac{4f(x)(f(x)-m/2)}{\sqrt{2^n Z^2}}.
$$

The independent C5 verifier evaluated edge objectives and low-weight characters from the explicit input, rather than calling the generator's objective or decoder. In integer order 0–15 its signed reference is

$$
\frac{(0,-1,-1,-1,-1,6,-1,-1,-1,6,6,6,-1,6,-1,-1)}{\sqrt{190}}.
$$

Integers $\{5,9,10,11,13\}$ have optimum score four and probability $36/190$ each. The ten score-two outcomes have negative amplitude and probability $1/190$ each; integer zero has amplitude zero. Consequently,

$$
p_{\rm opt}=18/19,\qquad \mathbb E[f]=74/19.
$$

These analytic values matched the floating coherent check. They are not sampled frequencies.

| Recorded C5 quantity | Saved value |
|---|---:|
| Unconditional optimum probability | `0.9473684210526452` |
| Expected satisfied-edge count | `3.89473684210532` |
| Maximum final signed-complex entry discrepancy | `3.695133394558133e-15` |
| Final auxiliary leakage probability | `2.0446701231881683e-30` |

The [validation record](../../assets/generated/optimization/dqi-degree-two/validation/validation.json) retains the full 4096-amplitude result, all sixteen outcomes and preparation/sign/syndrome/decoder/final checkpoints. One complete twelve-wire forward pass supplies those checkpoints. Decoder coverage uses 512 **Boolean** mappings, all sixteen syndromes times 32 arbitrary clause targets with initially clean scratch, parsed from the actual decoder primitives. One separate $8\times8$ CCX reference checks the exact phase of its fifteen-gate block. No $4096\times4096$ circuit operator or 512 repeated full state evolutions is constructed.

All comparisons use finite absolute tolerance $2\times10^{-10}$ and zero relative tolerance. Negative amplitudes and imaginary discrepancies are retained. There is no global-phase fitting, state renormalization, auxiliary postselection, sampled outcome or hardware experiment. These are floating diagnostics, with a conservative 32 MiB quantum-source allocation envelope; whole-process RSS is monitored separately. They provide no interval certificate or reproduced Lean/Rocq theorem.

## End-to-end source accounting and scale
At fixed degree two, preparation has $C_p=6(m-1)$ exact CCX blocks, $2(m-1)$ controlled-RY blocks and $4m-3$ emitted RY occurrences. Counter and rotation expansion add $6(m-1)$ CX and $6(m-1)$ X gates. Its unitary primitive total is $P=106m-105=O(m)$.

The decoder uses

$$
C_d=m(2n-3)+\binom m2(2n-2)
$$

CCX blocks and two X gates for every required zero syndrome literal. Each candidate compares $n$ syndrome bits and toggles one or two targets, giving $O(m^2n)$ emitted gates. The compilation list occupies $O(m^2n)$ bits with sparse edge indices; it is not a free quantum lookup or a dense $2^n$-entry syndrome table.

The saved streams matched the following complete per-draw source ledgers:

| Primitive or event | C5 coherent fixture | Figure-eight generation only |
|---|---:|---:|
| Graph vertices / clauses / gauge variables | 5 / 5 / 4 | 9 / 10 / 8 |
| Scratch / total logical wires | 3 / 12 | 6 / 24 |
| Preparation / decoder unitary primitives | 425 / 1331 | 955 / 11992 |
| H / CX | 222 / 686 | 1636 / 4954 |
| T / T-dagger | 436 / 327 | 3256 / 2442 |
| X / Z | 80 / 5 | 646 / 10 |
| RY, unsynthesized | 17 | 37 |
| Unitary primitives $U$ | 1773 | 12981 |
| Resets / individual readouts / named barriers | 12 / 4 / 7 | 24 / 8 / 7 |
| Materialized operations $M=U+Q+n+7$ | 1796 | 13020 |

C5's unitary stages are preparation 425, sign 5, syndrome 8, decoder 1331 and final Hadamards 4. Every input reset, oracle/sign access gate, counter/decoder inverse and output readout is counted. The seven barriers are an export/display convention. Serializing the source gives $U+Q+n$ event slots excluding barriers, not a parallel-depth or hardware-runtime measurement. The 763 explicit C5 T/T-dagger occurrences exclude synthesis of all seventeen RY gates; actual compiled T demand, routing, factories, code distance, physical qubits and elapsed hardware time remain unknown. No previous degree-one physical point is transferred to this task.

The once-per-input classical work includes reading $m$ ordered edges and signs, sorted loop/duplicate checks, $O(N+m)$ connectedness work, and a short-cycle check using $L=\sum_v\binom{d_v}{2}$ wedges. Sorted edge/wedge membership costs $O((m+L)\log(m+L))$ label comparisons. Constructing and independently sorting all $1+m+\binom m2$ syndrome masks costs $O(m^2n\log m)$ bit work and $O(m^2n)$ storage. Coefficients and branch masses use $O(m)$ bounded-degree integer work; numerical angle conversion and parameter serialization have their own precision/byte costs. The [ledger](../../assets/generated/optimization/dqi-degree-two/c5/ledger.json) records bounded counts but does not measure sorting comparisons, communication or host latency.

The generator source admits bounded simple connected cyclic inputs of girth at least five, with caps $n,m\leq64$, $Q\leq192$, 200,000 operations and 32 MiB export, subject to exact preflight rejection. Its cooperative API allowance defaults to ten seconds and cannot exceed thirty seconds; the CLI also supplies a POSIX timer. These settings are not an instantaneous wall-time certificate and do not promise every size combination is feasible. The scientific execution was C5 plus the separate figure-eight export only. A complete statevector simulation scales exponentially in $Q$ and is restricted to the fixed twelve-wire validator.

The [figure-eight QASM](../../assets/generated/optimization/dqi-degree-two/figure-eight/circuit.qasm) has two five-cycles sharing vertex zero, cycle-space dimension two and distance five. Its 24-wire, 13,020-operation artifact demonstrates generation beyond the repetition-code kernel. No state, optimum probability or repetition guarantee was simulated or attached to it. If degree grows, enumerating $\sum_{k\leq\ell}\binom mk$ patterns ceases to be this fixed-degree construction.

### Repetition, scoring and classical comparison

For C5, two independent ideal complete draws have miss probability $1/361$, meeting a 99% ideal success target. This is an analytic repetition plan; no draws were sampled. If only $1/400$ of a future end-to-end failure budget is reserved for ideal misses, three draws are needed, with miss $1/6859$. That plan charges $U=5319$, $M=5388$, 36 resets, twelve readouts, 21 barriers, 51 unsynthesized RY gates and 2289 explicit T/T-dagger occurrences at peak width twelve. It supplies no realized synthesis, physical-fault or factory-availability allowance.

After $R$ complete draws, score each measured assignment with $mR$ edge evaluations, receive $nR$ assignment bits, perform $R-1$ best-score/tie comparisons, and write the selected assignment plus the fixed root bit. C5's cut `0101` reaches four crossings; an odd cycle cannot cross all five edges. A linear scan constructs and verifies that optimum, while the all-zero cut scores zero. Alternating along both figure-eight cycles also gives its optimum in linear time. These baselines and the explicit access/preparation/readout costs are part of the task comparison.

(dqi-path-majority-component)=

## Path-local majority decoder component

(path-local-majority-decoder-component)=

A separate increment uses graph structure to erase each five-edge path without enumerating singleton/pair syndromes. Its accepted evidence is a **twelve-wire local decoder check and generated thirty-one-wire full source**, recorded separately from C5 in the [path-local acceptance record](../../assets/generated/optimization/dqi-path-majority/accepted-components.json). Full-program preparation and optimization-output validation remain unavailable.

The [fixed 22-wire ideal pass](dqi-path-majority-k2.md#dqi-path-majority-k2) has its own separately scoped saved evidence.

### Family, promise and clean decoding

Join root vertex zero to terminal vertex one by $k\geq3$ internally vertex-disjoint paths, each exactly five edges. Path $p$ has internal vertices $2+4p,\ldots,5+4p$. Thus $N=2+4k$, $m=5k$ and $n=1+4k$. A nonzero cycle-code word activates an even number of complete paths, giving cycle dimension $k-1$ and minimum weight ten. The implemented recovery promise remains **global error weight at most two**; code distance alone does not broaden this local decoder's domain {cite:p}`frontier_dqi_cycle_codes_2026`.

On one path, the four internal syndrome bits are $s_j=y_j\oplus y_{j+1}$. Three prefix CX gates transform them into $r_2,\ldots,r_5$ where $r_1=0$ and $r_j=y_1\oplus y_j$. With at most two errors, the majority of the five $r$ bits is $a=y_1$. Since $r_1=0$, compute $a$ as the threshold of at least three on the four remaining bits:

$$
a=r_2r_3r_4\oplus r_2r_3r_5\oplus r_2r_4r_5\oplus r_3r_4r_5\oplus r_2r_3r_4r_5,
\qquad d_j(s)=a\oplus r_j.
$$

Four clean triple-product chains use three CCX blocks each, and the quadruple-product chain uses five: seventeen CCX compute the flag. Five flag-to-target CX and four prefix-to-target CX apply $d(s)$ to arbitrary clause targets. Reverse the seventeen CCX and then the three prefix CX to restore the flag, two chain bits and original syndrome. Every CCX is the same full phase-exact fifteen-primitive H/CX/T/T-dagger construction described above. The clean-scratch contract is

$$
U_{\rm path}|s,t,000\rangle=|s,t\oplus d(s),000\rangle.
$$

The terminal syndrome is preserved and ignored by the explicit total extension; unmatched syndromes are not forced to return zero. Dirty-scratch behavior is not a supplied target law. The negative word $(0,1,1,1,0)$ has internal syndrome $(1,0,0,1)$, but the decoder returns its complement $(1,0,0,0,1)$. Its terminal-edge bit changes from zero to one. This weight-three case demonstrates failure of the stronger every-neighbor premise despite distance ten, so no semicircle or OPI-memory guarantee is transferred to this family {cite:p}`frontier_dqi_cycle_codes_2026,frontier_dqi_rosmanis_2026`.

![Original path-local decoder circuit. The twelve wires comprise four syndrome bits, five arbitrary clause targets and three initially clean scratch bits; every displayed CCX is lowered in the linked source stream.](../../assets/generated/optimization/dqi-path-majority/component-circuit.svg)

The [component QASM](../../assets/generated/optimization/dqi-path-majority/generated/component.qasm) and [primitive stream](../../assets/generated/optimization/dqi-path-majority/generated/component.ndjson) expose the complete lowering. It contains 34 CCX blocks and fifteen CX outside those blocks: H/CX/T/T-dagger counts $68/219/136/102$, totaling **525 unitary primitives**. No opaque majority oracle or relative-phase AND replaces the construction.

### Accepted finite check

The independent component verifier completed one 4096-amplitude forward evolution on wires 0–11: syndrome 0–3, arbitrary targets 4–8 and clean scratch 9–11. Its mathematical input covers all 512 clean-scratch basis entries, indexed by $\ell=s+16t$ for $0\leq s<16$, $0\leq t<32$, with amplitude

$$
\frac{(-1)^{\operatorname{popcount}(s)+\operatorname{popcount}(t)}(\ell+1)}{\sqrt C},
\qquad C=\sum_{j=1}^{512}j^2=512\cdot513\cdot1025/6.
$$

Distinct magnitudes and real signed phases make target XOR mistakes visible; a uniform target-plus state would be invariant under those XORs. The independent reference computes the five-bit majority directly and places each amplitude at $s+16(t\oplus d(s))$, without calling the generator's decoder. This directly constructed vector is a validator input, not a physical state-preparation implementation or a resource credit.

| Accepted local quantity | Saved value |
|---|---:|
| Maximum signed-complex entry discrepancy | `1.1529425372364673e-15` |
| Auxiliary leakage probability | `1.6312041995757796e-30` |
| Preserved-syndrome probability discrepancy | `1.8457457784393227e-15` |
| Absolute / relative tolerance | `2e-10` / `0` |

The [selected results](../../assets/generated/optimization/dqi-path-majority/results-summary.json) retain these diagnostics and typed counters. The [original local validation record](../../assets/generated/optimization/dqi-path-majority/validation/validation.json) also retains all 4096 final real/imaginary pairs. **Input and reference vectors were not separately saved.** Their pinned recipe and independent source, together with the stored final pairs and complete counters, support this finite accepted check; this page performs no reconstruction or rerun. The checker charged one actual vector, one reference vector and a serialized-pair list to a conservative 4 MiB source-buffer envelope. Whole-process RSS and physical quantum space are separate quantities.

The validator also checked 512 Boolean mappings: sixteen syndromes times thirty-two arbitrary clause targets with scratch initially clean. The separate pure scientific test checked another 512, making **1024 local-table iterations across the job**; `boolean_decoder_mappings=512` is validator-specific. The 121 global weight-at-most-two words and independent 8192-assignment classical scan belong to separate pure-test scopes. All 259 tests passed: 184 scientific cases plus 75 private control-boundary cases. There was one quantum forward pass with 525 unitary applications, no repeated full-state mappings or small CCX matrix reference. No phase fitting, renormalization, postselection, sampled outcome or hardware execution was used. These floating and Boolean checks are not a reproduced formal proof or a full thirty-one-wire algorithm check.

### Retained generated source and classical comparison

This section describes the original generation-only record. The separate
[complete Q31 output study](dqi-path-majority-q31.md) now checks the full
assignment distribution and gives its 227-draw success plan. Its later
results do not alter the original manifests or the counts below.

The [full QASM](../../assets/generated/optimization/dqi-path-majority/generated/program.qasm) is the $k=3$ fixture with $N=14$, $m=15$, $n=13$ and path sign parities $(0,1,1)$. It retains degree-two coefficients $(15,15,2)$, actual counter-controlled preparation, explicit sign Z and incidence CX access, scratch erasure, assignment Hadamards, resets and readout. Reusing three clean scratch wires gives $Q=m+n+3=31$. The [emitted ledger](../../assets/generated/optimization/dqi-path-majority/generated/program-ledger.json) records:

| Primitive or event | Local component check | Full $k=3$ source, generation only |
|---|---:|---:|
| Logical wires | 12 | 31 |
| H / CX | 68 / 219 | 385 / 1272 |
| T / T-dagger | 136 / 102 | 744 / 558 |
| X / Z / unsynthesized RY | 0 / 0 / 0 | 84 / 14 / 57 |
| Unitary primitives | 525 | 3114 |
| Resets / individual readouts / barriers | 0 / 0 / 0 | 31 / 13 / 7 |
| Source records / operational events | 525 / 525 | 3165 / 3158 |

The full unitary stages are preparation 1485, sign 14, syndrome 27, decoder 1575 and final Hadamards 13. Its 3165 source records include seven barriers; the 3158 operational events are 3114 unitary primitives, 31 resets and thirteen readouts. One complete draw is represented. Serial repetitions would repeat preparation, access, decoding, reset and readout, score each $m$-edge assignment, and retain peak width 31; no success-based repetition count is attached. Those source counts include the work outside the validated component, but do not validate preparation or the full output distribution. The raw generation manifests retain their original generation-only/pending-acceptance flags; the separate acceptance record supplies the later finite component and emitted-source acceptance without rewriting them.

At fixed path length five and degree two, preparation, local decoding and explicit access/readout have linear emitted gate counts in $m$. The bounded implementation retains $m$ dense $n$-bit incidence masks, using $O(mn)$ bits; its $O(m)$ preprocessing claims use the bounded-word ceiling $n\leq49$ and do not assert linear producer bit/byte complexity. The generator source caps $k\leq12$, $Q\leq112$, 20,000 records and 8 MiB export; accepted emission here is the single $k=3$ fixture. Only the fixed twelve-wire component was evolved.

For terminal assignment $b$, a path satisfies all five signs exactly when their XOR parity equals $b$; otherwise one violation is necessary and achievable. The independent comparator chooses the smaller mismatch count, terminal zero on a tie, places any required violation on the first edge and propagates and scores the assignment directly from edges and signs. Its optimum is $m-\min(k_{\rm even},k_{\rm odd})$ in $O(m)$ bounded-word work with explicit $O(N)$ output. For parities $(0,1,1)$ the optimum is fourteen. This family is classically easy, and the accepted decoder mechanism supplies no optimization-advantage claim.

The original code and explanations are project work under the MIT license. The matching [core](../../assets/generated/optimization/dqi-path-majority/code/src/openquantum/optimization_dqi_path_majority.py), [independent verifier](../../assets/generated/optimization/dqi-path-majority/code/src/openquantum/optimization_dqi_path_majority_verify.py), [generator](../../assets/generated/optimization/dqi-path-majority/code/scripts/generate_optimization_dqi_path_majority.py), [validator](../../assets/generated/optimization/dqi-path-majority/code/scripts/validate_optimization_dqi_path_majority.py) and [pure scientific tests](../../assets/generated/optimization/dqi-path-majority/code/tests/test_optimization_dqi_path_majority.py) with their [boundary tests](../../assets/generated/optimization/dqi-path-majority/code/tests/test_optimization_dqi_path_majority_boundaries.py) are immutable source-evidence snapshots; no fresh scientific execution in a downloaded package is claimed. This accepted scientific check uses CPython 3.12.14 standard-library complex arithmetic; pytest 9.2.0 supplies the tests and psutil 7.2.2 is confined to private execution monitoring. No quantum SDK or native resource estimator ran. The [environment/credit record](../../assets/generated/optimization/dqi-path-majority/environment.json) and [packet README](../../assets/generated/optimization/dqi-path-majority/README.md) identify exact source and dependency identities. DQI's Nature paper and exact-version cycle-code references ground the method and its boundaries; their code, figures and benchmark were not copied {cite:p}`frontier_dqi2025,frontier_dqi_archive,frontier_dqi_cycle_codes_2026`.

The [simple saved-display companion specification](../../assets/generated/optimization/dqi-path-majority/companion-spec.json) is prepared source/specification, **not an executed notebook or accepted saved-reader invocation**. A separately authorized display can consume the accepted saved bytes without numerical replay. Full-program evolution, preparation/output validation, generic useful-output success or repetition bounds, synthesis of the 57 RY occurrences, scheduling, physical resources and reproduced formal proof remain unavailable. The original C5/default-DQI evidence and surface-code baseline are unchanged.

## Theory boundaries and reusable artifacts

C5's kernel is the length-five repetition code after a syndrome-basis change, and its signs are affine-equivalent to an eligible repetition scaffold. The new mechanism is its degree-two state preparation and clean two-error circuit; it does not create a new hard code family.

Girth five proves injectivity on $D_2$, but supplies neither useful generic output success nor growing-degree decoding. At $\ell=2,d=5$, C5 also lies outside the stronger $\ell\leq d/2-1$ regime quoted by Rosmanis version 1. That paper's near-linear OPI result retains its QRAMC/QRAMQ access assumptions; this compiled ordinary graph circuit implements no such OPI memory model {cite:p}`frontier_dqi_rosmanis_2026`.

The every-neighbor recovery premise in Apte and colleagues' version 2 fails for **every weight-two C5 word**. Add a missing edge to make a weight-three word: its weight-two complement has the same syndrome, since the full five-cycle is a kernel word. This decoder returns the complement rather than that weight-three neighbor. Correct decoding of the prepared shell therefore does not meet that premise, and no semicircle theorem is used here. The paper's field/channel/ensemble and classical-decoder qualifications remain attached to its results {cite:p}`frontier_dqi_cycle_codes_2026`. These two works are cited as exact preprint versions; peer-reviewed successors remain unverified in the project's reading scope.

The [genuine four-cell companion](../../notebooks/optimization_dqi_degree_two.ipynb) displays the original saved C5 outcomes, checkpoints and ledgers. The [accepted component record](../../assets/generated/optimization/dqi-degree-two-public/accepted-components.json) documents its separate verified completion. The [closed download packet](../../assets/generated/optimization/dqi-degree-two-public/dqi-degree-two-download.zip) retains repository-relative source layout, actual input graphs, full circuits, the raw source template, genuine executed companion, exact [lock](../../assets/generated/optimization/dqi-degree-two/requirements-lock.txt), [MIT license](../../assets/generated/optimization/dqi-degree-two/LICENSE.txt) and [environment/credit record](../../assets/generated/optimization/dqi-degree-two-public/environment.json). Its [README](../../assets/generated/optimization/dqi-degree-two-public/README.md) explains saved-only inspection and the scope of portable source reproduction. Package context is not a new executed scientific check.

The generator, decoder, verifier and exposition are original project work. The scientific path uses Python's standard library rather than an imported quantum SDK; its companion was executed with Python 3.12.14, ipykernel 7.4.0, nbclient 0.11.0 and nbformat 5.11.1. These ordinary notebook libraries are separate from quantum simulation, synthesis and resource-estimator calls. The Nature paper supplies DQI's method, and its versioned supporting archive remains an external MIT reference whose author code/figures and benchmark were not adopted locally {cite:p}`frontier_dqi2025,frontier_dqi_archive`.

Available verification is the retained finite numerical component, independent source/accounting reviews, saved-file bindings and separately executed ordinary companion. No local Lean, Rocq or other formal theorem has been reproduced. General input quality and certified fault-tolerant synthesis remain planned; the separate study below evaluates conditional resources for the retained C5 and figure-eight sources, while the [degree-one family](dqi-structured.md) retains its separate ideal and conditional physical evidence.

```{include} ../../fragments/resources/20261125/optimization-degree-two-surface.md
```

## References

```{bibliography}
```
