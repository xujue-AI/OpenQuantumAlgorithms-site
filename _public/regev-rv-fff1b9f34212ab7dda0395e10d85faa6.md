---
title: "Fibonacci factoring and robust lattice recovery"
description: "An original inverse-paired Fibonacci oracle, complete ideal readouts, exact support filtering, and explicit resource limits."
downloads:
  - file: ../../notebooks/regev_rv_factoring.ipynb
    title: "Bounded Fibonacci factoring notebook"
  - file: ../../assets/generated/shor/regev-rv/packet.zip
    title: "Source, tests and saved results"
---

:::{note} Executed scope

The fixed $N=35$ instrument is a complete **76-wire** literal-gate circuit. One bounded sparse replay produces its complete ideal joint readout table and clean-workspace check; its coordinate marginal agrees with an independent modular-fiber Fourier calculation. Three seeded CPU controllers each draw fourteen complete readouts, filter the coordinate observations, and return certified factors 5 and 7. The larger $N=323$ example is an actual 118-wire streamed source; its state and factor success have not been simulated.

This implementation follows the inverse-paired Fibonacci schedule and the support-filtering procedure. Its schoolbook/ripple multiply-add costs $O(n^3)$, and its Gaussian loader explicitly pays for a full prefix table. The paper's fast arithmetic, efficient Gaussian preparation and general corruption theorem are not validated here. Native rotation synthesis, complete physical resources, a reproduced formal proof and a real notebook-kernel execution remain open.
:::

## Motivation and intuition

[Regev sampling](regev.md) replaces a single period with relations among several small squared primes. Ragavan and Vaikuntanathan reduce the workspace required by its arithmetic, and separately modify classical recovery to handle noisy samples under additional assumptions {cite:p}`rv_ragavan_v5`.

Repeated squaring stores or reconstructs large intermediate values. A Fibonacci exponent representation supports a reversible recurrence with two live accumulators. Storing each residue together with its modular inverse makes multiplication reversible while restoring borrowed dirty scratch. Each selected prime product is built when needed and then uncomputed.

For supplied distinct prime roots $b_i$, let $a_i=b_i^2$ and

$$f(x)=\prod_{i=1}^d a_i^{x_i}\bmod N,
\qquad \mathcal L=\{u\in\mathbb Z^d:\prod_i a_i^{u_i}=1\pmod N\}.$$

A recovered relation gives $r=\prod_i b_i^{u_i}\bmod N$. Only after checking the modular relation, $r^2=1\pmod N$, and a nontrivial gcd does the controller accept a factor. For example, the relation $(1,1)$ gives $r=6$ at $N=35$. Known relations and factors do not supply constants to the quantum constructor or labels to the filter.

The admitted quantum source has odd $N$, distinct prime roots coprime to $N$, a bounded grid and sufficient scratch. A root-gcd screen refuses quantum construction if it already supplies a factor. This companion is a fixed-input sampling and recovery implementation, rather than a complete adaptive integer-factoring driver.

## Fundamental circuit and complexity

Write $n=\lceil\log_2N\rceil$, $D=2^\ell$, and $K$ for the number of retained Fibonacci columns. The Gaussian amplitude is proportional to

$$\exp\!\left[-\pi\|x-D\mathbf1/2\|^2/R^2\right],\qquad x_i\in\{0,\ldots,D-1\}.$$

The constructor requires $R>\sqrt{2d}$ and $2\sqrt d R\le D<4\sqrt d R$. It prepares the coordinates with explicit controlled $R_Y$ decompositions. Conditional probabilities use squared amplitudes. An unsigned encoding of the centered exponent allows the modular oracle to compute $f(x)$ directly. Every coordinate then receives the positive-sign QFT, with kernel $D^{-1/2}e^{2\pi ixy/D}$.

The v5 manuscript describes $O(n\log n)$ workspace, $O(n^{3/2}\log n)$ gates per quantum run and $O(\sqrt n)$ independent runs in its efficient arithmetic model {cite:p}`rv_ragavan_v5`. Those are reference statements with number-theoretic and recovery assumptions. The literal implementation below has different gate complexity and supplies no theorem-regime advantage.

### Inverse-paired multiplication and Fibonacci exponentiation

The original multiply-add component implements

$$|a,b,t\rangle\longmapsto|a,b,t+ab\bmod N\rangle$$

on reduced targets, using $n^2$ doubly-controlled constant modular additions with weights $2^{i+j}\bmod N$. Each addition is a literal ripple circuit. There are no arithmetic matrices, symbolic product gates or lookup-table oracles. Scratch is restored; zero, one or two external controls are supported. Its actual source work grows cubically with $n$.

Following Lemma 5.2's paired construction, six multiply-add calls and two register swaps update a residue/inverse pair while restoring an arbitrary reduced dirty value. The code tests coherent complex amplitudes, including borrowed nonzero values. A clean high bit together with $n-1$ inactive Fibonacci digit wires supplies the reduced dirty register during exponentiation.

The greedy reversible encoder preserves the coordinate and creates digits $e_{ij}$ such that $x_i=\sum_j e_{ij}F_j$. At $D=8$ the retained columns are $(1,1,2,3,5,8)$. Descending through them, the circuit updates the accumulator pair, constructs the on-demand column product and its inverse from the input primes, multiplies the accumulator, uncomputes the column, and swaps the two accumulators.

After the recurrence, the source copies the modular output into a separate register and reverses the entire arithmetic core. Thus all Fibonacci digits, accumulator pairs, column pairs and temporary workspace are zero before the Fourier/readout stage. Initial resets and terminal measurement of **every wire** are present.

## Small circuit and independent answer

The saved fixed input is $N=35$, $b=(2,3)$, $d=2$, $\ell=3$, $R=5/2$, $T=2$. Six coordinate wires, twelve Fibonacci digits and fifty-eight arithmetic/output wires give 76 wires in total.

```{figure} ../../assets/generated/shor/regev-rv/full-source-overview.svg
:alt: Original grouped overview of Gaussian input, Fibonacci digit construction, inverse-paired arithmetic, output copy, full inverse, QFT and all readouts.

An original grouping of the complete source. Each box expands into literal gates in the downloadable QASM.
```

```{figure} ../../assets/generated/shor/regev-rv/gaussian-circuit.svg
:alt: Every primitive of the actual two-wire Gaussian loader with D4 and radius three halves.

An inspectable two-wire loader at $D=4,R=3/2$. This figure is a separate bounded component; the $N=35$ instrument uses three-wire loaders at $D=8,R=5/2$.
```

The independent answer evaluates modular powers classically, groups Gaussian amplitudes by their modular image, and Fourier-transforms each fiber. It does not import the circuit's arithmetic builder:

$$p(y)=\frac{1}{CD^d}\sum_e\left|\sum_{x:f(x)=e}
e^{-\pi\|x-D\mathbf1/2\|^2/R^2}e^{2\pi i\langle y,x\rangle/D}\right|^2.$$

Here $C=\sum_x e^{-2\pi\|x-D\mathbf1/2\|^2/R^2}$ normalizes the input probability over the finite grid.

The saved reader also independently evaluates each **joint** image/coordinate probability with a scalar DFT. Its certificate check reads saved bytes; it does not replay the quantum source.

| Actual fixed source check | Result |
|---|---:|
| Literal primitive events | 1,562,318 |
| Largest coordinate probability discrepancy | $9.03\times10^{-17}$ or less |
| Norm and workspace-zero mass | $1.0000000000000018$ |
| Peak sparse support | 384 |
| Actual gate-state applications | 100,002,981 |
| Resets and terminal readouts per instrument | 76 each |
| Unit-duration source dependency depth | 1,156,289 |

The [full result](../../assets/generated/shor/regev-rv/quantum-result.json) retains all joint rows, with $q_0$ least significant. The replay is an ideal CPU calculation from a declared zero input. It supplies no QPU shots or noisy reset/readout model.

## Support filtering, recovery and retained failures

Each controller draws $m=14$ complete 76-bit outcomes from the producer-bound joint Born table and keeps $k=10$ coordinates after exact rational support filtering. The finite corruption experiment uses an exact $p=1/10$ Bernoulli ticket and additive uniform torus-grid perturbations at resolution 256, with the identity map. Corruption flags are retained for later diagnostics and never passed to filtering or recovery.

Algorithm 6.1's filter constructs the exact block matrix

$$H=\begin{pmatrix}A I_d&A W_E\\0&I_{|E|}\end{pmatrix}.$$

Here the columns of $W_E$ are the observed $d$-coordinate torus samples at the current indices. An integer denominator clears the rational entries, and the row-based LLL implementation runs on $H^T$. It produces a short column combination; nonzero sample coefficients select indices. The record retains the combination coefficients and integer lattice row, and verifies their join. Empty support remains a no-progress failure. The number of retained indices and LLL work have explicit bounds.

Recovery then uses exact LLL, the published Gram–Schmidt prefix rule, and recomputed modular/gcd certificates {cite:p}`rv_regev_v3,rv_ragavan_v5`.

:::{important} Version-specific recovery-matrix discrepancy

The v5 PDF's displayed Algorithm B.1 has an unscaled lower-right identity, while its Lemma B.4 proof and Regev v3 Lemma 4.4 use $S I$. The implementation exposes both choices. Its default `regev_proof_consistent` embedding is

$$B=\begin{pmatrix}I_d&S W\\0&S I_k\end{pmatrix}.$$

This is the rational **row basis**; the implementation clears denominators before LLL. The columns of $W$ are the $k$ retained coordinate samples.

The alternative `literal_rv_v5_display` is a retained diagnostic. On the separately supplied exact synthetic dual samples, it returns no factor; the proof-consistent embedding returns factor 5. The diagnostic is neither quantum-source input nor a correction authorized by the authors. We make no claim about the unread journal body or any later version.
:::

| Seed | Complete CPU draws | Selected corrupted indices | Certified factors |
|---:|---:|---|---|
| 7 | 14 | none | 5, 7 |
| 17 | 14 | 3, 7 | 5, 7 |
| 23 | 14 | 2, 6, 9 | 5, 7 |

These selected corruptions remain visible; success does not establish perfect classification. The $A=64$ comparison reprocesses the same readouts with zero additional draws. There is **one** quantum-source replay and 42 CPU categorical draws across these cases. The current small Gaussian scale fails sufficient recovery-regime checks, and finite well-spread and short-relation assumptions remain unproved. The theorem-admission flag is always false.

## End-to-end accounting and fault tolerance

The explicit workspace is

$$Q=d(\ell+K)+9n+4.$$

The source's conservative scaling combines the paid multiply-add, constant multipliers, digit encoder, QFT and table loader:

$$O\!\left(K(n^3+dn^2)+dK\ell^2+d\ell^2 2^\ell\right).$$

It is a source construction bound, rather than a fitted physical scaling curve. A complete provision charges all fourteen instruments per controller, including resets, failed samples and full readout: **21,872,452 source events, 1,064 resets and 1,064 retained bits**. Three cases retain 3,192 readout bits. Classical input checks/constants, filtering, lattice recovery and final certificates also execute; their classical latency is not assigned to a quantum clock.

The source has 546,060 CCX events per instrument. A declared seven-T Toffoli template would contribute 3,822,420 T instructions, with 160 continuous rotations after controlled-phase lowering. This is a conditional template count, with an unrealized per-occurrence synthesis allocation of $1/448000$. It supplies no optimized T lower bound, concrete approximation certificate or complete Clifford+T compilation.

| Generated source | $n,d,\ell,K$ | Wires | Primitive events | Evidence |
|---|---|---:|---:|---|
| $N=35,b=(2,3)$ | $6,2,3,6$ | 76 | 1,562,318 | Full bounded ideal source replay |
| $N=323,b=(2,3,5)$ | $9,3,4,7$ | 118 | 5,791,220 | Stream generation only |

The larger stream has dependency depth 4,276,775 and an expanded QASM size of 113,939,098 bytes. It materializes component templates, rather than a complete large circuit or state. Compared with the existing 28-wire simple Regev example, the tiny Fibonacci source uses more wires and many more gates. These two size points demonstrate generator behavior, not an observed space advantage or a theorem-regime asymptotic fit.

**The original ledger contains no physical-qubit, time, code-distance or factory estimate; the separate source-matched study below evaluates conditional resources.** The ledger excludes unresolved rotation synthesis/scalars, scheduling/routing, factory supply/retries, physical reset/readout faults, classical controller/compiler time and external I/O. The surface-code baseline stays frozen. A co-design comparison must fix the same input, precision, success and physical assumptions before assigning space-time savings.

## Classical simulation, formal availability and reproduction
The sparse simulator is bounded separately at 8,192 amplitudes and 150 million gate-state applications. Whole-request work/support and the 4,096-cell reference limit are checked before constructing a circuit or allocating a probability table. Source construction has a two-million-primitive limit and at most 128 wires. The streaming route has an eight-million-primitive limit, 256 MiB expanded QASM limit and a 180-second soft deadline. A refusal or partial output is retained; these limits do not promise execution of every accepted parameter combination.

The arithmetic tests cover reduced basis inputs, outer controls, inverse cancellation on dirty full component states, and an independent Qiskit complex-state check without fitting global phase. Main tests cover exact Fibonacci encoding, coherent inverse pairs, full tiny Fourier laws, chronology agreement between compilers, rational filter/certificate joins and admission failures. A linked Lean or Coq proof for Shor does not establish correspondence for this Fibonacci source. No reproduced formal artifact is included.

The [notebook](../../notebooks/regev_rv_factoring.ipynb) is prepared with a bounded $N=5$ demo, a complete joint-law check, an inspectable loader and saved $N=35$ recovery rows. It verifies pinned saved bytes before importing source. The companion notebook is executed in the locked Python 3.12 environment. The static page and saved figures need no backend; changing parameters requires a local or separately supplied kernel.

The review supplies these exact packet anchors: manifest `3057c564a6fc446097d1eb3c8e9d4cc2dbdea5c4f0dff778a7ca094f8c7e0ae3`, archive `15c2daad2fb730126d0055ffc43a8c6562231ae7b8078b3ee050731b28df2f66`, and reader `8687b12b7b0ddb9f5aef93b4a0dfed981cea18a3d9020096a13d71d45a6f9394`. Check the reader hash before executing it, then run the stdlib reader with the locked Python interpreter in isolated mode. The [packet README](../../assets/generated/shor/regev-rv/README.md) gives the exact invocation. Keep the authenticated packet unchanged; regenerate into a new directory outside it and suppress bytecode/pytest cache writes:

```bash
python -B code/scripts/generate_regev_rv.py --output /existing/parent/fresh-results
PYTHONPATH=code/src python -B -m pytest -p no:cacheprovider -c code/pyproject.toml \
  code/tests/test_regev_rv.py code/tests/test_regev_rv_arithmetic.py
# Generate the larger source only, with no state simulation:
python -B code/scripts/generate_regev_rv.py --source-only \
  --output /existing/parent/fresh-stream
```

The original source and tests are MIT. Exact dependency versions and licenses are in the packet: Qiskit 2.6.2 (Apache-2.0), NumPy 2.5.4 (BSD-3-Clause) and the full project lock, using Python 3.12.14. Qiskit supplies the circuit object and elementary decompositions; the arithmetic, recurrence, sparse validator and exact recovery code are original. Project dependencies present in the lock are not evidence that their physical or formal tools executed.

```{include} ../../fragments/resources/20261125/shor-regev-rv-surface.md
```

```{include} ../../fragments/resources/20261125/shor-rv-original-procedure-fidelity.md
```

## References

The implementation follows the inspected arXiv **v5** body, whose margin is dated April 30, 2025 and title page May 2, 2025. The associated Journal of Cryptology DOI is a bibliographic successor; its body was not obtained. The recovery comparison follows Regev arXiv **v3**. Exact-version references avoid silently transferring a claim between manuscripts.

```{bibliography}
```
