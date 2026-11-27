---
title: "Nonbinary cycle-code DQI and imperfect decoding"
description: "Explicit ternary preparation, incidence arithmetic, reversible minimum-weight decoding, retained failures and complete capped-draw accounting."
---

:::{note} Implemented family and evidence scope
This is an original implementation over the prime field $\mathbb F_3$ on
the simple cycle $C_n$. The minimum-weight decoder examines three circulation
choices using actual reversible counters and comparisons. The tree decoder
is a separate, syndrome-consistent imperfect variant. Neither is an oracle
instruction or an exponentially sized decoder table.

Small primitive circuits are compared with independent field/Fourier answers.
Larger circuit generation, physical synthesis, notebook execution and publication
have separate evidence roles. The $C_n$ family has degree two and does not
implement the paper's degree-at-least-three Linial–Simkin/LP regime or establish
quantum optimization advantage.
:::

## Motivation and intuition

Decoded quantum interferometry uses a decoder coherently: prepare possible
error words, compute their syndromes, and use the decoder to erase the error
labels. Successful erasure leaves a syndrome superposition. A Fourier transform
then makes assignments interfere according to the constraint targets.

An incorrect decoder answer leaves a nonzero residual. Measuring and rejecting
that residual is part of the algorithm, and it changes both output quality and
the cost of obtaining a useful answer. The cycle-code paper makes this
postselection explicit and distinguishes recovery under DQI's error distribution
from a code's worst-case distance {cite:p}`frontier_dqi_cycle_codes_2026`.

The [binary DQI chapter](dqi.md) uses binary symbols and a different decoder.
Here $1+2=0$ and $2+2=1$ modulo three; bitwise XOR would implement the wrong
field. Composite prime-power fields require their own arithmetic and are not
implemented by replacing three with an arbitrary integer modulus.

## Task, inputs and field encoding

There are $n$ vertices and $m=n$ oriented edges, with edge $e$ running
from $e$ to $e+1\bmod n$. The input assignment is
$x\in\mathbb F_3^n$. The default objective is the number of satisfied
Max3Cut constraints

$$
s(x)=\sum_{e=0}^{n-1}\mathbf1[x_{e+1}-x_e\ne0].
$$

An assignment satisfying all $n$ constraints is a proper three-colouring.
This family is classically easy; it provides an implementation and resource
comparison, not an advantage benchmark.

Each field symbol occupies two little-endian qubits:
$00,01,10$ represent $0,1,2$. Modular-addition and Fourier extensions fix
the invalid $11$ label. The materialized sources contain actual gates for
initialization, input loading, arithmetic, decoder cleanup, Fourier transforms
and every herald/assignment readout.

The [mathematics appendix](../../appendices/mathematics.md) supplies the linear
algebra background. This page uses the additive character
$\chi(a)=e^{2\pi i a/3}$ and Fourier entries
$(F_3)_{a,x}=\chi(ax)/\sqrt3$.

## Fundamental algorithm and complexity

### Hamming shells and nonzero-symbol phases

For the fixed target set $C_e=\{1,2\}$, the centered, normalized indicator has
Fourier coefficients

$$
\widetilde g_e(0)=0,\qquad
\widetilde g_e(1)=\widetilde g_e(2)=-1/\sqrt2.
$$

Choose a normalized, nonnegative real shell-amplitude vector
$w=(w_0,\ldots,w_\ell)$. The prepared state is

$$
|\Gamma\rangle
=\sum_y
\frac{w_{|y|}}{\sqrt{\binom n{|y|}}}
\prod_{e:y_e\ne0}\widetilde g_e(y_e)\,|y\rangle .
$$

For the default $w_0=\sqrt{3/5}$, $w_1=\sqrt{2/5}$, this is

$$
\sqrt{3/5}|0^n\rangle
-\frac{\sqrt{2/5}}{\sqrt{2n}}
\sum_{e,a\in\{1,2\}}|a\,{\bf e}_e\rangle .
$$

The minus sign is relative to the vacuum and cannot be removed by aligning
branches separately. The Hamming weight $K$ has probability $|w_k|^2$;
conditional on $K=k$, support locations are uniform and nonzero values are
independently uniform. This shell mixture is not an iid symbol-error channel
at its mean error rate.

The source prepares the binary shell with conditional rotations. At each
position it reversibly counts earlier ones, computes the appropriate
hypergeometric conditional probability from the supplied $w$, rotates the
next indicator and uncomputes the count. A local field isometry then replaces
one by its two genuine nonzero-symbol amplitudes. No opaque state loader is
appended. When the one branch dominates, an exact conditional flip and a
small negative rotation preserve the rare complementary amplitude; the source
does not compute a near-one probability and silently erase its complement.
The default materializer admits degree at most four and $n\le32$,
with separate wire, primitive and construction-time caps.

### Syndrome and reversible minimum-weight decoder

The incidence syndrome is

$$
s_v=y_{v-1}-y_v\pmod3 .
$$

For a valid syndrome, $\sum_v s_v=0$. A tree representative is

$$
z_e=-\sum_{v=0}^{e}s_v\quad(e<n-1),\qquad z_{n-1}=0 .
$$

Every compatible error is $z+t(1,\ldots,1)$ for $t\in\mathbb F_3$.
The minimum-weight decoder counts the zeros, ones and twos of $z$, chooses
the shift creating the most zeros, and breaks ties in order $t=0,1,2$.
Prefix field additions, binary counters, reversible comparisons and the
chosen subtraction all appear in the flat primitive word. Their inverse
clears the representative, counters, choices and AND workspace.

This three-candidate algorithm is polynomial for $C_n$. It does not solve
general nonbinary graph-code decoding, whose hardness result concerns a
larger graph class {cite:p}`frontier_dqi_cycle_codes_2026`.

### Residual-zero postselection and inverse Fourier output

After computing the syndrome, the circuit subtracts $D(s)$ from the error
register. The accepted set is precisely

$$
\mathcal S=\{y:D(B^Ty)=y\},\qquad
Z=\sum_{y\in\mathcal S}|\phi(y)|^2 .
$$

For $Z>0$, the accepted syndrome amplitudes undergo
$(F_3^\dagger)^{\otimes n}$, with the negative Fourier sign. Residual errors
are measured and retained; they are never reset to manufacture success.
Every claimed useful output also receives a classical objective check.

## Important variants and independent small demos

The tree decoder uses $D(s)=z$ without minimum-weight selection. It remains
syndrome-consistent for every valid syndrome, but misses a single error on
the omitted tree edge. This gives a genuine imperfect-decoder comparison.

The generator also prepares higher shells and an asymmetric singleton-target
case $C_e=\{t_e\}$, $t=(1,0,0)$. Its coefficients
$\widetilde g_e(a)=\chi(a t_e)/\sqrt2$ are complex. That case detects Fourier
direction and orientation errors that real, even Max3Cut coefficients can hide.

![Original compact complete-trial schematic](../../assets/generated/optimization/nonbinary-cycle/algorithm-overview.svg)

The schematic groups the actual source stages. The
[minimum decoder's complete QASM](../../assets/generated/optimization/nonbinary-cycle/cases/default-minimum/trial.qasm)
expands every gate. A [two-qubit field Fourier circuit](../../assets/generated/optimization/nonbinary-cycle/field-fourier.qasm)
shows the fundamental encoded transform; the implementation compares its full
four-column matrix, including the invalid-symbol identity extension.

![Literal two-qubit inverse-F3 Fourier circuit](../../assets/generated/optimization/nonbinary-cycle-field/field-fourier.svg)

This supplemental circuit drawing comes from the same 29 literal gates as the
retained field QASM. Its display labels are rounded; the QASM retains the raw
angles. The drawing script and its separate source-bound record are supplied
alongside the original scientific payload.

For $C_3$ and the fixed default weights, independent inverse-character sums give:

| Quantity per initialized draw | Minimum-weight decoder | Tree decoder |
|---|---:|---:|
| Accepted residual-zero probability | $1$ | $13/15$ |
| Conditional expected satisfied constraints | $12/5$ | $94/39$ |
| Joint probability of acceptance and a proper colouring | $8/15$ | $10/27$ |
| Logical wires | 28 | 16 |
| Flat primitive events | 4,581 | 2,125 |
| Explicit source T/T-dagger occurrences | 1,876 | 840 |
| Continuous P/RY source occurrences | 63 | 63 |
| Initial resets / individual readouts | 28 / 12 | 16 / 12 |

The tree's slightly larger conditional mean does not imply a better
full-draw optimum probability. For the pure weight-two shell, minimum decoding
accepts $1/6$ while tree decoding accepts $1/3$; minimum Hamming weight need
not maximize recovery under an arbitrary shell mixture. The pure weight-three
$C_3$ case has zero postselection and is retained as inconclusive.

The bounded sparse simulator executes all emitted H/X/Z/S/T/CX/P/RY gates,
including the decoder's compute/uncompute. It does not replace that circuit
by the classical decoder function. Tiny numerical cancellations have an
explicit recorded discard budget, which does not certify binary64 roundoff.
Independent matrix/permutation and field/Fourier references are separate from
the production constructor. A probability below the simulator's numerical
floor is inconclusive, not a proof of mathematically exact zero.

### Which decoding guarantee is used?

The paper's fixed-target semicircle theorem requires recovery of every
one-coordinate neighbour of a drawn error, not merely recovery of that error
{cite:p}`frontier_dqi_cycle_codes_2026`. On $C_3$, minimum decoding recovers all
supported weight-one errors but fails some weight-two neighbours. This page
does not attach the theorem's $\epsilon=0$ bound to that example.

The records retain both ordinary error-recovery rates and the stronger
neighbour-failure rates. The Linial–Simkin/LP/iid-channel results have their
own graph, field, decoder and noise assumptions; none is inferred from this
degree-two cycle demo.

## End-to-end space-time analysis with system size

For $b=\lceil\log_2(n+1)\rceil$, the minimum implementation uses

$$
Q_{\rm min}=6n+3b+3+\max(1,b-1)
$$

logical wires. The tree implementation uses
$Q_{\rm tree}=4n+b+1+\max(1,b-1)$.
Shell preparation contributes $O(n^2b^2+n\ell b)$ source work,
the incidence and Fourier operations are linear in $n$, and reversible
minimum decoding contributes $O(n^2+nb^2)$.
All these operations include their actual controls and uncomputation.

One accepted sample and one verified proper colouring are different output
tasks. For the degree-one default, the number of proper three-colourings is
$2^n+2(-1)^n$, and the ideal joint optimum probability is

$$
P_{\rm opt}(n)=
\frac{2^n+2(-1)^n}{3^n}
\left(w_0+\frac{j\,w_1}{\sqrt{2n}}\right)^2 ,
\quad j=n\ {\rm(minimum)},\quad j=n-1\ {\rm(tree)} .
$$

For fixed nonzero $w_1$, this is
$\Theta(n(2/3)^n)$, so obtaining a proper colouring with fixed confidence
requires exponentially many capped draws. This complete-output cost must
not be hidden by quoting only polynomial circuit construction.

The recorded comparison allocates ideal no-optimum failure 0.006,
whole-task synthesis 0.002 and physical faults 0.002. The ideal $C_3$ caps
are seven complete minimum-decoder draws and twelve tree-decoder draws.
Every cap is completed even after an earlier useful outcome. The source
workloads include all repeated resets, preparation, arithmetic, readout and
classical scoring/selection. These allocations are conditional analytical
contracts, not hardware confidence certificates.

### Frozen surface-code baseline and co-design

An analytical planning baseline can expose the missing physical inputs.
Let $\epsilon_i$ be the chosen error allowance for a rotation, $L_i(\epsilon_i)$
its compiled T cost, $d$ the code distance, $\tau_c$ the code-cycle time
and $\tau_T$ the factory's per-state supply time. The complete T demand is

$$
N_T=r\left(T_{\rm explicit}+\sum_i L_i(\epsilon_i)\right).
$$

Typical ancilla-free rotation synthesis has logarithmic precision cost,
with stated number-theoretic/typical-case assumptions
{cite:p}`resource_ross_selinger_2014`. This does not determine any concrete
word or provide a fixed per-angle upper certificate for our source.

For a declared surface-code memory model
$p_L(d)=A(p/p_{\rm th})^{(d+1)/2}$, choose distance against the whole
logical-patch cycle exposure $V_L$, including waiting and failed draws:

$$
A\,V_L(p/p_{\rm th})^{(d+1)/2}\le\delta_{\rm memory}.
$$

Hold the physical noise, cycle, routing and factory model fixed for both
decoders. Data-patch space is $O(Q_Ld^2)$, with factory/routing space added
separately. Runtime needs the routed logical schedule, supply time for all
$N_T$ states, initialization/readout and classical handling.

If those schedule/factory costs grow polynomially and physical noise stays
below the assumed threshold, the rare-optimum workload has
$\log V_L=\Theta(n)$, so the planning distance grows as $d=O(n)$ and
data-patch space as $O(n^3)$. Total runtime remains exponentially large
through $r$, multiplied by the implementation's physical polynomial
overheads. These are conditional asymptotic deductions, not computed physical
qubit/runtime points; factory space is not silently omitted from total space.

Actual arbitrary-angle synthesis and a width-appropriate, reset/readout-aware
surface-code/factory model remain unperformed for this contribution.
The 63 P/RY occurrences include near-Clifford and identity angles; the explicit
T counts alone are incomplete compiled T demand. The smaller instrument
helpers elsewhere in the book are not silently widened to 28 wires.

A physical comparison must price the same input, verified-output probability
and approximation allowance using the same frozen error rates, code cycles,
initialization/readout, routing, controller and factory assumptions.
The candidate tradeoff is meaningful—tree decoding saves coherent workspace
but repeats more complete trials—but source gate counts do not establish a
physical improvement. External input-transfer and classical scoring latency
are also absent from the current physical clock.

The [fault-tolerance appendix](../../appendices/fault-tolerance.md) describes
the common background. The workload JSONs state every current exclusion and
the proposed per-rotation error allocation. Generated scale rows have no
implicit native or physical acceptance.

## Classical simulation and formal availability

The full source is qubit encoded. Its default sparse execution cap is four
vertices, 64 logical wires, 250,000 events and 16,384 simultaneous amplitudes.
The scientific generation script explicitly raises the vertex cap to five
for its separate $C_5$ bounded replay. This is not general dense-statevector
coverage for a wide circuit.

The independent reference uses exact F3 arithmetic, three circulation
candidates and inverse-character sums. It is separately bounded to six
vertices/729 assignments and degree four. Pure field/Fourier tests and
production-gate tests have distinct roles. The small tree trial is also
compared with Qiskit's ordinary statevector implementation.

No Lean/Rocq proof is integrated for these Python functions, the encoded
reversible decoder, postselection or full output law. Mathematical theorems
in the cited paper are not mechanically verified implementation correspondence.

## Reproduce, inspect and generate larger sources

Use Python 3.12.14 and the provided environment lock. From the source package:

    python -B scripts/generate_nonbinary_cycle_dqi.py --output /tmp/nonbinary-cycle-demo
    python -B -m pytest -q

The [companion notebook](../../notebooks/nonbinary_cycle_dqi.ipynb) builds and
replays actual bounded circuits, compares the independent answers and
constructs a larger source separately from simulation. Its seven original code
cells passed actual CPU Jupyter-kernel execution in 8.35 seconds, under a
90-second job cap, 30-second cell cap and 512-MiB sampled concurrent-RSS cap.
The original source arrays and supplied cell IDs were preserved. The first
sandboxed attempt failed before any cell ran and remains in the private
evidence; the successful run's separate receipt records process cleanup and
the kernel's immediate shutdown. This validates that exact notebook, while
the complete current book/site checks and verified publication remain
coordinator release gates.

For source materialization only:

    python -B scripts/generate_nonbinary_cycle_dqi.py --source-only 16 --decoder minimum --output /tmp/nonbinary-n16-source

The generator refuses exceeded wire/event/deadline caps and preserves refused
scale rows. A generated source is not a newly simulated or priced circuit.

## Sources and software credit

The explanation, field arithmetic, decoder, sparse simulator, figures and
generator are original project work under MIT. Circuit construction and
independent small matrix/statevector checks use Qiskit 2.6.2, Apache-2.0
{cite:p}`sim_qiskit_262`. NumPy 2.5.4 supplies constant-matrix calculations and
seeded draws under its BSD-3-Clause and bundled license notices
{cite:p}`nonbinary_numpy_254`. It never supplies the production decoder.
Matplotlib 3.11.2 renders the supplemental literal-gate drawing
{cite:p}`nonbinary_matplotlib_3112`.
No upstream cycle-code decoder package or benchmark has been adopted.

The mathematical source is Apte and colleagues' *Cycle Codes and Decoded
Quantum Interferometry*, arXiv 2609.40036v2, dated November 6, 2026. The exact
title, authors, version watermark and relevant equations were checked in the
primary PDF. A peer-reviewed successor is unverified. Its text and figures
are not copied into this page.

## References

```{bibliography}
```
