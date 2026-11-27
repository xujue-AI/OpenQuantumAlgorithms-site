---
title: "Block encoding, qubitization, and QSVT"
description: "A unified mathematical overview of LCU block encodings, Chebyshev walk operators, QSP, GQSP, and quantum singular value transformation."
---

## Motivation: one algebraic engine for matrix functions

Many flagship fault-tolerant quantum algorithms—Hamiltonian time evolution $e^{-iHt}$, linear-system inversion $A^{-1}$, thermal-state filtering $e^{-\beta H}$, and spectral projection—share a single underlying task: apply a target scalar function $f$ to the eigenvalues or singular values of a large structured matrix $A$ without ever forming $A$ explicitly. **Block encoding**, **qubitization**, **quantum signal processing (QSP)**, and **quantum singular value transformation (QSVT)** unify these tasks into one modular framework {cite:p}`prim2_low_chuang_2017,prim2_low_chuang_2019,prim2_gilyen_2019,prim2_martyn_2021`.

Rather than designing separate phase-estimation or product-formula circuits for each matrix function, the QSVT paradigm cleanly separates **matrix access** (embedding a rescaled matrix $A/\alpha$ into a unitary circuit) from **polynomial transformation** (steering the singular values of $A/\alpha$ via a short sequence of single-qubit phase angles).

## Block encoding and LCU access

An $(\alpha, a, \varepsilon)$-**block encoding** of an $n$-qubit matrix $A$ is an $(n+a)$-qubit unitary $U_A$ whose top-left $2^n \times 2^n$ block approximates $A/\alpha$ when the $a$ ancilla qubits start and end in $\lvert 0\rangle^{\otimes a}$:

$$
U_A = \begin{pmatrix} A/\alpha & * \\ * & * \end{pmatrix},
\qquad
\bigl\lVert A - \alpha (\langle 0^a\rvert \otimes I) U_A (\lvert 0^a\rangle \otimes I) \bigr\rVert \le \varepsilon.
$$

Because $U_A$ is unitary, the normalization factor must satisfy $\alpha \ge \lVert A\rVert$. Tighter normalization $\alpha$ directly reduces query depth, since every polynomial approximation operates on the rescaled spectrum $A/\alpha \in [-1, 1]$.

The most transparent gate-level construction of a block encoding is a **Linear Combination of Unitaries (LCU)** {cite:p}`prim2_childs_wiebe_2012`. Given a Pauli or unitary decomposition $A = \sum_{j=0}^{L-1} c_j U_j$ with $\alpha = \sum_j \lvert c_j\rvert$, two explicit subroutines construct $U_A$:

$$
\mathrm{PREPARE}\lvert 0\rangle_a = \sum_{j=0}^{L-1} \sqrt{\frac{\lvert c_j\rvert}{\alpha}}\,\lvert j\rangle_a,
\qquad
\mathrm{SELECT} = \sum_{j=0}^{L-1} \lvert j\rangle\langle j\rvert_a \otimes \frac{c_j}{\lvert c_j\rvert} U_j.
$$

Conjugating $\mathrm{SELECT}$ by $\mathrm{PREPARE}$ produces the exact zero-ancilla block

$$
(\langle 0\rvert_a \otimes I)\,\mathrm{PREPARE}^\dagger \cdot \mathrm{SELECT} \cdot \mathrm{PREPARE}\,(\lvert 0\rangle_a \otimes I)
= \frac{1}{\alpha}\sum_{j=0}^{L-1} c_j U_j = \frac{A}{\alpha}.
$$

In circuit implementations, $\mathrm{PREPARE}$ is built from controlled-$R_Y$ state-preparation trees or alias-sampling QROM tables, while $\mathrm{SELECT}$ applies multiplexed controlled Pauli words. The handbook implements explicit gate-level LCU access in [Structured word-Taylor dynamics](../simulation/word-taylor.md) {cite:p}`prim2_berry_taylor_2015`, where independent word slots avoid exponential term enumeration, and in [Qubitization and QSP](../simulation/qsp.md).

## Qubitization and Chebyshev walk operators

Repeating a raw block encoding $U_A$ does not automatically generate simple powers of $A/\alpha$ because the unmeasured ancilla space leaks amplitude across orthogonal subspaces. **Qubitization** solves this by pairing a Hermitian block encoding $U_A$ (satisfying $U_A^2 = I$) with the zero-ancilla reflection $R_0 = (2\lvert 0^a\rangle\langle 0^a\rvert - I) \otimes I$ to form the **qubitized walk operator** {cite:p}`prim2_low_chuang_2019`:

$$
W = R_0 U_A.
$$

For every eigenstate $\lvert\lambda\rangle$ of $A$ with rescaled eigenvalue $x = \lambda / \alpha \in [-1, 1]$, the subspace $\operatorname{span}\bigl\{\lvert 0^a\rangle\lvert\lambda\rangle, \lvert\perp_\lambda\rangle\bigr\}$ is **strictly invariant** under both $U_A$ and $R_0$. Inside this two-dimensional invariant subspace, $W$ acts as a pure $SU(2)$ rotation by angle $2\arccos(x)$ with eigenphases $e^{\pm i\arccos x}$:

$$
W\big|_{\mathcal{H}_\lambda} = \begin{pmatrix} x & -\sqrt{1-x^2} \\ \sqrt{1-x^2} & x \end{pmatrix},
\qquad
\langle 0^a\rvert W^k \lvert 0^a\rangle = T_k(A/\alpha),
$$

where $T_k(x) = \cos(k\arccos x)$ is the $k$-th Chebyshev polynomial of the first kind. Qubitization reduces any high-dimensional Hermitian matrix problem to a direct sum of independent single-qubit rotations—eliminating Trotter commutator error and enabling optimal-scaling phase estimation and polynomial filtering.

## From QSP and GQSP to QSVT

**Quantum Signal Processing (QSP)** interleaves a single-qubit signal rotation $W(x)$ with $d+1$ programmable $Z$-phase rotations $e^{i\phi_k Z}$ to prepare a degree-$d$ polynomial $P(x)$ in the top-left matrix entry {cite:p}`prim2_low_chuang_2017`:

$$
U_{\vec{\phi}}(x) = e^{i\phi_0 Z} \prod_{k=1}^{d} \bigl(W(x)\, e^{i\phi_k Z}\bigr)
= \begin{pmatrix} P(x) & iQ(x)\sqrt{1-x^2} \\ iQ^*(x)\sqrt{1-x^2} & P^*(x) \end{pmatrix}.
$$

A polynomial $P(x)$ is realizable by standard QSP if and only if: (i) $\deg(P) \le d$, (ii) $P$ has definite parity ($P(-x) = (-1)^d P(x)$), and (iii) $\lvert P(x)\rvert \le 1$ for all $x \in [-1, 1]$. For functions of mixed parity—such as $e^{-i\alpha t x} = \cos(\alpha t x) - i\sin(\alpha t x)$—standard QSP constructs separate even (cosine) and odd (sine) polynomials and recombines them via a single-qubit LCU selector.

**Generalized Quantum Signal Processing (GQSP)** replaces the fixed $Z$-phase rotations with general $SU(2)$ single-ancilla rotations $E_k = R_Z(\phi_k) R_Y(2\theta_k) R_Z(\lambda_k)$ interleaved with a controlled unitary signal $D(W) = \lvert 0\rangle\langle 0\rvert \otimes W + \lvert 1\rangle\langle 1\rvert \otimes I$ {cite:p}`prim2_motlagh_wiebe_2024`. This lifts the definite-parity restriction completely: a single GQSP sequence implements arbitrary complex polynomials $P(W)$ subject only to $\lvert P(z)\rvert \le 1$ on the unit circle $\lvert z\rvert = 1$, halving block-access counts for complex exponentials and eliminating the LCU parity-combination factor of $1/2$.

**Quantum Singular Value Transformation (QSVT)** lifts QSP to arbitrary—potentially non-Hermitian and even rectangular—matrices $A = W_\Sigma \Sigma V^\dagger$ encoded inside $U_A$ with left and right block projectors $\tilde{\Pi}$ and $\Pi$ {cite:p}`prim2_gilyen_2019`. Alternating projector-controlled phase shifts $\Pi_{\phi} = e^{i\phi(2\Pi - I)}$ with $U_A$ and $U_A^\dagger$ applies a polynomial $P$ directly to every singular value $\sigma_j / \alpha$ while preserving singular vectors:

$$
\tilde{\Pi}\, U_{\vec{\phi}}\, \Pi =
\begin{cases}
\sum_j P(\sigma_j/\alpha)\,\lvert w_j\rangle\langle v_j\rvert & (d\text{ odd}), \\
\sum_j P(\sigma_j/\alpha)\,\lvert v_j\rangle\langle v_j\rvert & (d\text{ even}).
\end{cases}
$$

Every major matrix-function primitive drops out as a specific polynomial choice $P(x)$:

| Target task | Polynomial $P(x)$ | Parity | Query degree $d$ (ideal access) |
|---|---|---|---|
| Hamiltonian time evolution | $e^{-i\tau x}$ (Jacobi–Anger expansion) | Mixed (even + odd, or single GQSP) | $O\bigl(\alpha\lvert t\rvert + \frac{\log(1/\varepsilon)}{\log\log(1/\varepsilon)}\bigr)$ |
| Linear-system inversion | $c / x$ on $\delta \le \lvert x\rvert \le 1$ | Odd | $O\bigl(\kappa \log(\kappa/\varepsilon)\bigr)$ |
| Fixed-point amplitude amplification | Sign / step filter near $x = 0$ | Odd | $O\bigl(\frac{1}{\sqrt{p_0}} \log(1/\varepsilon)\bigr)$ |
| Thermal / ground-state filtering | $e^{-\beta(x - x_0)}$ or threshold filter | Mixed / even | $O\bigl(\sqrt{\beta}\log(1/\varepsilon)\bigr)$ or $O(\Delta^{-1}\log(1/\varepsilon))$ |

## Concrete implementations in this handbook

Each stage of this unified framework is implemented end to end with elementary gates, exact numerical verification, and fault-tolerant resource ledgers across the handbook:

- **LCU and Taylor-series block encoding:** [Structured word-Taylor dynamics](../simulation/word-taylor.md) implements explicit degree and term-register `PREPARE`/`SELECT`, normalization-2 zero-LCU padding, and oblivious amplitude amplification.
- **Qubitization and Hermitian QSP:** [Qubitization and quantum signal processing](../simulation/qsp.md) constructs explicit Pauli block encodings, verifies the two-dimensional invariant walk subspace, and builds both real cosine filters and full complex time-evolution circuits with postselection accounting.
- **Generalized QSP without parity limits:** [Generalized QSP with supplied angles](../simulation/gqsp.md) constructs general $SU(2)$-steered complex unitary polynomials with explicit controlled-signal access.
- **QSVT for Hermitian linear systems:** [QSVT linear inverse](../linear-systems/qsvt.md) provides a minimal degree-3 spectrum-matched cubic inverse, while [Interval reciprocal QSVT](../linear-systems/reciprocal-qsvt.md) implements a globally bounded odd reciprocal polynomial valid over an entire signed spectral interval $\delta \le \lvert\lambda(A)/\alpha\rvert \le 1$ with an exact rational stored-phase certificate.
- **Non-Hermitian singular-value inversion:** [Non-Hermitian Pauli linear systems](../linear-systems/nonhermitian-qsvt.md) lifts complex nonsymmetric Pauli matrices via Hermitian dilation $\mathcal{H} = X_s \otimes R - Y_s \otimes S$ and applies odd reciprocal QSVT to map $\lvert 0\rangle_s \lvert b\rangle \mapsto \lvert 1\rangle_s A^{-1}\lvert b\rangle$.

## End-to-end accounting caveats

Asymptotic query counts in $U_A$ hide four real costs that must appear in any fault-tolerant ledger:

1. **Normalization inflation ($\alpha$):** A poorly structured decomposition inflates $\alpha = \sum \lvert c_j\rvert$ and multiplies the required polynomial degree linearly.
2. **Block-encoding synthesis cost:** Every call to $U_A$ pays the full $T$-gate cost of `PREPARE`, `SELECT`, and `PREPARE` $^\dagger$; in practice `SELECT` and data-loading QROM often dominate total spacetime volume.
3. **Subnormalization and acceptance probability:** Because $\lvert P(x)\rvert \le 1$ enforces rescaling (for example by $c \sim 1/\kappa$ in linear inversion or $1/4$ in complex QSP combination), the probability of observing the zero-ancilla acceptance flag can be small, requiring either amplitude amplification or repeated trials.
4. **Classical phase-angle computation and rotation synthesis:** Computing accurate QSP/QSVT phase angles at high degree requires high-precision classical root-finding or optimization, and every projector phase rotation $e^{i\phi_k(2\Pi - I)}$ must be synthesized into fault-tolerant Clifford+$T$ sequences within a circuit-wide error budget.

## References

```{bibliography}
:filter: docname in docnames
```
