---
title: "Reversible quantum arithmetic"
description: "Uncomputation, Fourier and ripple-carry adders, measured-AND temporary ancillas, windowed lookups, and comparator circuits."
---

## Motivation: why arithmetic drives fault-tolerant cost

Quantum algorithms rarely operate directly on abstract phase oracles. Factoring requires modular exponentiation $x \mapsto a^x \bmod N$; financial pricing requires piece-wise linear payoff functions $\max(S - K, 0)$ and threshold comparators; block encodings and QROM loaders require address comparators and binary arithmetic. Every classical arithmetic step inside a coherent quantum superposition must be executed **reversibly** without discarding intermediate carries or temporary scratch bits.

In a fault-tolerant surface-code architecture, reversible arithmetic—rather than the surrounding quantum Fourier transform or amplitude estimation loop—typically dominates both logical width and total non-Clifford ($T$ and Toffoli) spacetime volume. Choosing the right arithmetic architecture is therefore a primary lever in algorithm–hardware co-design.

## Reversibility and Bennett uncomputation

Any irreversible classical computation $f : \{0, 1\}^n \to \{0, 1\}^m$ can be embedded into a unitary map $U_f \lvert x\rangle\lvert 0\rangle\lvert 0\rangle_{\mathrm{work}} = \lvert x\rangle\lvert f(x)\rangle\lvert g(x)\rangle_{\mathrm{work}}$, where $g(x)$ collects intermediate carries and scratch bits. Leaving the garbage register $\lvert g(x)\rangle_{\mathrm{work}}$ entangled with $\lvert x\rangle$ destroys quantum interference between different computational branches whenever the algorithm later applies a Hadamard transform or inverse QFT.

Bennett's **compute–copy–uncompute** construction eliminates garbage cleanly {cite:p}`prim2_bennett_1973`:

1. **Compute:** Run the forward reversible network to obtain $\lvert x\rangle\lvert 0\rangle\lvert g(x)\rangle \mapsto \lvert x\rangle\lvert f(x)\rangle\lvert g(x)\rangle$.
2. **Copy out:** XOR the desired output $\lvert f(x)\rangle$ into a clean target register using transversal $CX$ gates: $\lvert x\rangle\lvert f(x)\rangle\lvert g(x)\rangle\lvert y\rangle \mapsto \lvert x\rangle\lvert f(x)\rangle\lvert g(x)\rangle\lvert y \oplus f(x)\rangle$.
3. **Uncompute:** Apply the exact inverse circuit $U_f^\dagger$ to restore every intermediate carry and scratch wire back to $\lvert 0\rangle$.

Uncomputation roughly doubles the logical gate count of naive reversible subroutines, which is why modern quantum arithmetic focuses heavily on **in-place** adders, **measurement-assisted uncomputation**, and **shared or lazy cleanup** that avoid full reversal of non-Clifford gates.

## Core arithmetic building blocks

### Fourier-basis addition (Draper)

Draper's adder performs addition in the phase domain {cite:p}`prim2_draper_2000`. Applying a Quantum Fourier Transform to an $n$-bit target register maps $\lvert b\rangle \mapsto \frac{1}{\sqrt{2^n}}\sum_k e^{2\pi i b k / 2^n}\lvert k\rangle$. Adding a classical constant $c$ or a second quantum register $\lvert a\rangle$ then reduces to diagonal single-qubit or controlled phase rotations $R_Z(2\pi c / 2^j)$ followed by the inverse QFT.

- **Strength:** Zero carry ancillas—minimum logical qubit width (e.g. $2n+3$ qubits in Beauregard's recycled-control factoring layout).
- **Weakness:** Requires $O(n^2)$ arbitrary-angle controlled phase rotations per addition (unless small angles are truncated under an explicit approximation budget), which explode into tens of thousands of synthesized $T$ gates under fault tolerance.

### Ripple-carry Boolean addition (Cuccaro MAJ/UMA)

Cuccaro, Draper, Kutin, and Moulton construct an in-place $n$-bit ripple-carry adder using only **one carry ancilla** ($2n+1$ wires total) by chaining two 3-qubit Boolean primitives: `MAJ` (majority/carry propagation) sweeping from least significant to most significant bit, followed by `UMA` (unmajority and sum) sweeping back in reverse {cite:p}`prim2_cuccaro_2004`:

$$
\lvert a, b, c_{\mathrm{in}}\rangle \longmapsto \lvert a, (a + b + c_{\mathrm{in}}) \bmod 2^n, c_{\mathrm{in}}\rangle.
$$

Each bit slice requires two Toffoli ($CCX$) gates and a handful of $CX$ gates, yielding $2n$ Toffoli gates (or $14n$ $T$ gates under the standard 7-$T$ Toffoli decomposition) and linear $O(n)$ depth—with **zero arbitrary-angle rotations**. For modular multiplication at $t = 2n$ exponent bits, ripple arithmetic reduces asymptotic logical gate scaling from $O(n^4)$ (exact Fourier) to $O(n^3)$ at the cost of extra constant-loading workspace.

### Temporary logical AND and measurement-assisted uncomputation (Gidney)

A standard Toffoli gate requires 7 $T$ gates when acting on an arbitrary target state, or 4 $T$ gates when writing into a clean $\lvert 0\rangle$ ancilla. Gidney observed that in ripple-carry addition every forward carry computation is paired with a matching uncomputation of the exact same logical AND {cite:p}`prim2_gidney_2018`.

1. **Compute (`AND`):** Write $a \wedge b$ into a clean helper qubit $\lvert 0\rangle_h$ using only **4 $T$ gates** (and $H, S^\dagger, CX$).
2. **Uncompute (`AND` $^\dagger$):** Instead of reversing the 4 $T$ gates, apply $H$ to the helper qubit and measure it in the $Z$ basis. If the outcome is $m = 1$, apply a purely **Clifford** $CZ(a, b)$ phase fixup (plus $X(h)$ to reset the helper).

Because Clifford fixups consume zero magic states, each compute–uncompute pair drops from $14$ $T$ gates (two 7-$T$ Toffolis) to **$4$ $T$ gates**—halving Toffoli cost (achieving $4n - 4$ $T$ gates for an optimized $n$-bit adder) at the expense of $n-1$ clean ancilla qubits and mid-circuit measurement/classical-feedforward latency.

### Windowed lookups and QROM arithmetic

Repeated bitwise modular multiplication executes $O(n)$ controlled additions for every exponent bit. **Windowed arithmetic** groups $w_e$ exponent bits and $w_v$ multiplicand bits into a joint classical address $(e_i, v_j)$ of width $w_e + w_v$, looks up the precomputed modular residue $T_{i,j}[e_i, v_j] = a^{e_i 2^i} v_j 2^j \bmod N$ via a coherent table lookup (QROM) {cite:p}`prim2_babbush_qrom_2018`, and adds the retrieved word once {cite:p}`prim2_gidney_2019,prim2_gidney_ekera_2021`. Measurement-assisted unlookup erases the table register using Clifford phase corrections rather than repeating the full lookup circuit, cutting total Toffoli counts for RSA-2048 factoring by orders of magnitude. Combining windowed lookups with residue number systems (RNS) further shares a single address decoder across multiple small-prime residue slices while deferring modular reductions lazily.

### Comparators and payoff arithmetic

Amplitude estimation for quantitative finance and counting problems relies on **integer comparators** ($[x < K]$) and piecewise-linear arithmetic (such as European call payoffs $\max(S - K, 0)$) {cite:p}`prim2_stamatopoulos_2020`. A constant-threshold comparator $[x < K]$ can be built either by subtracting $K$ in a ripple-carry adder and inspecting the borrow/sign bit (and uncomputing the subtraction), or directly as at most $n$ disjoint prefix conjunctions using $O(n)$ Toffoli gates with clean ancillas. Piecewise payoffs then use the comparator flag qubit to control an affine linear rotation or arithmetic loading into the amplitude-estimation flag register.

## Comparative summary of reversible arithmetic families

The table summarizes the leading-order resource tradeoffs for $n$-bit arithmetic primitives (addition or modular exponentiation building blocks) across the constructions implemented and linked in this handbook:

| Arithmetic primitive | Extra ancilla width | Non-Clifford ($T$ / Toffoli) cost | Arbitrary rotations | Logical depth | Primary tradeoff & handbook chapter |
|---|---:|---:|---:|---:|---|
| Draper Fourier addition | $0$ | $0$ exact $T$ (before synthesis) | $O(n^2)$ | $O(n^2)$ | Minimal width; synthesis-dominated under FT ([Shor factoring](../shor.md)) |
| Cuccaro ripple-carry (`MAJ`/`UMA`) | $1$ carry (+ constant reg.) | $2n$ Toffoli ($\approx 14n\,T$) | $0$ | $O(n)$ | Rotation-free Boolean arithmetic; extra workspace ([Ripple arithmetic](../shor/ripple-arithmetic.md)) |
| Gidney temporary / measured-AND | $n - 1$ clean helpers | $4n - 4\,T$ (opt.); $8n\,T$ (drop-in) | $0$ | $O(n)$ | Halves $T$ count via mid-circuit measurement & Clifford fixup ([Measured-AND](../shor/measured-and.md)) |
| Windowed QROM modular mult. | $O(n + w_e + w_v)$ | $O\bigl(\frac{n^2}{w_e w_v}(2^{w_e+w_v} + n)\bigr)$ | $0$ | $O\bigl(\frac{n^2}{w_e w_v}\bigr)$ | Trades table lookup width for sharply fewer additions ([Windowed arithmetic](../shor/windowed-arithmetic.md)) |
| Shared-lookup / lazy RNS | Packed residue slices | Shared address monomials | $0$ | $O(n \log n / w)$ | Amortizes address decoding across prime moduli ([Shared lookups](../shor/shared-lookups.md)) |
| Threshold comparator & payoff | $0$–$n$ | $O(n)$ Toffoli + controlled $R_Y$ | $O(1)$–$O(n)$ | $O(n)$ | Drives flag preparation in amplitude estimation ([Finance](../finance.md)) |

## Navigating the handbook implementations

- **Fourier modular arithmetic baseline:** [Factoring and order finding](../shor.md) constructs explicit Draper Fourier modular addition and compute–swap–uncompute multiplication for $N=15$ and $N=21$, paired with conditional surface-code resource projections.
- **Ripple-carry vs. Fourier equal-task comparison:** [Ripple-carry modular arithmetic](../shor/ripple-arithmetic.md) shows directly how replacing 2,737 arbitrary rotations with Boolean `MAJ`/`UMA` gates reduces total modeled $T$ states on $N=15$ by $8\times$ ($56{,}339 \to 7{,}041$) and cuts fault-tolerant runtime by more than $5\times$ despite wider logical registers.
- **Measurement-assisted uncomputation:** [Measured-AND ripple arithmetic](../shor/measured-and.md) implements the literal 4-$T$ temporary-AND computation, $X$-basis helper measurement, and classically conditioned $CZ$ phase correction, verified via full Kraus operators on coherent superpositions.
- **Table-driven multiplication:** [Windowed modular exponentiation](../shor/windowed-arithmetic.md) and [Shared lookups and lazy residue arithmetic](../shor/shared-lookups.md) construct explicit XOR lookup networks, residue-number-system slices, and unlookup cleanup without opaque lookup-table black boxes.
- **Comparators and financial payoffs:** [Quantum finance](../finance.md) and [Amplitude estimation](../amplitude-estimation.md) apply reversible integer comparators and controlled payoff rotations inside end-to-end estimation budgets.

## References

```{bibliography}
:filter: docname in docnames
```
