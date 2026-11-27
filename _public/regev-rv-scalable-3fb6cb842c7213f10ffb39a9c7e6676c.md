---
title: "Scalable Fibonacci factoring: quadratic arithmetic and Gaussian prefixes"
description: "A complete Regev–RV sampling circuit, bounded factoring recovery, width-scalable source generation, and explicit resource accounting."
downloads:
  - file: ../../notebooks/regev_rv_scalable.ipynb
    title: "Executed small sampling notebook"
  - file: ../../assets/generated/shor/regev-rv-scalable/code.zip
    title: "Original source, tests and reproducible producer"
  - file: ../../assets/generated/shor/regev-rv-scalable/full-source.qasm.gz
    title: "Complete 97-wire primitive circuit"
  - file: ../../assets/generated/shor/regev-rv-scalable/width16-source.qasm.gz
    title: "Complete 259-wire source with shared definitions"
---

:::{note} What has executed

The $N=35$ example has **97 wires and 676,612 primitive events**, including initialization and measurement of every wire. One complete ideal sparse replay agrees with an independent calculation of the absolute complex output amplitudes. Three saved CPU controllers draw fourteen complete outcomes each, apply exact rational filtering and recovery, and return certified factors 5 and 7.

The larger $N=64507$ example has a generated **259-wire** circuit with every custom gate defined and 12,487,402 expanded primitive events. Its state and factoring recovery have not been simulated. The companion notebook executes a complete 49-wire $N=5$ sample; that prime modulus demonstrates sampling, rather than successful factoring.

This implementation combines quadratic modular multiply-add with a coarse Gaussian prefix. It implements neither the paper's fast multiplication nor its optimal coherent-angle preparation. The distinction matters when comparing asymptotic costs {cite:p}`rv_ragavan_v5`.
:::

## Motivation and intuition

[Regev's factoring algorithm](regev.md) samples approximate dual information about a lattice of relations among several small squared primes. The Ragavan–Vaikuntanathan construction uses a Fibonacci representation to evaluate the associated modular powers with a small number of live accumulators {cite:p}`rv_regev_v3,rv_ragavan_v5`.

For public distinct prime roots $b_1,\ldots,b_d$ coprime to an odd modulus $N$, define

$$
a_i=b_i^2\bmod N,\qquad
f(x)=\prod_{i=1}^d a_i^{x_i}\bmod N,\qquad
\mathcal L=\{u\in\mathbb Z^d:f(u)=1\}.
$$

A broad Gaussian superposition covers many exponent vectors. Computing $f(x)$ entangles coordinates that share a modular image; a Fourier transform reveals their relation structure. Classical lattice reduction then proposes integer relations. A proposed $u$ becomes useful only after checking $f(u)=1$, computing $r=\prod_i b_i^{u_i}\bmod N$, verifying $r^2=1\bmod N$, and obtaining a nontrivial gcd of $r\pm1$ with $N$.

For $N=35$ and roots $(2,3)$, the recovered relation $(-1,-1)$ gives $r=6$ and gcds 5 and 7. These values are output certificates. Known factors, orders and relations do not enter the quantum constructor or supply labels to the filter.

The original [Fibonacci implementation](regev-rv.md) pays cubic cost for repeated ripple modular additions. This variant computes the raw product once, reduces it reversibly, adds its residue to the target, and uncomputes the workspace. The Gaussian loader also limits its classical amplitude table to a selected high-bit prefix. Together these changes make larger source generation practical while preserving the same sampling and recovery structure.

## Fundamental algorithm and complexity

Let $n=\lceil\log_2N\rceil$, $D=2^\ell$, and $K$ be the number of retained Fibonacci columns. The finite input amplitude is proportional to

$$g(x)=\exp\!\left[-\frac{\pi}{R^2}\left\|x-\frac D2\mathbf1\right\|^2\right],
\qquad x_i\in\{0,\ldots,D-1\}.$$

The configuration checks $R>\sqrt{2d}$ and $2\sqrt dR\le D<4\sqrt dR$, together with distinct coprime roots, sufficient inactive digit wires and bounded construction work. A nontrivial root gcd is a classical factor and causes the quantum constructor to refuse that input. The example supplies roots and a fixed sampling configuration; it is not a full adaptive factoring driver.

The complete circuit performs the following steps:

1. Reset every wire and prepare each coordinate's Gaussian state with explicitly defined rotations and clean-workspace compute/uncompute.
2. Reversibly encode $x_i=\sum_j e_{ij}F_j$ without erasing the original coordinate. At $D=8$, the retained columns are $(1,1,2,3,5,8)$.
3. Traverse columns in descending order, updating inverse-paired Fibonacci accumulators and computing the selected prime product when needed.
4. Copy the modular answer into a separate output register, then reverse the entire arithmetic core. Digits, accumulators, column products and temporary workspace return to zero.
5. Apply the positive-sign QFT to each coordinate, with kernel $D^{-1/2}e^{2\pi ixy/D}$, and measure every wire.

### Quadratic modular multiply-add

The arithmetic component realizes

$$|a,b,t\rangle\longmapsto|a,b,t+ab\bmod N\rangle$$

for reduced target residues, with $5n+6$ clean scratch wires. Its raw-product/reduce/add/uncompute construction uses $O(n^2)$ X, CX and CCX occurrences. It contains complete reversible gate definitions, rather than a dense arithmetic matrix or an opaque modular oracle.

The paired recurrence stores a residue together with its modular inverse. Six multiply-add calls and register swaps implement multiplication while restoring a borrowed reduced dirty register. During exponentiation that register uses $n-1$ inactive Fibonacci digits and one clean high bit. The complete sampling circuit reverses the arithmetic after copying the answer, so these borrowed wires are also restored.

If $k$ is the selected Gaussian prefix width, the complete source bound is

$$G_{\rm source}=O\!\left(K(1+d)n^2+dK\ell^2+dk2^k+d\ell^2\right).$$

The terms charge quadratic arithmetic and constant multipliers, digit encoding, Gaussian preparation and the QFT. All repeated custom-gate calls contribute their expanded occurrences. Shared read-only definition templates reduce classical storage; they do not reduce $G_{\rm source}$.

### Coarse-prefix Gaussian preparation

Write $B=2^{\ell-k}$. For prefix $r$, the loader evaluates the amplitude at the **discrete-bin midpoint**

$$z_r=rB+\frac{B-1}{2}-\frac D2.$$

It prepares the high bits using a binary conditional-rotation tree, restores all scratch, and applies Hadamards to the initially zero low bits. The resulting amplitude is constant within each bin. Only $2^k$ midpoint weights are evaluated. Conditional probabilities use squared amplitudes.

The plan chooses the smallest admitted $k$ satisfying the rational certificate

$$4da=\frac{2\pi_{\rm upper}dD(B-1)}{R^2}\le\epsilon<1,
\qquad \pi_{\rm upper}=\frac{355}{113}.$$

The requested allocation is positive. Here $a$ bounds the log-amplitude perturbation, and the allocation enforces $a\le1/4$. Normalizing each coordinate changes its state by at most $4a$ in Euclidean norm; telescoping over coordinates gives the displayed product-state bound. That also bounds pure-state trace distance and the total variation of any readout law. This is an **ideal coarsening certificate**. Binary64 angle evaluation, native rotation approximation and physical faults require separate allocations.

Under $D^2/R^2<16d$, a sufficient dyadic prefix has $2^k=O(d^2/\epsilon)$. Classical angle preprocessing uses $O(2^k)$ arithmetic evaluations and memory; the coherent source uses $O(\ell+k2^k)$ gates per coordinate. This is a polynomial-in-dimension/accuracy alternative to a full grid table. It does not attain the paper's optimal coherent-angle routine {cite:p}`rv_ragavan_v5`.

Small examples may require $k=\ell$ and therefore evaluate their entire fine grid. The saved $N=35$ profile does: $k=3$, $B=1$, and its ideal coarsening error is zero. The larger profile uses $k=11$ of $\ell=12$, evaluating 2,048 midpoint leaves per coordinate instead of 4,096 fine-grid points. Its ideal product-state bound is $3195/115712\approx0.02761$, within the requested $1/20$.

## Small circuit and independent output

The saved factoring profile is $N=35$, $b=(2,3)$, $d=2$, $\ell=3$, $R=5/2$ and short-vector bound $T=2$. Its six coordinate wires and twelve digit wires accompany seventy-nine arithmetic, scratch and output wires.

```{figure} ../../assets/generated/shor/regev-rv-scalable/full-source-overview.svg
:alt: Complete source stages: Gaussian preparation, Fibonacci encoding, inverse-paired quadratic arithmetic, copy and uncompute, positive QFT, and every terminal readout.

An original grouped view of the actual 97-wire source. The downloadable QASM contains every primitive occurrence.
```

```{figure} ../../assets/generated/shor/regev-rv/gaussian-circuit.svg
:alt: Primitive gates of a two-bit Gaussian preparation at radius three halves.

An inspectable two-bit Gaussian circuit at $D=4,R=3/2$. The new notebook generates the corresponding small preparation from the coarse-loader API; this illustrative circuit is a separate component from the 97-wire instrument.
```

The independent reference evaluates modular powers directly, groups Gaussian amplitudes by their image, and Fourier-transforms each fiber:

$$A(e,y)=\frac{1}{\sqrt{CD^d}}\sum_{x:f(x)=e}
g(x)e^{2\pi i\langle y,x\rangle/D},\qquad
C=\sum_xg(x)^2.$$

It retains the modular output label and the absolute complex phase. The check compares $A(e,y)$ with the simulated joint state, without fitting a global phase or rescaling the simulated state. Summing $|A(e,y)|^2$ over $e$ gives the coordinate marginal.

```{figure} ../../assets/generated/shor/regev-rv-scalable/born-law.svg
:alt: Coordinate readout probabilities from the complete primitive replay and the independent Gaussian-fiber Fourier calculation.

The marginal agrees, while the saved verification also checks the complete complex joint state.
```

| Full $N=35$ ideal replay | Recorded result |
|---|---:|
| Raw total probability | 1.0000000000000022 |
| Maximum absolute complex-amplitude discrepancy | $1.40\times10^{-16}$ |
| Euclidean state discrepancy | $1.24\times10^{-15}$ |
| Maximum coordinate-probability discrepancy | $7.64\times10^{-17}$ |
| Raw marginal total variation | $1.15\times10^{-15}$ |
| Arithmetic/preparation workspace | Restored to zero |
| Joint output rows / peak sparse amplitudes | 384 / 384 |
| Gate-state applications | 43,327,848 |

The [complete result](../../assets/generated/shor/regev-rv-scalable/quantum-result.json) contains every joint readout row and retained hexadecimal complex amplitudes. Bit strings place $q_0$ at the right, as the least significant bit. The CPU sparse replay starts from a declared zero input and models ideal primitives; it has no QPU shots.

The [executed notebook](../../notebooks/regev_rv_scalable.ipynb) runs `check_sample` for $N=5$, roots $(2)$, $\ell=2$, $R=3/2$. This complete 49-wire case displays every joint row, the actual small Gaussian circuit, absolute complex errors and expanded counts. It reads the recorded $N=35$ profiles without repeating their quantum replay or generating the larger circuit.

| Fresh notebook check | Result |
|---|---:|
| Complete primitive events | 113,122 |
| Joint output rows | 8 |
| Raw norm | 1.0 |
| Maximum absolute complex discrepancy | $1.12\times10^{-16}$ |
| Euclidean state discrepancy | $1.85\times10^{-16}$ |
| Workspace / phase fitting | Zero / none |

All eight code cells executed in a real locked-project Jupyter kernel on November 23, 2026, with no errors. Its approximately 15-second wall time includes imports, source construction, the small replay, figures and saved-data checks; it is an observed CPU notebook time, not a quantum runtime.

## Classical controller and factoring certificates

Each recorded controller draws fourteen **complete 97-bit outcomes** from the checked joint Born table. The categorical CPU sampler uses `weights / raw_mass`; this small numerical normalization is disclosed. It does not change the stored raw norm or the complex-state verification.

The finite corruption experiment uses an exact $1/10$ Bernoulli ticket and additive torus-grid noise at resolution 256. Exact rational support filtering uses scale 64, keeps ten coordinates for recovery, and records the LLL combinations. Diagnostic corruption flags are saved but never passed to filtering or recovery.

The filter constructs the published block lattice and follows its short-vector support selection. Recovery uses exact rational LLL and then recomputes modular relations, square roots and gcd certificates {cite:p}`rv_regev_v3,rv_ragavan_v5`. The default recovery matrix follows the proof-consistent scaled lower-right identity described in the [version-specific matrix comparison](regev-rv.md#support-filtering-recovery-and-retained-failures). That discrepancy remains explicitly documented.

| Seed | Actual CPU draws | Diagnostic corrupted draws | Retained for recovery | Certified factor / cofactor |
|---:|---:|---:|---:|---:|
| 7 | 14 | 0 | 10 | 5 / 7 |
| 17 | 14 | 2 | 10 | 5 / 7 |
| 23 | 14 | 3 | 10 | 5 / 7 |

The [controller records](../../assets/generated/shor/regev-rv-scalable/controllers.json) retain every original complete bit string, observed coordinate, filter round and certificate attempt. There is **one complete source replay and 42 CPU categorical draws**, rather than 42 independent source replays. These three seeded outcomes establish bounded demonstrations; they do not establish the general RV corruption theorem or a success probability for arbitrary inputs.

Controller admission checks bind widths, full bit strings, modular labels, raw probability mass, marginals and resource totals. Those consistency checks alone do not authenticate a supplied probability table against a circuit. The producer supplies that correspondence by checking independent complex fibers, matching the exported primitive chronology, and pinning source and payload bytes.

## End-to-end resources and fault tolerance

The allocated width is

$$Q=d(\ell+K)+12n+7.$$

This includes $d\ell$ coordinates, $dK$ digits, four $n$-wire accumulator/inverse registers, two $n$-wire column registers, $5n+7$ work wires and an $n$-wire copied output. Gaussian scratch reuses initially clean work. The complete source includes state preparation, arithmetic and its inverse, QFT, all resets and all terminal measurements.

| Source workload | $N=35$ | $N=64507$ |
|---|---:|---:|
| $n,d,\ell,K$ | $6,2,3,6$ | $16,2,12,18$ |
| Logical wires | 97 | 259 |
| Expanded primitive occurrences | 676,612 | 12,487,402 |
| CCX occurrences | 231,292 | 4,381,800 |
| Stored instruction entries | 16,933 | 238,594 |
| Initial resets / final readouts | 97 / 97 | 259 / 259 |
| Verification scope | Complete ideal replay and recovery | Source generation only |

The [large-source record](../../assets/generated/shor/regev-rv-scalable/large-source.json) contains complete shared-definition OpenQASM 3, all expanded counts and a preflight bound. Its 6,794,216-byte exported text compresses to 133,047 bytes. Shared definitions are a circuit representation, not symbolic arithmetic: every custom operation has a complete definition and all repeated invocations are counted. The large circuit was not round-tripped or simulated.

At the same small $N=35$ input, the original Fibonacci source uses 76 wires and 1,562,318 primitive events. Quadratic arithmetic trades 21 additional wires for about 56.7% fewer primitive events. This comparison concerns complete logical source occurrences; it is not a physical space-time result.

A fourteen-query controller provision charges **9,472,568 source events, 1,358 resets and 1,358 final readouts**, including every discarded or corrupted sample. All three profiles provision 28,417,704 source events and 4,074 occurrences of each instrument boundary. Actual controller execution uses CPU categorical draws from the one recorded ideal state. Filtering and recovery also execute; exact LLL work counters are retained without assigning them an invented physical latency.

For scaling, let $m$ be the complete query budget and $S$ the number of scheduled logical steps after the chosen compilation. Quantum space-time is $mQS$. Using the source occurrence bound as a serialized logical schedule gives $O(mQG_{\rm source})$; synthesis, routing, preparation supply and decoding change $S$. The $N=35$ source's unit-duration primitive dependency depth is 496,450, before native synthesis and routing. It is not a physical runtime.

The source has 231,292 CCX operations per instrument. A seven-T CCX template contributes 1,619,044 T occurrences. The six controlled phases lower to three single-qubit phase rotations each, giving 44 rotation occurrences when combined with 26 $R_Y$ rotations. Some dyadic Fourier phases have exact Clifford/T realizations. The template count alone supplies neither a complete native compilation nor an optimized T lower bound. Rotation approximation needs its own error allocation in addition to Gaussian coarsening and floating evaluation.

A declared serialized surface-code baseline uses

$$Q_{\rm physical}=(4Q-1)(2\Delta^2-1)+Q_{\rm factory},$$

where $\Delta$ is code distance and the patch/routing factor belongs to that model. Its time must charge every compiled and routed macro, initial preparation, final readout, factory supply/retries and controller event. Physical numbers depend on those declared choices and cannot be inferred from the seven-T count alone.

### Source-bound native compilation and retained surface-code result

The separate [native/resource companion](../../assets/generated/shor/factoring-variant-resources/packet-v1/README.md) binds the exact checked 97-wire primitive chronology to actual local Ross–Selinger rotation sequences and seven-T CCX decompositions. Its line-routing rule moves qubits together for each CX and then restores their placement. This conservative rule adds $O(Q)$ CX overhead per nonlocal CX; it does not optimize the factoring layout.

| One complete $N=35$ compiled query | Recorded count |
|---|---:|
| Routed Clifford+T/instrument events | 141,113,542 |
| Routed CX occurrences | 138,990,532 |
| T plus T-dagger occurrences, including synthesized rotations | 1,621,030 |
| Initial resets / terminal readouts | 97 / 97 |

The [compiled-counts record](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/shor/factoring-variant-resources/packet-v1/compiled-counts.json) contains complete macro definitions and absolute scalars. The [ordered macro references](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/shor/factoring-variant-resources/packet-v1/ordered-macros.ndjson.gz) specify the full chronology through deterministic expansion; a flat compiled stream was not materialized. Absolute component-matrix comparisons fit no global phase. No full compiled-circuit simulation or QDK job is claimed.

Across all fourteen queries, the summed guarded numerical operator-error estimate is $0.0002781014$, within its $0.0025$ allocation. This combines actual local absolute-unitary discrepancies with a numerical guard; it is not an interval or formal certificate and does not certify Gaussian angle evaluation.

The [physical estimate](../../assets/generated/shor/factoring-variant-resources/packet-v1/physical-estimate.json) uses a serialized surface-code scenario with physical error rate $10^{-4}$ and a 1,000 ns code cycle. It evaluates five matching candidates from a fixed, hash-pinned factory/data-distance catalog, with retained data distances 11 and 15. Under the fourteen-query workload and separate $0.0025$ physical-failure and factory-availability budgets, **no retained candidate is feasible**. Physical qubits, runtime, selected distance and factory therefore remain null with an explicit failure status.

That result is a completed catalog calculation, not evidence that no surface-code implementation exists. A broader factory or distance search and improved routing can change feasibility. The model also leaves classical source construction/filter/recovery latency, useful-relation success probability and a certified Gaussian angle-evaluation bound separate. The [logical resource record](../../assets/generated/shor/regev-rv-scalable/resources.json) and native companion retain these distinctions.

Two size points demonstrate source generation, not a fitted asymptotic advantage. A co-design comparison should hold the input, accuracy, complete sample budget and physical assumptions fixed. The paper's fast arithmetic and optimal Gaussian routine are separate implementation targets; replacing either changes the measured source bound.

## Classical simulation, formalization and reproduction

Qiskit supplies circuit objects and elementary gates; the arithmetic, recurrence, sparse checks, coarse-prefix selection and rational recovery are original MIT implementations. The producer records Python 3.12.14, Qiskit 2.6.2 (Apache-2.0) and NumPy 2.5.4 (BSD-3-Clause). Floating amplitudes are binary64 and lattice arithmetic is exact rational.

The small simulator is bounded by width, sparse support, gate-state work and independent-reference allocation. The scalable builder separately caps reachable instruction storage, definition depth and generated width. Those admission limits do not promise that an arbitrary large accepted source can be simulated. The 259-wire example demonstrates generation only.

Arithmetic tests check reduced inputs, controls, borrowed dirty values and exact inverses. Sampling checks compare complete absolute complex fibers, workspace restoration and chronology, while controller checks reject malformed readout tables and retain certificate joins. No Lean formalization of this quadratic/coarse-prefix source is supplied. Formal proofs linked from the Shor chapter concern their own algorithms and do not prove correspondence for these new gate definitions.

The [manifest](../../assets/generated/shor/regev-rv-scalable/manifest.json) pins all exported payloads and executable source. The saved verifier independently rechecks retained complex fibers, literal chronology and seeded controllers; it does not rerun a complete quantum state. Its default larger-count reconstruction is source generation, and can be disabled when only checking saved evidence.

To reproduce the packet with the locked project dependencies, choose a new output directory with an existing parent:

```bash
PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  python -B scripts/generate_regev_rv_scalable.py --output /existing/parent/fresh-rv
```

That producer performs one bounded $N=35$ replay, the three CPU controllers, and the larger source export. The notebook runs only the smaller $N=5$ replay and reads the recorded factoring evidence. Static text, circuit figures and saved outputs deploy without a backend; rerunning Python cells requires a local or separately supplied Jupyter kernel.

## References

The implementation follows the explicitly cited arXiv v5 Ragavan–Vaikuntanathan construction and v3 Regev recovery reference. The code archive and generator document the local realization and its departures from those complexity models.

```{bibliography}
```
