---
title: "Block encoding, qubitization, and QSVT"
description: "Elementary-gate LCU block encodings, Chebyshev qubitization walks, unified QSP/GQSP/QSVT matrix transformations, logical scaling, and Microsoft QDK surface-code estimates."
downloads:
  - file: ../../notebooks/block_encoding_qsvt.ipynb
    title: "Executable block-encoding & QSVT notebook"
  - file: ../../assets/generated/primitives-qsvt/summary.json
    title: "Verified numerical summary (JSON)"
  - file: ../../assets/generated/primitives-qsvt/logical-scaling.csv
    title: "Logical compilation scaling table (CSV)"
  - file: ../../assets/generated/primitives-qsvt/surface-code.csv
    title: "QDK 1.34.0 surface-code Pareto table (CSV)"
  - file: ../../assets/generated/primitives-qsvt/block-encoding-h2q.qasm
    title: "Block encoding U_A on H_2q (OpenQASM 3)"
  - file: ../../assets/generated/primitives-qsvt/qsvt-d5-h2q.qasm
    title: "Degree-5 QSVT circuit on H_2q (OpenQASM 3)"
  - file: ../../assets/generated/primitives-qsvt/gqsp-d5-h2q.qasm
    title: "Degree-5 Analytic GQSP circuit on H_2q (OpenQASM 3)"
---

## Motivation: one algebraic engine for matrix functions

Many flagship fault-tolerant quantum algorithms—Hamiltonian time evolution $e^{-iHt}$, linear-system inversion $A^{-1}$, thermal-state filtering $e^{-\beta H}$, and spectral projection—share a single underlying task: apply a target scalar function $f$ to the eigenvalues or singular values of a large structured matrix $A$ without ever forming $A$ explicitly. **Block encoding**, **qubitization**, **quantum signal processing (QSP)**, **generalized QSP (GQSP)**, and **quantum singular value transformation (QSVT)** unify these tasks into one modular framework {cite:p}`prim2_low_chuang_2017,prim2_low_chuang_2019,prim2_gilyen_2019,prim2_martyn_2021,prim2_motlagh_wiebe_2024`.

Rather than designing separate phase-estimation or product-formula circuits for each matrix function, the QSVT paradigm cleanly separates **matrix access** (embedding a rescaled matrix $A/\alpha$ into a unitary circuit) from **polynomial transformation** (steering the singular values of $A/\alpha$ via a short sequence of single-qubit rotations).

:::{note} Implementation status
`src/openquantum/block_encoding_qsvt.py` implements reusable LCU `PREPARE`/`SELECT` block encodings, the exact qubitization walk $W = R_0 U_A$, symmetric-phase QSVT, LCU-combined QSP, and Fejér–Riesz analytic and Laurent GQSP strictly from elementary gates (`h, x, y, z, s, sdg, t, tdg, rx, ry, rz, cx, cz, ccx`) with zero opaque unitary or state-preparation blocks. Exact dense matrix checks are strictly bounded to at most 10 total qubits (`MAX_DENSE_TOTAL_QUBITS = 10`), while scalable circuit generation and logical compilation run cleanly up to $n = 8$ system qubits, $L = 16$ Pauli terms, and QSVT degree $d = 21$ without allocating statevectors.
:::

## Block encoding and LCU access

An $(\alpha, a, \varepsilon)$-**block encoding** of an $n$-qubit matrix $A$ is an $(n+a)$-qubit unitary $U_A$ whose top-left $2^n \times 2^n$ block approximates $A/\alpha$ when the $a$ ancilla qubits start and end in $\lvert 0\rangle^{\otimes a}$:

$$
U_A = \begin{pmatrix} A/\alpha & * \\ * & * \end{pmatrix},
\qquad
\bigl\lVert A - \alpha (\langle 0^a\rvert \otimes I) U_A (\lvert 0^a\rangle \otimes I) \bigr\rVert \le \varepsilon.
$$

Because $U_A$ is unitary, the normalization factor must satisfy $\alpha \ge \lVert A\rVert$. Tighter normalization $\alpha$ directly reduces query depth, since every polynomial approximation operates on the rescaled spectrum $A/\alpha \in [-1, 1]$.

The most transparent gate-level construction of a block encoding is a **Linear Combination of Unitaries (LCU)** {cite:p}`prim2_childs_wiebe_2012`. Given a real Pauli decomposition $A = \sum_{j=0}^{L-1} c_j P_j$ with $a = \max(1, \lceil\log_2 L\rceil)$ ancillas and $\alpha = \sum_j \lvert c_j\rvert$, two explicit elementary-gate subroutines construct an **exact Hermitian** block encoding ($U_A^\dagger = U_A$, $U_A^2 = I$):

$$
\mathrm{PREPARE}\lvert 0^a\rangle = \sum_{j=0}^{L-1} \sqrt{\frac{\lvert c_j\rvert}{\alpha}}\,\lvert j\rangle_a,
\qquad
\mathrm{SELECT} = \sum_{j=0}^{L-1} \lvert j\rangle\langle j\rvert_a \otimes \operatorname{sgn}(c_j)\, P_j.
$$

Conjugating $\mathrm{SELECT}$ by $\mathrm{PREPARE}$ yields the exact zero-ancilla block

$$
(\langle 0^a\rvert \otimes I)\,\mathrm{PREPARE}^\dagger \cdot \mathrm{SELECT} \cdot \mathrm{PREPARE}\,(\lvert 0^a\rangle \otimes I)
= \frac{1}{\alpha}\sum_{j=0}^{L-1} c_j P_j = \frac{A}{\alpha}.
$$

In `src/openquantum/block_encoding_qsvt.py`:

- **`PREPARE`** is compiled purely into `RY` and `CX` gates via a binary-tree conditional rotation network whose uniformly controlled $R_Y$ layers are decomposed via the Gray-code Walsh–Hadamard transform (at most $2^a - 1$ `RY` and $2^a - 2$ `CX` gates, with `PREPARE` $^\dagger$ obtained by reversing the gate list and negating each angle).
- **`SELECT`** maps each term index $j$ using `X` bit-flips, multi-controlled `Z` for negative coefficients $c_j < 0$, and multi-controlled Pauli words ($X$, $Z = HXH$, $Y = S X S^\dagger$). Every multi-controlled $X$ with $\ge 3$ controls uses Barenco's borrowed-qubit recursive `CCX` decomposition whenever an idle qubit is present, eliminating spurious $\pi/8$ rotations so `SELECT` compiles cleanly into exact Clifford+$T$ gates.
- **Controlled block encoding** only controls `SELECT` (never `PREPARE`), exploiting $\mathrm{PREPARE}^\dagger \cdot I \cdot \mathrm{PREPARE} = I$.

## Qubitization and Chebyshev walk operators

Repeating a raw block encoding $U_A$ does not automatically generate simple powers of $A/\alpha$ because the unmeasured ancilla space leaks amplitude across orthogonal subspaces. **Qubitization** solves this by pairing a Hermitian block encoding $U_A$ ($U_A^2 = I$) with the zero-ancilla reflection $R_0 = (2\lvert 0^a\rangle\langle 0^a\rvert - I) \otimes I$ to form the **qubitized walk operator** {cite:p}`prim2_low_chuang_2019`:

$$
W = R_0 U_A.
$$

For every eigenstate $\lvert\lambda\rangle$ of $A$ with rescaled eigenvalue $x = \lambda / \alpha \in [-1, 1]$, the two-dimensional subspace $\mathcal{H}_\lambda = \operatorname{span}\bigl\{\lvert 0^a\rangle\lvert\lambda\rangle, \lvert\perp_\lambda\rangle\bigr\}$ is **strictly invariant** under both $U_A$ and $R_0$. Inside $\mathcal{H}_\lambda$, $W$ acts as a pure $SU(2)$ rotation by angle $\arccos(x)$ with eigenphases $e^{\pm i\arccos x}$:

$$
W\big|_{\mathcal{H}_\lambda} = \begin{pmatrix} x & \sqrt{1-x^2} \\ -\sqrt{1-x^2} & x \end{pmatrix},
\qquad
\langle 0^a\rvert W^k \lvert 0^a\rangle = T_k(A/\alpha),
$$

where $T_k(x) = \cos(k\arccos x)$ is the $k$-th Chebyshev polynomial of the first kind. Qubitization reduces any high-dimensional Hermitian matrix problem to a direct sum of independent single-qubit rotations—eliminating Trotter commutator error and enabling optimal-scaling phase estimation and polynomial filtering.

![LCU block encoding U_A and explicit elementary-gate qubitization walk W = R_0 U_A](../../assets/generated/primitives-qsvt/lcu-qubitization-circuit.svg)

## From QSP and GQSP to QSVT

**Quantum Signal Processing (QSP)** interleaves a single-qubit signal rotation $W_X(x)$ with $d+1$ programmable $Z$-phase rotations $e^{i\psi_k Z}$ to prepare a degree-$d$ polynomial $P(x)$ in the top-left matrix entry {cite:p}`prim2_low_chuang_2017`:

$$
U_{\vec{\psi}}(x) = e^{i\psi_0 Z} \prod_{k=1}^{d} \bigl(W_X(x)\, e^{i\psi_k Z}\bigr)
= \begin{pmatrix} P(x) & iQ(x)\sqrt{1-x^2} \\ iQ^*(x)\sqrt{1-x^2} & P^*(x) \end{pmatrix}.
$$

A polynomial $P(x)$ is realizable by standard QSP if and only if: (i) $\deg(P) \le d$, (ii) $P$ has definite parity ($P(-x) = (-1)^d P(x)$), and (iii) $\lvert P(x)\rvert \le 1$ for all $x \in [-1, 1]$. For real definite-parity polynomials, symmetric phase vectors ($\psi_k = \psi_{d-k}$) can be solved to machine precision via Levenberg–Marquardt optimization on Chebyshev nodes, and converted directly to reflection-convention QSVT phases $\phi_k$ using $W_X(x) = i\,e^{-i\frac{\pi}{4} Z} R(x) e^{-i\frac{\pi}{4} Z}$. Wrapping the signal ancilla in $H \cdots H$ projects onto $\operatorname{Re}[i^d P_{\vec{\phi}}(A/\alpha)]$ without adding an extra LCU qubit.

**Generalized Quantum Signal Processing (GQSP)** replaces the fixed $Z$-phase rotations with general $SU(2)$ single-ancilla rotations $E_k = R_Z(\phi_k) R_Y(2\theta_k) R_Z(\lambda_k)$ interleaved with a controlled walk $D_0(W) = \lvert 0\rangle\langle 0\rvert \otimes W + \lvert 1\rangle\langle 1\rvert \otimes I$ (and $D_1(W^\dagger) = \lvert 0\rangle\langle 0\rvert \otimes I + \lvert 1\rangle\langle 1\rvert \otimes W^\dagger$ for Laurent expansions) {cite:p}`prim2_motlagh_wiebe_2024`. Given any complex polynomial $P(z) = \sum_{k=0}^d p_k z^k$ bounded by $\lvert P(z)\rvert < 1$ on $\lvert z\rvert = 1$, Fejér–Riesz spectral factorization finds the complementary polynomial $Q(z)$ satisfying $\lvert P(z)\rvert^2 + \lvert Q(z)\rvert^2 = 1$, and exact degree-by-degree $SU(2)$ peeling determines every $(\theta_k, \phi_k, \lambda_k)$ to $< 10^{-14}$. This lifts the definite-parity constraint completely:

- **Analytic GQSP** implements $\langle 0^a\rvert P_d(W)\lvert 0^a\rangle = s\bigl(J_0(\tau) + 2\sum_{k=1}^d (-i)^k J_k(\tau) T_k(A/\alpha)\bigr)$ in **only $d$ queries** to controlled-$W$—nearly halving the $2d-1$ queries of LCU-combined even/odd QSP while eliminating the extra selector qubit.
- **Laurent GQSP** implements the symmetric Jacobi–Anger expansion $\sum_{k=-m}^{m} (-i)^{\lvert k\rvert} J_{\lvert k\rvert}(\tau) W^k$ using $m$ calls to $D_0(W)$ and $m$ calls to $D_1(W^\dagger)$, achieving **near-unit acceptance probability** ($\approx 99.7\%$) without oblivious amplitude amplification.

**Quantum Singular Value Transformation (QSVT)** lifts QSP to arbitrary—potentially non-Hermitian and rectangular—matrices $A = W_\Sigma \Sigma V^\dagger$ encoded inside $U_A$ with left and right projectors $\tilde{\Pi}$ and $\Pi$ {cite:p}`prim2_gilyen_2019`:

$$
\tilde{\Pi}\, U_{\vec{\phi}}\, \Pi =
\begin{cases}
\sum_j P(\sigma_j/\alpha)\,\lvert w_j\rangle\langle v_j\rvert & (d\text{ odd}), \\
\sum_j P(\sigma_j/\alpha)\,\lvert v_j\rangle\langle v_j\rvert & (d\text{ even}).
\end{cases}
$$

| Target task | Polynomial $P(x)$ | Parity | Query degree $d$ (ideal access) |
|---|---|---|---|
| Hamiltonian time evolution | $e^{-i\tau x}$ (Jacobi–Anger expansion) | Mixed (even + odd, or single GQSP) | $O\bigl(\alpha\lvert t\rvert + \frac{\log(1/\varepsilon)}{\log\log(1/\varepsilon)}\bigr)$ |
| Linear-system inversion | $c / x$ on $\delta \le \lvert x\rvert \le 1$ | Odd | $O\bigl(\kappa \log(\kappa/\varepsilon)\bigr)$ |
| Fixed-point amplitude amplification | Sign / step filter near $x = 0$ | Odd | $O\bigl(\frac{1}{\sqrt{p_0}} \log(1/\varepsilon)\bigr)$ |
| Thermal / ground-state filtering | $e^{-\beta(x - x_0)}$ or threshold filter | Mixed / even | $O\bigl(\sqrt{\beta}\log(1/\varepsilon)\bigr)$ or $O(\Delta^{-1}\log(1/\varepsilon))$ |

## Worked circuits and independent classical verification

We benchmark the full pipeline on the 1-qubit Pauli sum $H_{1q} = 0.6 Z + 0.5 X - 0.3 I$ ($\alpha = 1.4, a = 2$) and the 2-qubit indefinite Hamiltonian

$$
H_{2q} = 0.7\,II + 0.5\,ZZ + 0.4\,XX - 0.3\,IX + 0.2\,ZI \qquad (\alpha = 2.1,\; L = 5,\; a = 3),
$$

whose exact spectrum is $\lambda(H_{2q}) = \{-0.3303,\; 0.5641,\; 0.8359,\; 1.7303\}$, giving rescaled eigenvalues $x = \lambda / \alpha \in \{-0.1573,\; 0.2686,\; 0.3980,\; 0.8240\}$ ($\kappa = 5.238$).

### 1. Exact LCU block encoding and Chebyshev walk invariant subspace

Against independent numpy Kronecker matrices and the three-term Chebyshev matrix recurrence $T_{k+1}(M) = 2M T_k(M) - T_{k-1}(M)$:

| Verification check | Qubits ($n+a$) | Normalization $\alpha$ | Operator error $\lVert \text{circuit} - \text{ref}\rVert_2$ | Compiled `CX` / `T+Tdg` / Rot |
|---|---:|---:|---:|---|
| Block encoding $U_{H_{1q}}$ vs. $H_{1q}/\alpha$ | 3 | 1.40 | $1.61 \times 10^{-16}$ | 17 / 13 / 9 |
| Block encoding $U_{H_{2q}}$ vs. $H_{2q}/\alpha$ | 5 | 2.10 | $5.43 \times 10^{-16}$ | 162 / 160 / 31 |
| Qubitization $\langle 0^3\rvert W^0 \lvert 0^3\rangle$ vs. $T_0(H_{2q}/\alpha)$ | 5 | 2.10 | $0.00$ | — |
| Qubitization $\langle 0^3\rvert W^1 \lvert 0^3\rangle$ vs. $T_1(H_{2q}/\alpha)$ | 5 | 2.10 | $6.94 \times 10^{-16}$ | — |
| Qubitization $\langle 0^3\rvert W^2 \lvert 0^3\rangle$ vs. $T_2(H_{2q}/\alpha)$ | 5 | 2.10 | $1.58 \times 10^{-15}$ | — |
| Qubitization $\langle 0^3\rvert W^3 \lvert 0^3\rangle$ vs. $T_3(H_{2q}/\alpha)$ | 5 | 2.10 | $2.96 \times 10^{-15}$ | — |
| Qubitization $\langle 0^3\rvert W^4 \lvert 0^3\rangle$ vs. $T_4(H_{2q}/\alpha)$ | 5 | 2.10 | $3.10 \times 10^{-15}$ | — |

All block encodings match to $< 10^{-15}$ and all Chebyshev walk powers $k = 0,\ldots,4$ match to $\le 3.10 \times 10^{-15}$.

### 2. Grand Unification: three matrix functions on one block-encoding primitive

- **Sign / threshold filter on $H_{2q}$:** Fitting an odd degree-7 Chebyshev approximation to $\operatorname{erf}(4x)$ (bounded by $0.92$) yields symmetric QSVT phase residual $1.11 \times 10^{-15}$ and full 6-qubit circuit zero-ancilla block discrepancy **$4.54 \times 10^{-15}$** against $P_{\mathrm{sign}}(H_{2q}/\alpha)$. The circuit cleanly separates the negative eigenvalue ($-0.1573 \mapsto -0.4959$) from the three positive eigenvalues ($+0.2686, +0.3980, +0.8240 \mapsto +0.7518, +0.9014, +0.8747$).
- **Matrix inversion QSVT vs. `scipy.linalg.solve`:** Using the well-conditioned 2-qubit matrix $A_{\mathrm{inv}} = 2.60\,II + 0.15\,ZZ + 0.12\,XX - 0.10\,IX + 0.08\,ZI$ (sharing $H_{2q}$'s exact 5-word Pauli support, $\alpha = 3.05$, $\kappa = 1.285$, rescaled spectrum $[0.746, 0.959] \subset [0.74, 1]$), a linear-program minimax odd reciprocal polynomial $P_{\mathrm{inv}}(x) \approx 0.555/x$ on $[0.74, 1]$ converges rapidly with degree:

| Reciprocal QSVT degree $d$ | Minimax poly error on $[0.74, 1]$ | Circuit vs. poly block error | Postselected state error vs. `scipy.linalg.solve` | Acceptance prob. $p_{\mathrm{acc}}$ |
|---:|---:|---:|---:|---:|
| 5 | $4.35 \times 10^{-3}$ | $2.81 \times 10^{-15}$ | $4.12 \times 10^{-3}$ | 38.19% |
| **7** | **$6.51 \times 10^{-4}$** | **$4.18 \times 10^{-15}$** | **$8.55 \times 10^{-4}$** | **38.44%** |
| 9 | $2.49 \times 10^{-4}$ | $4.88 \times 10^{-15}$ | $3.48 \times 10^{-4}$ | 38.42% |

At degree 7, the normalized postselected state agrees with `scipy.linalg.solve` to **$8.55 \times 10^{-4} < 10^{-3}$** (fidelity $0.99999927$).

- **Parity-free GQSP vs. LCU-combined QSP for $e^{-i\tau H_{2q}/\alpha}$ ($\tau = 1.0$, physical time $t = \tau/\alpha = 0.4762$):**

| Evolution method | Queries $Q$ | Total qubits | Acceptance $p_{\mathrm{acc}}$ | Expected queries $Q/p_{\mathrm{acc}}$ | Rescaled op. error | Postselected fidelity | Compiled `CX` / `T+Tdg` |
|---|---:|---:|---:|---:|---:|---:|---|
| LCU-QSP (even $d=4$ + odd $d=5$) | 9 | 7 | 23.04% | 39.06 | $1.79 \times 10^{-5}$ | 0.9999999997 | 4,116 / 4,363 |
| **Analytic GQSP ($d = 5$)** | **5** | **6** | **27.08%** | **18.46** | $1.94 \times 10^{-5}$ | **0.9999999997** | **2,100 / 2,230** |
| **Laurent GQSP (order $m = 4$)** | **8** | **6** | **99.73%** | **8.02** | $4.95 \times 10^{-4}$ | **0.9999998248** | **3,360 / 3,568** |

At matched Jacobi–Anger truncation order ($d=5$, fidelity $0.9999999997$), Analytic GQSP cuts raw block queries from **9 to 5**, eliminates the LCU selector qubit, cuts compiled `CX` and `T` gates nearly in half ($4{,}116 \to 2{,}100$ `CX`), and boosts acceptance above LCU-QSP's $25\%$ ceiling ($23.04\% \to 27.08\%$), cutting expected queries per accepted shot by **$2.12\times$** ($39.06 \to 18.46$). Switching to order-4 Laurent GQSP pushes acceptance to **$99.73\%$**—a **$4.87\times$ reduction in expected queries per accepted shot** ($39.06 \to 8.02$) without oblivious amplitude amplification. (Note that multiplexing the even/odd QSP phase angles can share the first 4 calls to $U_A$ to lower LCU-QSP's raw query count from $9 \to 5$, but cannot bypass the $1/2$ LCU subnormalization barrier $p_{\mathrm{acc}} \le 25\%$.)

![Grand Unification results: Qubitization Chebyshev errors, unified QSVT sign and inverse polynomials, and LCU-QSP vs GQSP evolution](../../assets/generated/primitives-qsvt/qsvt-grand-unification.svg)

## End-to-end resource analysis

### Scalable logical circuit compilation ($n = 2\ldots 8$, $L = 4\ldots 16$, $d = 3\ldots 21$)

Separating scalable circuit construction from bounded dense verification lets us compile structured Pauli sums up to $n = 8$ system qubits and $L = 16$ terms (12 logical qubits) and QSVT circuits up to degree $d = 21$ without allocating statevectors:

| Circuit family | $n$ | $L$ | Degree $d$ | Logical qubits | Depth | Compiled `CX` | Explicit `T+Tdg` | Arbitrary `RX`/`RY`/`RZ` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Single $U_A$ | 2 | 4 | 1 | 4 | 40 | 22 | 19 | 9 |
| Single $U_A$ | 4 | 8 | 1 | 7 | 300 | 186 | 189 | 31 |
| Single $U_A$ | 6 | 16 | 1 | 10 | 1,640 | 1,204 | 1,289 | 123 |
| Single $U_A$ | 8 | 16 | 1 | 12 | 1,359 | 1,000 | 1,071 | 100 |
| QSVT on $(4, 8)$ | 4 | 8 | 3 | 8 | 1,226 | 750 | 769 | 126 |
| QSVT on $(4, 8)$ | 4 | 8 | 5 | 8 | 1,988 | 1,218 | 1,245 | 210 |
| QSVT on $(4, 8)$ | 4 | 8 | 9 | 8 | 3,512 | 2,154 | 2,197 | 378 |
| QSVT on $(4, 8)$ | 4 | 8 | 15 | 8 | 5,798 | 3,558 | 3,625 | 630 |
| QSVT on $(4, 8)$ | 4 | 8 | 21 | 8 | 8,084 | 4,962 | 5,053 | 882 |

Notice two clear structural laws: (i) at fixed $(n, L)$, QSVT gate counts and depth grow **strictly linearly** with polynomial degree $d$, and (ii) for single block encodings $U_A$, gate cost scales with the total Pauli weight of the $L$ terms (at $n = 8, L = 16$, the structured 1-local terms have lower mean Pauli weight than dense 2-qubit words at $n = 2, L = 16$, hence fewer controlled operations).

### Microsoft QDK 1.34.0 surface-code physical estimates on $H_{2q}$

We lower the complete measured circuits for a single block encoding $U_{H_{2q}}$, degree-5 QSVT, and degree-5 Analytic GQSP on $H_{2q}$ to explicit OpenQASM 3 and evaluate them with the pinned Microsoft QDK 1.34.0 rotated surface-code estimator (`GateBased`, 100 ns gate time, 500 ns measurement time, `RoundBasedFactory`, `PSSPC`, `UnionBound` composition with synthesis model allowance $\varepsilon_{\mathrm{syn}} = 10^{-4}$ and physical fault budget $1\%$ per execution) at $p = 10^{-3}$ and $p = 10^{-4}$ {cite:p}`ft_beverland_2022,ft_litinski_2019`:

| Circuit on $H_{2q}$ | Physical error $p$ | Logical qubits | Canonical `T` / `RZ` / `Meas` | $T$ per `RZ` (PSSPC) | Code distance $d$ (min-$q$) | Min peak physical qubits | Runtime at min-$q$ (ms) | Fastest runtime (ms) [qubits] |
|---|---:|---:|---|---:|---:|---:|---:|---|
| $U_{H_{2q}}$ ($d=1$) | $10^{-3}$ | 5 | 175 / 14 / 5 | 14 | 17 | 33,666 | 5.678 | 3.006 [49,458] |
| $U_{H_{2q}}$ ($d=1$) | $10^{-4}$ | 5 | 175 / 14 / 5 | 14 | 5 | 3,942 | 1.670 | 1.670 [3,942] |
| QSVT ($d=5$) | $10^{-3}$ | 6 | 1,211 / 76 / 6 | 16 | 21 | 56,260 | 47.649 | 24.959 [82,100] |
| QSVT ($d=5$) | $10^{-4}$ | 6 | 1,211 / 76 / 6 | 16 | 9 | 11,060 | 20.421 | 11.345 [14,700] |
| GQSP ($d=5$) | $10^{-3}$ | 6 | 2,380 / 76 / 6 | 16 | 19 | 59,500 | 63.498 | 36.762 [82,100] |
| GQSP ($d=5$) | $10^{-4}$ | 6 | 2,380 / 76 / 6 | 16 | 9 | 11,060 | 30.078 | 16.710 [14,700] |

Two quantitative lessons stand out immediately:

1. **Rotation-free `SELECT` matters enormously:** Because our Barenco borrowed-qubit decomposition keeps `SELECT` purely in Clifford+$T$, $U_{H_{2q}}$ carries only **14** arbitrary `RZ` rotations (all from `PREPARE`/`PREPARE` $^\dagger$), and both degree-5 QSVT and degree-5 GQSP carry **76** `RZ` rotations. Even so, synthesizing those 76 rotations at $16\,T$/rotation adds $1{,}216$ magic states—matching QSVT's explicit $1{,}211\,T$ count!
2. **Real fault-tolerant cost of controlled-$W$ in GQSP:** Controlling `SELECT` and $R_0$ on the signal qubit roughly doubles GQSP's explicit `T` count over single-parity QSVT ($2{,}380$ vs. $1{,}211$), increasing single-shot runtime by only $1.33\times$ at $p = 10^{-3}$ ($63.5$ vs. $47.6$ ms) while implementing a **full mixed-parity complex exponential** that would otherwise require two LCU-combined QSP branches (9 controlled queries, $> 2\times$ the cost) plus amplitude amplification.

![Logical QSVT gate scaling across n, L, d and Microsoft QDK 1.34.0 surface-code Pareto curves on H_2q](../../assets/generated/primitives-qsvt/qsvt-scaling-and-qdk.svg)

### End-to-end accounting caveats and explicit exclusions

Asymptotic query counts in $U_A$ hide four real costs that must appear in any fault-tolerant ledger:

1. **Normalization inflation ($\alpha$):** A poorly structured decomposition inflates $\alpha = \sum \lvert c_j\rvert$ and multiplies the required polynomial degree linearly.
2. **Block-encoding synthesis cost:** Every call to $U_A$ pays the full $T$-gate and rotation cost of `PREPARE`, `SELECT`, and `PREPARE` $^\dagger$.
3. **Subnormalization and postselection:** The QDK estimates above report **single-execution** physical costs; when acceptance probability $p_{\mathrm{acc}} < 1$ (e.g. $38.4\%$ for degree-7 inversion or $27.1\%$ for analytic GQSP), end-to-end wall-clock time must additionally include either $O(1/p_{\mathrm{acc}})$ serial repeats or $O(1/\sqrt{p_{\mathrm{acc}}})$ oblivious amplitude amplification rounds.
4. **Explicit exclusions:** The QDK surface-code projections are conditional mean-fit resource models (`PSSPC` mixed-fallback synthesis formula) and explicitly **exclude** classical Chebyshev/LP polynomial optimization, symmetric QSP phase finding, Fejér–Riesz spectral factorization, Qiskit compilation time, state preparation of non-trivial input vectors $\lvert b\rangle$, and real-time surface-code syndrome decoding latency outside the QDK model.

## Concrete implementations across this handbook

- **LCU and Taylor-series block encoding:** [Structured word-Taylor dynamics](../simulation/word-taylor.md) implements explicit degree and term-register `PREPARE`/`SELECT`, normalization-2 zero-LCU padding, and oblivious amplitude amplification {cite:p}`prim2_berry_taylor_2015`.
- **Qubitization and Hermitian QSP:** [Qubitization and quantum signal processing](../simulation/qsp.md) constructs explicit Pauli block encodings, verifies the two-dimensional invariant walk subspace, and builds real cosine filters and complex time-evolution circuits.
- **Generalized QSP without parity limits:** [Generalized QSP with supplied angles](../simulation/gqsp.md) constructs general $SU(2)$-steered complex unitary polynomials with explicit controlled-signal access.
- **QSVT for Hermitian and non-Hermitian linear systems:** [QSVT linear inverse](../linear-systems/qsvt.md), [Interval reciprocal QSVT](../linear-systems/reciprocal-qsvt.md), and [Non-Hermitian Pauli linear systems](../linear-systems/nonhermitian-qsvt.md) extend reciprocal QSVT to signed spectral intervals and Hermitian dilations.

## Verification and formalization

**Status: bounded circuit/QSVT/GQSP/QDK tests verified AND algebraic LCU, Qubitization, and QSP/GQSP invariants mechanically proved in Lean 4 (`OpenQuantumFormal.Primitives.BlockEncodingQubitization`).**

In addition to the 12 Python tests in `tests/test_block_encoding_qsvt.py`, our standalone Lean 4 library (`formal/OpenQuantumFormal/Primitives/BlockEncodingQubitization.lean`, pinned `v4.34.0-rc2`, zero `sorry`, zero custom axioms) proves symbolically over any commutative star-ring (instantiated on $D_8 = \mathbb{Z}[\zeta_8, \tfrac{1}{2}]$):

- Exact LCU `PREPARE`/`SELECT` zero-ancilla block equality and unitarity (`lcu_prepare_select_block`, `lcuCircuitBlock_unitary`),
- Low–Chuang 2D invariant-subspace theorem (`qubitization_two_dim_invariance`, zero axioms) and $\forall k \in \mathbb{N}$ Chebyshev walk identity $\Pi_0(W^k v_0) = T_k(x) v_0$ (`qubitization_chebyshev_pow`),
- QSP matrix structure, `SU(2)` normalization $|P(x)|^2 + (1-x^2)|Q(x)|^2 = 1$, symbolic degree bound $\deg(P_d) \le d$, definite parity $P_d(-x) = (-1)^d P_d(x)$, and Chebyshev correspondence (`qsp_matrix_form`, `qsp_unitarity_bound`, `qsp_degree_bound`, `qsp_definite_parity`, `qsp_zero_phases_eq_chebyshev`),
- GQSP unitarity and an explicit mixed-parity witness (`gqsp_parity_unrestricted`, `gqsp_breaks_definite_parity_D8`; see [Phase 1 verification receipt](../../assets/generated/formal-primitives/verification.json)).

Complementing those discrete-ring proofs, our Phase 2 Mathlib4 analytic package (`formal-analytic/OpenQuantumAnalytic/ContinuousQSVT.lean`, pinned `v4.36.0`, zero `sorry`, zero custom axioms) proves the continuous $\mathbb{C}$ QSP unitarity and polynomial representation (`qspSeq_unitary`, `qsp_poly_pair_exists`, `chebyshev_cos_identity`), the Gilyén–Su–Low–Wiebe QSVT singular-value polynomial transformation on Jordan 2D cosine–sine blocks (`qsvt_singular_value_transform`), and the HHL spectral-inverse operator-norm bound `‖P^{(SV)}(A) - (1/(2κ))A⁻¹‖_op ≤ ε` (`qsvt_spectral_inverse_opNorm_bound`; see [Phase 2 verification receipt](../../assets/generated/formal-analytic/verification.json)).

*Scope boundary:* Numerical SciPy phase-finding, Qiskit circuit lowering, and QDK surface-code fitting remain checked by unit tests rather than Lean.

All 12 tests in `tests/test_block_encoding_qsvt.py` pass and independently verify:

- Pure elementary-gate compliance (zero `UnitaryGate`, `PauliEvolutionGate`, `StatePreparation`, or `Initialize`) across all LCU, walk, QSVT, LCU-QSP, and GQSP circuits, including mixed `Y` Paulis and negative signs.
- Zero-ancilla block accuracy $< 10^{-14}$ on $H_{1q}$, $H_{2q}$, and $A_{\mathrm{inv}}$, and Chebyshev walk relation $\langle 0^a\rvert W^k\lvert 0^a\rangle = T_k(H_{2q}/\alpha)$ to $< 10^{-13}$ for $k = 0,1,2,3,4$.
- Odd degree-7 QSVT sign filter block accuracy $< 10^{-12}$, odd degree-7 reciprocal QSVT state accuracy $< 10^{-3}$ against `scipy.linalg.solve` (with monotonic convergence across $d = 5, 7, 9$), and Analytic/Laurent GQSP query and acceptance advantages over LCU-QSP against `scipy.linalg.expm`.
- Strict dense-simulation guard (`MAX_DENSE_TOTAL_QUBITS = 10`), scalable compilation at $n = 8, L = 16$, OpenQASM 3 export cleanliness, and real Microsoft QDK 1.34.0 resource budgets.

All 6 code cells of `notebooks/block_encoding_qsvt.ipynb` execute cleanly from a fresh kernel with zero errors.

## Reproduce and downloads

From a project checkout using the locked Python 3.12 environment:

```bash
.venv/bin/python scripts/generate_block_encoding_qsvt.py
.venv/bin/python -m pytest -q tests/test_block_encoding_qsvt.py
.venv/bin/python -m jupyter nbconvert --to notebook --execute --inplace notebooks/block_encoding_qsvt.ipynb
```

## References

```{bibliography}
:filter: docname in docnames
```
