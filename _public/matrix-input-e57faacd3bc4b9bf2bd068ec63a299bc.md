---
title: "Matrix-input HHL and QSVT inverses"
description: "Constructed sparse-table access, complex-vector preparation, distinct QPE and QSVT inverse circuits, source-error bounds and complete repeated-work ledgers."
downloads:
  - file: ../../notebooks/matrix_input_linear_systems.ipynb
    title: "Executable companion"
  - file: ../../assets/generated/linear-systems/matrix-input/packet.zip
    title: "Source, circuits and checked examples"
---

## Motivation and intuition

A quantum linear-system algorithm prepares a state proportional to
$A^{-1}|b\rangle$. A useful application then measures a specified observable
of that state. Constructing the matrix access and loading $b$ are part of the
algorithm {cite:p}`matrix_input_hhl2009,matrix_input_qsvt2019`.

This page extends the [dyadic HHL baseline](../linear-systems.md) and
[interval reciprocal QSVT](reciprocal-qsvt.md) with exact sparse input tables
and arbitrary complex-vector tables. It provides two distinct circuits: a
finite-clock-compensated QPE inverse and an actual QSVT phase sequence.

:::{note} Checked circuits; repeated sampling and physical mapping remain separate
Four complete small CPU examples agree with independent classical solves.
Their source-bound Pauli-mean bias is below 0.01. The finite repeated-work
plans target total mean error below 0.05 and ideal failure at most 0.01;
these are unsampled logical plans. Larger circuits are generated without
state simulation. Arbitrary rotations remain unsynthesized, physical
qubits/runtime are uncomputed, and the companion notebook is executed in the locked Python 3.12 environment.
:::

## Input, actual access and preparation

The input is a list of exact complex entries $(r,c,A_{rc})$ for an
$N\times N$ matrix, where $N=2^n$. Missing entries are zero. Duplicate
entries and non-Hermitian tables are rejected. Real and imaginary parts are
bounded rational numbers. The vector is a full table of $N$ complex entries.

Group entries by the XOR row offset, then apply an exact Walsh transform to
each group. This constructs

$$A=\sum_j a_jP_j,\qquad \alpha=\sum_j|a_j|,\qquad B=A/\alpha.$$

The source retains identity terms and signs. Binary-tree rotations prepare
the weights $|a_j|/\alpha$; label predicates control the actual Pauli letters
and coefficient signs. Unpreparation reverses the emitted loader. The
zero-label block of $\mathcal B=P^\dagger\mathrm{SELECT}P$ is $B$.
No matrix or eigenvector is inserted as a quantum gate.

Complex-vector preparation uses emitted RY multiplexors and relative phase
gates {cite:p}`matrix_input_mottonen2005`. Its global phase is retained in the Python/primitive source. Exact
norms, tree probabilities and independent trigonometric enclosures connect
the emitted source to the requested input.

Input costs are explicit. With $r$ distinct XOR offsets, the Walsh stage
pays $rNn$ exact add/subtract operations and inspects $rN$ candidates.
The full vector table costs $O(N)$ storage. Its emitted parity networks and
probability-tree/Walsh preprocessing cost $O(nN)$ work. This
representation supplies no free QRAM or generic logarithmic input-loading
advantage. The source admits at most 12 data qubits, 65,536 sparse entries,
128 nonzero Pauli terms and 500,000 materialized primitive actions; unsupported
cases are refused without truncation.

## Fundamental algorithms and important variants

### QPE inverse with a compensated finite clock

The gate-built controlled walk is
$Q=(2\Pi_0-I)\mathcal B$. Its two phase branches encode
$x=\cos\theta$ for each eigenvalue $x$ of $B$
{cite:p}`matrix_input_qubitization2019`. PREPARE and its literal inverse remain
unconditional; SELECT and the reflector retain their external control and
the reflector's conditional minus sign.

The fundamental regularized reciprocal table remains available separately.
The checked endpoint uses a finite-clock-compensated polynomial. Let
$M=2^m$, $K=M/2$, and prepare the clock uniformly on $0\le t<K$ by Hadamards
on its lower $m-1$ bits. After the full $M$-point inverse Fourier transform,
write $a_k$ for the coefficients of the half-scaled target
$p(x)=c h_b(x)/2$ and apply a signed flag rotation with amplitude

$$r_y=\sum_{k=0}^d\frac{a_k}{1-k/K}
\cos(2\pi ky/M),\qquad d<K,$$

where the $k=0$ denominator is one. Inverse QPE and zero-clock projection
implement $\sum_k a_kT_k(B)$ exactly in the ideal source model. The half-support
clock prevents the aliased frequency $M-k$ from entering its kernel. The
earlier full-support proposal is a retained failed control.

This compensation is an original derivation, not a transferred HHL theorem.
The exact condition $\sum_{k\ge1}k|a_k|/(K-k)\le1/4$, together with a
half-scaled target bound, ensures $|r_y|\le3/4$. The circuit pays for all
$M$ flag bins, $K-1$ forward and $K-1$ inverse walk occurrences, the extra
Fourier bit and every postselection/readout operation.

### Actual QSVT reciprocal sequence

For a promised signed gap $\delta\le|x|\le1$, define

$$
s_0=\frac{1+\delta^2}{1-\delta^2},\qquad
h_b(x)=\frac{1-T_b((1+\delta^2-2x^2)/(1-\delta^2))/T_b(s_0)}{x}.
$$

The removable value at zero is zero. This is an odd polynomial of degree
$2b-1$, with relative inverse error $E=1/T_b(s_0)$ on the signed interval.
The bound $|h_b(x)|\le\sqrt{2b/\delta}$ permits the exact scale
$c=1/\lceil\sqrt{2b/\delta}\rceil$. At $\delta=1$, the source uses the exact
special case $h(x)=x$.

An actual sequence alternates the constructed Hermitian access and projector
phases, with a real-part flag. A deterministic phase fit is followed by an
independent rational coefficient certificate for the exact stored binary
phases. A grid diagnostic alone does not issue that certificate. The QSVT
endpoint uses this sequence; it does not use the QPE table.

The degree scales as $O(\delta^{-1}\log(1/E))$ before the degree-63 refusal.
This improves polynomial degree over the geometric baseline. Its normalization,
acceptance, fitting, loading and repeated measurements still determine the
complete cost; no optimal full-workload claim is made.

### Signed and nonsymmetric matrices

QSVT supports signed Hermitian spectra. For a general nonsymmetric table $C$,
the source explicitly builds
$\begin{pmatrix}0&C\\C^\dagger&0\end{pmatrix}$ and loads $(b,0)$.
Its inverse lies in the other sector and represents $C^{-1}b$.
The source admits this inverse only when the sufficient singular-gap
certificate $|\operatorname{tr}(C)/N|-\|C-\operatorname{tr}(C)I/N\|_F>0$
supports the promised normalized interval. Some invertible tables are refused
by this sufficient test. The doubled input, registers, preparation and
readout are charged. The checked
HHL endpoint requires its separate positive-gap certificate.

## Small circuit and independent answer

![Complete small signed inverse circuit](../../assets/generated/linear-systems/matrix-input/small-exact-inverse.svg)

This literal small QSVT circuit uses $A=Z$ and
$b=(1+i/3,\,1/2-i/4)$. Here the degree-one polynomial $p(x)=x$ is the exact
inverse on the signed spectrum. Its independently checked output has
$\langle X\rangle=-24/41$, $\langle Y\rangle=24/41$ and
$\langle Z\rangle=23/41$. It is an exact small illustration, separate from
the following noncommuting approximate-inverse benchmark.

The primary input is

$$
A=\begin{pmatrix}3&1/2+i/3\\1/2-i/3&2\end{pmatrix},\qquad
b=\begin{pmatrix}1+i/3\\1/2-i/4\end{pmatrix},\qquad\alpha=23/6.
$$

Both algorithms use the same input and degree-19 reciprocal at $\delta=0.3$.
The independent normalized classical answer is $\langle Z\rangle=0.4740857079$.

| Checked source | Logical wires | Core primitive actions | Observed acceptance | Observed Z bias |
|---|---:|---:|---:|---:|
| QSVT | 5 | 2,115 | 0.01716516 | 0.00017642 |
| Compensated QPE/HHL | 11 | 12,473 | 0.00429129 | 0.00017642 |
| Signed Hermitian QSVT | 5 | 2,115 | 0.02185256 | 0.00441292 |
| Nonsymmetric-table dilation QSVT | 8 | 13,509 | 0.02400587 | 0.00562060 |

The complete state, normalized solution and absolute signal branch are checked.
No fitted phase or repair of the output state is used. The
[primitive sources and measured QASM](../../assets/generated/linear-systems/matrix-input/packet.zip)
retain all gates. The exact demo includes separate X and Z readout exports; the X export
matches its figure. Numeric QASM preserves P as U1; its omitted overall scalar
is recorded explicitly in the primitive JSON. These QASMs are measured trials,
not phase-preserving external controlled inverse oracles.

## Source error, success and complete repeated work

Let $\|B'-B\|\le\ell$ bound actual loading and
$\|v'-v\|\le\beta$ bound input preparation. The source checks
$\delta\le g-\ell$ for a certified true gap $g$. The inverse-input discrepancy
is bounded by $D=\beta/\delta+\ell/(\delta g)$. Phase/Fourier/table enclosures
are tied to reconstructed primitive source and its certificate-bearing metadata.

For QSVT, a uniform phase error $\epsilon$ gives a Pauli-bias bound
$2(E+\epsilon/c)+4D$ and success lower bound
$[c(1-E)-\epsilon]^2$. The compensated QPE source uses its accepting-table and
forward/inverse Fourier errors with its half scale. Bounds refer to ideal
emitted gates; IEEE/backend errors, native synthesis and physical faults are
excluded.

The default finite mean plan has 13,315 accepted samples, statistical error
0.03 and statistical/empty-slot failure allocations 0.005 each. The success
lower bound requires 1,209 attempts per slot for QSVT and 4,834 for HHL:
16,097,835 and 64,364,710 complete capped attempts. Including every fresh
reset, preparation, access, inverse, flag/clock and readout, they charge
34,207,899,375 and 804,237,051,450 primitive actions respectively. These
workloads were not sampled; they illustrate why core degree alone understates
the resource demand.

The [size and conditioning data](../../assets/generated/linear-systems/matrix-input/scaling.csv)
generate both methods at $n=1,2,3,4,6$. All source-size rows are unsimulated.
Conditioning rows at gaps 0.75, 0.5, 0.25 and 0.125 generate QSVT degrees
7, 11, 23 and 47, respectively. The explicit active family, full vector table,
gap, accuracy and variable parameters are recorded in the ledger.

The [surface-code appendix](../../appendices/fault-tolerance.md) supplies the
frozen baseline. The new source has partial explicit T counts and arbitrary
RY/RZ/P rotations. Synthesized words, routing, holding/reset/readout/controller
durations, code distance, factories and physical faults remain uncomputed;
no new physical-qubit/runtime or co-design result is supplied.

```{include} ../../fragments/resources/20261125/matrix-input-resources-final.md
```

```{include} ../../fragments/resources/20261125/matrix-conditioning-resources-20261126.md
```

## Reproduce, simulate and formalize
From the repository root, use the locked Python 3.12 environment:

```bash
python -B scripts/verify_matrix_input_linear_systems_saved.py
python -B scripts/generate_matrix_input_linear_systems.py --output /tmp/matrix-qls-new
python -B scripts/generate_matrix_input_linear_systems.py --source-only --data-qubits 6 \
  --output /tmp/matrix-qls-size-new
```

From the root of a complete downloaded packet:

```bash
python -B code/scripts/verify_matrix_qls_saved.py . \
  --manifest-sha256 02100c6c20abee1a1118c5c7d46d7ca08585d97b26ed6ad7c494037745534d2b
PYTHONPATH=code/src python -B -m matrix_qls --output /tmp/matrix-qls-packet-new
```

The canonical saved verifier embeds the release manifest and ZIP pins.
These checks establish closed saved-artifact consistency; they do not rerun
scientific certificates or CPU simulations.

Source generation and simulation have separate limits: state checks admit at
most 15 total wires and 1.5 billion reserved gate-state updates. Larger source
rows supply no output-state validation. No Lean/Rocq correspondence proof has
been reproduced for this implementation.

All explanations, circuits, sparse conversion, polynomial and compensation
derivations are original MIT project work. [Qiskit 2.6.2](https://github.com/Qiskit/qiskit) supplies elementary
gates and CPU Statevector; [NumPy 2.5.4](https://github.com/numpy/numpy) and
[SciPy 1.18.1](https://github.com/scipy/scipy) provide independent arrays,
solves and phase fitting; [Matplotlib 3.11.2](https://github.com/matplotlib/matplotlib) draws original
figures. Exact
versions and source hashes are supplied with the lock and packet.
