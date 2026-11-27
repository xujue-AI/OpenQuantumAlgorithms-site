---
title: "HDQI with certified nonlinear decoding"
description: "A constructed reversible decoder, a five-term Pauli example and bounded polynomial-state checks."
---

## Motivation and intuition

Hamiltonian decoded quantum interferometry (HDQI) prepares a mixed quantum state
whose energy distribution is shaped by a polynomial. An address register first
labels coherent Pauli products. Applying those products to half of a Bell state
records their binary syndromes; decoding clears the address so the branches can
interfere. Restoring the Bell coordinates leaves a purification of

$$
\rho_P(H)=\frac{P(H)^2}{\operatorname{Tr}[P(H)^2]}.
$$

This page extends the [cap-three implementation](hamiltonian-dqi.md) with an
actual nonlinear decoder. It follows the exact November 16, 2026 version of Bu,
Gu and Li {cite:p}`hdqi_bu_gu_li_v2_2026`. A polynomial-shaped state is the output;
its accuracy as a Gibbs or ground state needs a separate approximation argument.

:::{note} Bounded circuit checks passed; synthesis and notebook execution remain separate
Six complete positive CPU examples agree with independent purification and
density calculations, with maximum absolute errors below $1.6\times10^{-13}$.
Two deliberately changed circuits fail those checks. The
[notebook](../../notebooks/hdqi_decoder_extension.ipynb) has four original code
cells and is executed in the locked Python 3.12 environment. All arbitrary RY rotations remain
unsynthesized. No measured hardware runtime or local formal proof is claimed.
:::

## Fundamental method and decoder promise

Write $H=\sum_{i=0}^{m-1}c_iP_i$, with distinct nonidentity Pauli words written
q0 first. The inputs are exact rational real coefficients and a real polynomial
$P$ of degree $\ell$, with $P(H)\ne0$. Let
$M\in\mathbb F_2^{2N\times m}$ map a selected subset $y$ to its binary Pauli
syndrome. The decoder must satisfy

$$
D\,|y\rangle|My\rangle=|0^m\rangle|My\rangle
\qquad\text{for every }|y|\le\ell.
$$

The promise includes all such labels, even if a chosen reference amplitude is
zero. If two allowed labels share a syndrome, a unitary cannot erase both.
Equivalently, with $C=\ker M$, the minimum nonzero codeword weight must obey
$d(C)>2\ell$. A trivial kernel has infinite distance. This condition certifies
existence; an efficient decoder still needs a concrete construction.

Our implementation row-reduces $M$, records the reversible syndrome operations
and constructs fundamental kernel relations. Their supports define **code
components**. Anticommutation components instead define reference-MPS sites;
the two partitions can differ. We check direct-sum syndrome ranks and enumerate
every nonzero local codeword to certify the distance.

The generic decoder loops over local kernel offsets, counts the complete
candidate weight, XORs the unique allowed candidate into the incoming address,
and reverses the count, comparison and temporary syndrome changes. A local
component of length $L$ needs $b=\lceil\log_2(L+1)\rceil$ counter bits, one flag
and $\max(0,b-2)$ clean AND bits. No address-sized candidate register is needed.
Its $2^k$ candidate dependence is charged, with local nullity $k\le8$.
Unpromised inputs retain a reversible address translation; the syndrome and
clean work are restored. The fresh reset prefix belongs to the test frame,
while the unitary decoder body acts on supplied inputs after that prefix.

The total-Hamiltonian reference MPS remains part of the circuit. Pauli products
run in decreasing chronological index order, preserving their increasing-index
operator product and all Y/Bell phases. Decoding does not fit or discard a
relative phase.

## Small decoder circuit and important variants

Take

$$
(P_0,P_1,P_2,P_3,P_4)=(XI,ZI,IX,IZ,YY).
$$

These five terms form one connected anticommutation component. The syndrome
matrix has rank four, with kernel $\{0,11111\}$ and distance five. Radius two is
therefore admissible despite dependent columns. If the four transformed pivot
bits are $t$, the zero-free candidate is $(t,0)$; its alternative is the
five-bit complement. Choose the complement when $|t|\ge3$.

```{figure} ../../assets/generated/hdqi-decoder-extension-editorial/decoder-circuit.svg
:alt: Two panels show every logical gate of the five-term reversible decoder, including basis changes, address correction and clean uncomputation.

The original drawing follows the saved gate records in chronological order.
Its 34 CCX blocks each expand to the exact fifteen-gate word in the source:
$34\times15+27=537$ body primitives. The separate fresh frame has twelve resets.
Address wires are $A_0,\ldots,A_4$; three work bits return to zero.
```

For a concrete branch, let $y=(0,0,0,0,1)$ select $YY$. Its physical syndrome
$(z_0,z_1,x_0,x_1)$ is $(1,1,1,1)$. The particular solution is
$(1,1,1,1,0)$, so the correction flag selects its complement
$(0,0,0,0,1)$. XORing that leader clears the incoming address. The flag is
uncomputed from the unchanged syndrome controls. This branch is among the
saved exhaustive decoder checks.

The complete quadratic example uses

$$
(c_0,\ldots,c_4)=\left(1,-\frac12,\frac34,-\frac13,\frac25\right),
\qquad P(x)=1-\frac{x}{4}+\frac{x^2}{16}.
$$

It has sixteen wires and 5,899 primitive operations, including every reset,
reference rotation, controlled Pauli, decoder and Bell transform. Download the
[full primitive QASM](../../assets/generated/hdqi-decoder-extension/generated/M5-quadratic.qasm.gz)
or the [decoder gate records](../../assets/generated/hdqi-decoder-extension/checks/m5_radius2-decoder-source.json).

Two other examples expose important boundaries. The words
$(XII,ZII,YZI,IIZ,IZZ)$ have anticommutation groups of sizes three, one and one,
but their syndrome images overlap; they require a joint code component.
The radius-one example $(XI,ZI,IX,YI,XX)$ has rank three and nullity two,
exercising four generic coset candidates. A radius-three promise for the
five-term distance-five code is refused, as is radius two for $(XII,ZII,YII)$.

The saved failure cases remove the nonlinear correction or swap adjacent
anticommuting Pauli-access blocks in the cubic example. The first leaves
nonzero address mass; the second changes the output even with clean work.
Both are detected by absolute state and density comparisons.

## End-to-end logical resources and size scaling

Repeat the five-term block on $R$ disjoint pairs of data qubits, so $N=2R$.
A coupled MPS prepares one polynomial of the **sum** Hamiltonian. The code has
rank $4R$, global nullity $R$, local nullity one and distance five.

| Data qubits $N$ | Logical wires | Primitive operations per fresh preparation |
|---:|---:|---:|
| 2 | 16 | 5,899 |
| 4 | 25 | 15,499 |
| 8 | 43 | 34,711 |
| 16 | 79 | 73,123 |
| 32 | 151 | 149,959 |
| 64 | 295 | 303,631 |

The materializer admits at most 129 data qubits, 384 terms, degree four,
anticommutation reference components of size five, 1,024 total wires and 500,000
primitive operations. The source-generation deadline is cooperative and at most
60 seconds; it does not preempt an already running library factorization.

These larger sources are generated, not simulated. The $R=64$ attempt exceeds
the 500,000-gate cap and is retained as a refusal. At $N=64$, the explicit
T/T-dagger count is 130,102, with 890 unsynthesized RY gates. The primitive
operation dependency depth is 173,592; width times that depth is 51,209,640.
These are logical gate-layer counts, without physical gate durations or routing.

At fixed degree and local component size, the decoder and reference quantum
gate bodies scale as $O(R)$. Width and the observed dependency depth are also
$O(R)$, giving an $O(R^2)$ logical width-times-depth proxy. Dense input storage
already has $mN=10R^2$ symbols. Pairwise full-word graph processing has an
$O(m^2N)$ bound per pass. Exact elimination, kernel/distance certification,
rational matrices, rotation construction and serialization remain actual
classical work. Input rationals are limited to 64 bits and exact intermediate
values to 4,096 bits; local floating residuals do not certify a uniform
large-source rounding error.

Every fresh preparation initializes all wires and executes the complete
reference, access and decoder. Its state-output contract discards the non-B
registers; physical discard durations were not modeled in the original packet; the separate resident-state study below assigns explicit conditional durations. For ideal independent
Pauli outcomes in $[-1,1]$, a Hoeffding allocation with mean error $\epsilon=0.1$
and failure $\delta=0.05$ gives

$$
S=\left\lceil\frac{2\log(2/\delta)}{\epsilon^2}\right\rceil=738
$$

complete preparations and readouts. At $N=64$, the generated workload is
224,127,648 operations, 217,710 initializations and 47,232 B-wire measurements.
This is a conditional logical count, not a hardware or seeded-sampling result.

### Fault-tolerant baseline

The frozen surface-code baseline is unchanged. Explicit T counts remain partial
while RY rotations require synthesis. A complete comparison must allocate
accumulated reference/rotation errors and add routing, factories, controller
latency, physical initialization/discard/readout and all repeated fault costs.
No new physical mapping or architecture improvement is inferred from these
logical counts.

## Classical simulation, reproduction and formalization
The [source-bound packet](../../assets/generated/hdqi-decoder-extension/packet.zip)
and [manifest](../../assets/generated/hdqi-decoder-extension/manifest.json) contain
the literal source, generator, independent references, full small-state arrays,
failures and limits. From an unpacked packet, use a new output directory:

```bash
python -B code/run_generation.py --output-dir /tmp/hdqi-new-sources
python -I -B code/run_independent_decoder_checks.py \
  --source code/hdqi_decoder_extension.py \
  --reference-sha256 f64a041cdef854278c943002946d7d590c83455f94d860e8be1e78c6835a9d08 \
  --out /tmp/hdqi-new-checks
```

The supplied checker uses at most eighteen SDK wires and 30,000 primitives,
sixteen standalone wires and 100 million aggregate scalar-work units. Every
literal body executed in the supplied suite is below 10,000 primitives. Its
shared SDK validator does not impose a separate 10,000-gate limit on arbitrary
future reader calls. No output phase or normalization is fitted. No HDQI-specific
Lean/Rocq proof is adopted or reproduced.

The [locked environment](../../requirements-lock.txt) uses
[Qiskit](https://github.com/Qiskit/qiskit) 2.6.2 for standard gates and CPU
statevectors ([Apache 2.0 license snapshot](../../assets/generated/hdqi-decoder-extension-editorial/licenses/qiskit-2.6.2-LICENSE.txt)),
and [NumPy](https://github.com/numpy/numpy) 2.5.4 for bounded numerical arrays
([installed license snapshot](../../assets/generated/hdqi-decoder-extension-editorial/licenses/numpy-2.5.4-LICENSE.txt)).
NumPy's core license is BSD 3-Clause; its distribution also carries bundled
third-party notices, retained in that snapshot. Exact installed metadata and
license hashes are recorded in the
[package evidence](../../assets/generated/hdqi-decoder-extension-editorial/package-evidence.json).
The implementation, explanation and SVG drawing are original project work under
[MIT](../../LICENSE). No upstream HDQI-specific implementation is adopted.

```{include} ../../fragments/resources/20261125/optimization-hdqi-decoder-surface.md
```

## References

Bu, Gu and Li, *Hamiltonian Decoded Quantum Interferometry for General Pauli
Hamiltonians*, arXiv:2601.18773v2, November 16, 2026, Eq. (8), Remarks 1–2 and
Theorems 28 and 30 {cite:p}`hdqi_bu_gu_li_v2_2026`. This authenticated cached
version is the primary; no newer version or successor is verified here.

## References

```{bibliography}
```
