---
title: "Convex, semidefinite, and gradient optimization"
description: "Jordan's quantum gradient estimation, Matrix Multiplicative Weights Update SDP solving with explicit Gibbs circuits, linear programming, and quantum interior-point trade-offs."
downloads:
  - file: ../../notebooks/convex_optimization.ipynb
    title: "Executable notebook"
  - file: ../../assets/generated/openquantum-code.zip
    title: "Implementation and tests"
---

## Motivation and intuition

Continuous convex optimization—spanning smooth unconstrained minimization, linear programming (LP), and semidefinite programming (SDP)—underlies control, operations research, portfolio allocation, statistical learning, and quantum information theory. Unlike unstructured combinatorial search, convex programs admit strong duality and polynomial-time classical algorithms, setting a high classical bar for any quantum proposal {cite:p}`cvx_dalzell2025`.

Quantum algorithms target two complementary subroutines inside convex optimization:

1. **Gradient estimation in high dimension.** Classical finite differences require $d+1$ (or $2d$) function evaluations to approximate $\nabla f(x_0) \in \mathbb{R}^d$. Jordan's quantum gradient algorithm evaluates a phase oracle in superposition over a hypercube grid around $x_0$ and applies parallel inverse Quantum Fourier Transforms (QFTs), extracting all $d$ partial derivatives simultaneously from a **single** oracle query for linear functions—and with $O(\sqrt{d})$-type query advantages under smoothness and bounded-derivative promises {cite:p}`cvx_jordan2005,cvx_gilyen2019`.
2. **Primal-dual Gibbs sampling and Newton steps for LPs and SDPs.** In Matrix Multiplicative Weights Update (MMWU) SDP solvers, the classical bottleneck is computing matrix exponentials $\rho^{(t)} \propto e^{-\eta \sum_\tau M^{(\tau)}}$ and constraint traces $\mathrm{Tr}(A_j \rho^{(t)})$ for $n \times n$ matrices with $m$ constraints {cite:p}`cvx_arora2012,cvx_brandao2017,cvx_vanapeldoorn2019`. Quantum SDP solvers prepare $\rho^{(t)}$ as a quantum Gibbs state and use quantum amplitude estimation and minimum finding to accelerate dependence on $n$ and $m$ from polynomial to square-root, at the expense of strong polynomial dependence on scale and accuracy parameters. Quantum interior-point methods (QIPMs) instead pursue logarithmic accuracy $\log(1/\epsilon)$ by invoking quantum linear-system solvers inside Newton's method {cite:p}`cvx_kerenidis2020,cvx_augustino2023`.

```{note}
Implementation scope

This chapter builds explicit elementary-gate circuits (zero opaque matrix, QFT, or state-preparation gates) and verified classical audits for four core pillars: (1) 2D Jordan quantum gradient estimation with `RZ`/`CP` phase-kickback oracles and explicit inverse QFTs, verified against analytic gradients and classical finite differences across linear and quadratic objectives plus scalable $(d, b)$ generation and QDK `qdk.qre` surface-code estimation; (2) the Gilyén–Arunachalam–Wiebe (GAW) higher-order ($m=2$) quantum gradient stencil on a 1D cubic objective (using `RZ`, `CP`, and Toffoli-aided 3-qubit `CCX + CP + CCX` phase gates) and on $\sin(x)$, verifying $O(h) \to O(h^2) \to O(h^4)$ and exact cubic cancellation; (3) an end-to-end MMWU quantum SDP and zero-sum matrix game solver on a non-commuting $2 \times 2$ SDP with a curved positive-semidefinite boundary, preparing every Gibbs state via an explicit two-qubit thermofield-double circuit (`RY`, `CX`, `RY`) checked against `scipy.linalg.expm` and `scipy.optimize.linprog`; and (4) a concrete 3-variable, 2-constraint standard-form LP logarithmic-barrier central-path and QIPM Newton-system conditioning audit from $\mu = 1.0$ to $\mu = 10^{-7}$.
```

## Problem and input/output contracts

### 1. Jordan's quantum gradient estimation

Given a smooth scalar objective $f : \mathbb{R}^d \to \mathbb{R}$ and a base point $x_0 \in \mathbb{R}^d$, we discretize a neighborhood of $x_0$ onto a $2^b \times \dots \times 2^b$ hypercube grid with spacing $h > 0$:

$$x(k) = x_0 + h \delta(k), \qquad k = (k_1, \dots, k_d) \in \{0, 1, \dots, 2^b - 1\}^d,$$

where $\delta_j(k_j) = k_j$ on the forward grid or $\delta_j(k_j) = k_j - (2^b - 1)/2$ on the centered grid. For our concrete 2D benchmark,

$$f(x_1, x_2) = c_1 x_1 + c_2 x_2 + \frac{1}{2}\bigl(q_1 x_1^2 + q_2 x_2^2\bigr).$$

With full representable gradient span $[-s/2, s/2)$ and per-bin resolution $\Delta g = s / 2^b$, the phase-kickback oracle acts on $db$ qubits as

$$O_f \lvert k_1, \dots, k_d \rangle = \exp\!\left(2\pi i \frac{f(x_0 + h \delta(k))}{2^b h \cdot \Delta g}\right) \lvert k_1, \dots, k_d \rangle.$$

Applying $H^{\otimes db}$, one query to $O_f$, and an explicit inverse QFT on each $b$-qubit coordinate register yields a measurement sample $\hat{g} \in \bigl(\Delta g \cdot \mathbb{Z}\bigr)^d$ estimating $\nabla f(x_0)$.

### 2. Trace-normalized SDP and zero-sum matrix game

Consider the primal semidefinite program over $2 \times 2$ density matrices $\rho \succeq 0$, $\mathrm{Tr}(\rho) = 1$:

$$\min_{\rho \succeq 0,\; \mathrm{Tr}(\rho) = 1} \mathrm{Tr}(C \rho) \qquad \text{subject to} \qquad \mathrm{Tr}(A_1 \rho) \le b_1, \quad \mathrm{Tr}(A_2 \rho) \le b_2,$$

with explicit non-commuting symmetric matrices

$$C = \begin{pmatrix} 0 & 0 \\ 0 & 1 \end{pmatrix}, \qquad A_1 = \begin{pmatrix} 1 & -0.25 \\ -0.25 & 0 \end{pmatrix}, \; b_1 = 0.75, \qquad A_2 = \begin{pmatrix} 0.7 & 0.4 \\ 0.4 & 0.3 \end{pmatrix}, \; b_2 = 0.92.$$

Writing $\rho = \frac{1}{2}(I + r_x X + r_z Z)$ on the Bloch disk $r_x^2 + r_z^2 \le 1$, the exact KKT optimum lies on the **curved rank-1 semidefinite boundary** at $(r_x^*, r_z^*) = (0.6, 0.8)$:

$$\rho^* = \begin{pmatrix} 0.9 & 0.3 \\ 0.3 & 0.1 \end{pmatrix} = \lvert \psi^* \rangle \langle \psi^* \rvert, \qquad \lvert \psi^* \rangle = \frac{3\lvert 0\rangle + \lvert 1\rangle}{\sqrt{10}}, \qquad \gamma^* = \mathrm{Tr}(C \rho^*) = 0.1.$$

Constraint $A_1$ is active ($\mathrm{Tr}(A_1 \rho^*) = 0.75$) while $A_2$ has slack $0.02$ ($\mathrm{Tr}(A_2 \rho^*) = 0.90 < 0.92$). The dual $\max_{y \ge 0} \bigl[\lambda_{\min}(C + y_1 A_1 + y_2 A_2) - y_1 b_1 - y_2 b_2\bigr]$ attains strong duality at $y^* = (0.6, 0.0)$, where $C + 0.6 A_1 = 0.8 I - 0.2 Z - 0.15 X$ has minimum eigenvalue $0.8 - \sqrt{0.2^2 + 0.15^2} = 0.55$ and $0.55 - 0.6 \times 0.75 = 0.1 = \gamma^*$.

Testing feasibility at a candidate value $\gamma$ is equivalent to the two-player zero-sum matrix game

$$v(\gamma) = \min_{\rho \succeq 0,\; \mathrm{Tr}(\rho)=1} \max_{j \in \{0, 1, 2\}} \mathrm{Tr}(M_j \rho) = \max_{p \in \Delta_3} \lambda_{\min}\!\left(\sum_{j=0}^2 p_j M_j\right),$$

with shifted payoff operators $M_0 = C - \gamma I$, $M_1 = A_1 - b_1 I$, and $M_2 = A_2 - b_2 I$. At $\gamma = \gamma^* = 0.1$, the exact minimax saddle point is $(\rho^*, p^*)$ with $p^* = (5/8, 3/8, 0)$ and game value $v(\gamma^*) = 0$.

## Fundamental algorithms and complexity

### Jordan's gradient algorithm and Gilyén–Arunachalam–Wiebe refinements

Expanding $f(x_0 + h\delta)$ to second order around $x_0$ yields

$$\frac{2\pi}{2^b h \Delta g}\bigl(f(x_0 + h\delta) - f(x_0)\bigr) = \sum_{j=1}^d \left[\frac{2\pi}{2^b}\left(\frac{g_j}{\Delta g}\right) \delta_j + \frac{\pi h}{s} q_j \delta_j^2\right],$$

where $g_j = \partial_j f(x_0) = c_j + q_j x_{0,j}$. Expanding the binary integer $k_j = \sum_{r=0}^{b-1} 2^r z_{j,r}$ using $z_{j,r}^2 = z_{j,r}$ compiles $O_f$ directly into $db$ single-qubit `RZ` gates plus $d\binom{b}{2}$ two-qubit `CP` gates—with zero opaque gates.

- **Exact linear regime ($q = 0$):** Each register enters the Fourier eigenstate $\frac{1}{\sqrt{2^b}} \sum_k e^{2\pi i m_j k / 2^b} \lvert k\rangle$ with $m_j = g_j / \Delta g$. A single oracle query followed by parallel inverse QFTs recovers the exact integer-grid gradient with probability $1$.
- **Quadratic curvature ($q \neq 0$) and GAW higher-order stencils ($m = 2$):** On a forward grid ($\delta_j = k_j$), the quadratic phase $\frac{\pi h}{s} q_j k_j^2$ introduces an asymmetric slope shift $\approx \frac{1}{2} q_j h (2^b - 1)$ alongside quadratic phase curvature, causing root-mean-square gradient error to scale as $O(h)$ and peak-probability loss $1 - P_{\mathrm{peak}}$ to scale as $O(h^2)$. Centering the grid ($\delta_j = k_j - (2^b-1)/2$) eliminates odd-order circular-mean bias on pure quadratics, and applying the symmetrized degree-$1$ oracle $O_f(+h)^{+1/2} O_f(-h)^{-1/2}$ cancels all even Taylor terms ($x^2, x^4, \dots$) identically in the phase, leaving an $O(h^2)$ cubic residual $\frac{1}{6} r h^2 \delta^3$. To remove the cubic term as well, Gilyén, Arunachalam, and Wiebe {cite:p}`cvx_gilyen2019` compose a coherent degree-$2m$ central finite-difference phase oracle. At degree $m = 2$ with Richardson weights $a_1 = 4/3, a_2 = -1/3$,

  $$D_{2, h} f(x_0; \delta) = \frac{4}{3} \frac{f(x_0 + h\delta) - f(x_0 - h\delta)}{2h} - \frac{1}{3} \frac{f(x_0 + 2h\delta) - f(x_0 - 2h\delta)}{4h},$$

  the coherent four-query phase oracle $\exp\!\bigl(i \frac{2\pi}{s} D_{2,h} f(x_0; \delta)\bigr) = O_{f, +h}^{+2/3} O_{f, -h}^{-2/3} O_{f, +2h}^{-1/12} O_{f, -2h}^{+1/12}$ cancels the $x^2$, $x^3$, and $x^4$ Taylor terms identically—achieving **exact** zero error on any cubic polynomial and reducing general smooth truncation error to $O(h^4)$ (scaling to $O(h^{2m})$ at general degree $m$). For Gevrey-smooth objectives this yields $\widetilde{O}(\sqrt{d}/\epsilon)$ queries—a quadratic dimension advantage over classical $O(d)$ finite differences, though still requiring coherent phase-oracle access to $f$ rather than classical black-box function evaluations {cite:p}`cvx_vanapeldoorn2020,cvx_chakrabarti2020`.

### Matrix Multiplicative Weights Update (MMWU) for SDPs

Given payoffs $\{M_0, \dots, M_{m-1}\}$ with spectral width $\rho_w = \max_j \|M_j\|_2$ on dimension $d$, the MMWU outer loop iterates for $t = 1, \dots, T$:

1. Prepare the quantum Gibbs state

   $$\rho^{(t)} = \frac{\exp\!\left(-\eta \sum_{\tau=1}^{t-1} M^{(\tau)}\right)}{\mathrm{Tr}\!\left(\exp\!\left(-\eta \sum_{\tau=1}^{t-1} M^{(\tau)}\right)\right)}.$$

2. Evaluate $\mathrm{Tr}(M_j \rho^{(t)})$ for each constraint $j$ and let the dual oracle select the worst violation $j_t = \arg\max_j \mathrm{Tr}(M_j \rho^{(t)})$, setting $M^{(t)} = M_{j_t}$.
3. Form the time-averaged primal state $\bar{\rho}_T = \frac{1}{T}\sum_{t=1}^T \rho^{(t)}$ and dual distribution $\bar{p}_T = \frac{1}{T}\sum_{t=1}^T e_{j_t}$.

With learning rate $\eta = \sqrt{\ln d / T} / \rho_w$, the primal upper bound $P_T = \max_j \mathrm{Tr}(M_j \bar{\rho}_T)$ and dual lower bound $D_T = \lambda_{\min}\bigl(\sum_j (\bar{p}_T)_j M_j\bigr)$ satisfy $D_T \le v(\gamma) \le P_T$ and close the duality gap at rate $P_T - D_T = O\bigl(\rho_w \sqrt{\ln d / T}\bigr)$ {cite:p}`cvx_arora2012`. Setting $T = O(\rho_w^2 \ln d / \epsilon^2)$ drives the additive error below $\epsilon$.

In our explicit $2 \times 2$ implementation, any real symmetric $H^{(t)} = \eta \sum_{\tau < t} M^{(\tau)} = a I + b Z + c X$ is diagonalized analytically via $R_y(\theta_t)$ with $\theta_t = \operatorname{atan2}(c, b)$ and eigenvalues $a \pm r$, $r = \sqrt{b^2 + c^2}$. A three-gate, two-qubit **thermofield-double (TFD)** circuit on system qubit $q_0$ and purification ancilla $q_1$—`RY(phi, 0)` with $\phi = 2\arccos(\sqrt{p_0})$, `CX(0, 1)`, and `RY(theta_t, 0)`—prepares $\lvert \Psi_{\mathrm{TFD}}\rangle$ whose reduced density matrix on $q_0$ equals $\rho^{(t)}$ identically without `StatePreparation` or `UnitaryGate`.

## Important variants and end-to-end scaling barriers

### Quantum MMWU-SDP and Linear Programming scaling

Quantum SDP solvers replace the classical $O(n^\omega)$ matrix exponential and $O(m)$ constraint scan with quantum Gibbs-state preparation (via QSVT or quantum walks) and quantum minimum finding over constraints {cite:p}`cvx_brandao2017,cvx_brandao2019,cvx_vanapeldoorn2019`. For an SDP of matrix dimension $n$, $m$ constraints, sparsity $s$, primal trace bound $R$, and dual $\ell_1$-norm bound $r$, the best known query complexity scales as

$$\widetilde{O}\!\left(\left(\sqrt{m} + \sqrt{n}\frac{R r}{\epsilon}\right) s \left(\frac{R r}{\epsilon}\right)^4\right)$$

(with further improvements for low-rank or quantum-state-input instances {cite:p}`cvx_brandao2019`). Specializing to diagonal matrices yields quantum zero-sum LP solvers with $\widetilde{O}\bigl((\sqrt{m} + \sqrt{n}) \cdot \mathrm{poly}(R r / \epsilon)\bigr)$ scaling. While the $\sqrt{m}$ and $\sqrt{n}$ dependence beats classical $\Omega(m + n)$ lower bounds in the oracle model, three end-to-end barriers restrict practical speedups {cite:p}`cvx_dalzell2025`:

1. **Severe scale-to-accuracy blowup $(R r / \epsilon)^c$:** Because MMWU is a first-order method, runtime scales polynomially—typically quartically or quintically—in the normalized scale parameter $\gamma_{\mathrm{scale}} = R r / \epsilon$. In realistic combinatorial or engineering SDPs, $R$ and $r$ themselves often grow polynomially with $n$ or $m$, wiping out the $\sqrt{mn}$ advantage even at moderate accuracy $\epsilon = 10^{-3}$.
2. **Block-encoding and QRAM loading costs:** Achieving $\widetilde{O}(\sqrt{m} + \sqrt{n})$ assumes coherent quantum access to the matrices $A_j$ via sparse oracles or QRAM tree structures. Constructing and maintaining QRAM data structures for unstructured classical input data requires $\Omega(mn s)$ classical work up front, negating any sublinear speedup unless the matrices are generated implicitly on the fly.
3. **Output extraction:** Quantum MMWU produces a classical sparse dual vector $y$ (since only $T = O((Rr/\epsilon)^2 \log n)$ constraints are updated) or quantum Gibbs samples of $\rho$; reconstructing a full classical $n \times n$ primal matrix $\rho$ would require $\Omega(n^2)$ measurements.

### Quantum Interior-Point Methods (QIPMs)

To eliminate the $\mathrm{poly}(1/\epsilon)$ barrier of MMWU, Quantum Interior-Point Methods {cite:p}`cvx_kerenidis2020,cvx_augustino2023` follow the logarithmic-barrier central path $(x(\mu), y(\mu), s(\mu))$ satisfying $A x = b$, $A^T y + s = c$, $x_i s_i = \mu$ ($x, s > 0$) in $O(\sqrt{n} \log(1/\epsilon))$ outer Newton iterations {cite:p}`cvx_wright1997`, solving the linearized Newton system at each step with a quantum linear-system solver (QLS) followed by classical tomography of $(\Delta x, \Delta y, \Delta s)$. Specifically, eliminating $\Delta s = X^{-1}(r_c - S \Delta x)$ produces the symmetric indefinite **augmented Newton system** and the $m \times m$ **Schur-complement (normal equations) matrix**

$$N_{\mathrm{aug}}(\mu) = \begin{pmatrix} -X^{-1} S & A^T \\ A & 0 \end{pmatrix}, \qquad M(\mu) = A X S^{-1} A^T = \bigl(A D^{1/2}\bigr)\bigl(A D^{1/2}\bigr)^T, \quad D = X S^{-1}.$$

Despite logarithmic accuracy $\log(1/\epsilon)$ in the outer loop, end-to-end QIPM analyses expose three major bottlenecks {cite:p}`cvx_augustino2023,cvx_dalzell2025`:

1. **Central-path condition-number blowup:** By strict complementarity along the central path, active basic variables ($x_i^* > 0, s_i^* = 0$) scale as $x_i(\mu)/s_i(\mu) = \Theta(1/\mu)$ while non-basic variables ($x_i^* = 0, s_i^* > 0$) scale as $x_i(\mu)/s_i(\mu) = \Theta(\mu)$. Consequently, even on a **non-degenerate** LP, $\kappa\bigl(N_{\mathrm{aug}}(\mu)\bigr) = \Theta(1/\mu)$ blows up inversely with the duality gap $x^T s = n \mu$. Eliminating into the Schur complement $M(\mu) = A X S^{-1} A^T$ keeps $\kappa(M(\mu)) = O(1)$ only when the optimal basis $A_B$ has full row rank; under **primal degeneracy** (ubiquitous in network and combinatorial LPs), even $\kappa(M(\mu)) = \Theta(1/\mu^2)$ and $\kappa(A D^{1/2}) = \Theta(1/\mu)$ explode. Because QLS scales linearly in $\kappa$, the cumulative query proxy $\sum_k \kappa(\mu_k)$ is dominated by the final $\Theta(1/\epsilon)$ step—forfeiting the $\log(1/\epsilon)$ interior-point advantage.
2. **Tomography overhead per Newton step:** Reading out the classical Newton vector of dimension $N_{\mathrm{var}}$ to precision $\xi$ requires $\widetilde{O}(N_{\mathrm{var}} / \xi)$ or $\widetilde{O}(N_{\mathrm{var}} / \xi^2)$ quantum state preparations per iteration, which must be tight enough ($\xi$ shrinking along the central path) to preserve primal-dual feasibility.
3. **Block-encoding and QRAM updates:** Each Newton step modifies the scaling matrix $D = X S^{-1}$ dynamically, requiring refreshed QRAM or block-encoding trees at every outer iteration.

## Small explicit circuits and independent classical checks

### 2D Jordan quantum gradient ($d = 2$, $b = 3$)

We fix $x_0 = (0.5, 0.5)$ and representable gradient span $s = 4.0$ ($\Delta g = 0.5$, signed bins $\{-2.0, -1.5, \dots, 1.5\}$) so that both our linear objective $c = (1.0, -0.5), q = (0, 0)$ and our quadratic objective $c = (0.5, -0.75), q = (1.0, 0.5)$ share the exact interior gradient $\nabla f(x_0) = (1.0, -0.5)$. The six-qubit circuit applies $H^{\otimes 6}$, one explicit `RZ`/`CP` phase-kickback oracle, and explicit inverse QFTs on both three-qubit registers.

![2D Jordan quantum gradient explicit circuit on 6 qubits](../../assets/generated/convex-optimization/jordan-gradient-circuit.svg)

| Objective & grid | Step $h$ | MAP estimate | $P(\text{exact peak})$ | Gradient RMSE | Circular-mean err | Classical FD err |
|---|---:|---|---:|---:|---:|---:|
| Linear ($q = 0$) | $0.05$ | $(1.0, -0.5)$ | $1.000000$ | $3.70 \times 10^{-16}$ | $1.11 \times 10^{-16}$ | $9.93 \times 10^{-16}$ |
| Quadratic, forward | $0.02$ | $(1.0, -0.5)$ | $0.917422$ | $3.59 \times 10^{-1}$ | $5.92 \times 10^{-3}$ | $1.12 \times 10^{-2}$ |
| Quadratic, centered | $0.02$ | $(1.0, -0.5)$ | $0.993541$ | $5.44 \times 10^{-2}$ | $1.11 \times 10^{-16}$ | $9.93 \times 10^{-16}$ |
| Quadratic, forward | $0.08$ | $(1.0, -0.5)$ | $0.233511$ | $1.11$ | $3.24 \times 10^{-1}$ | $4.47 \times 10^{-2}$ |
| Quadratic, centered | $0.08$ | $(1.0, -0.5)$ | $0.900872$ | $2.23 \times 10^{-1}$ | $2.22 \times 10^{-16}$ | $4.97 \times 10^{-16}$ |

Across the step-size sweep $h \in \{0.005, 0.01, 0.02, 0.04, 0.08, 0.16\}$, both forward-grid and centered-grid RMSE scale cleanly as $O(h)$ (doubling $h$ from $0.01$ to $0.02$ increases forward RMSE by $1.99\times$ and centered RMSE by $2.00\times$), while $1 - P_{\mathrm{peak}}$ scales as $O(h^2)$. Centering reduces RMSE by $6.6\times$ and cuts peak loss by $13\times$ while cancelling the circular-mean bias to machine zero.

![Jordan gradient marginal distributions and step-size error scaling](../../assets/generated/convex-optimization/jordan-gradient-distribution.svg)

### GAW higher-order ($m = 2$) quantum gradient stencil on cubic and $\sin(x)$ objectives

To isolate cubic and higher-order truncation errors, we build an explicit elementary-gate four-qubit phase-kickback circuit (`build_cubic_gaw_gradient_circuit`, $b = 3$ data qubits plus one cleanly uncomputed Toffoli ancilla) for the 1D cubic objective

$$f(x) = 0.65 x + \frac{1}{2}(0.4) x^2 + \frac{1}{6}(1.2) x^3 \qquad \text{at } x_0 = 0.5, \quad f'(x_0) = 1.0, \; f''(x_0) = 1.0, \; f'''(x_0) = 1.2.$$

Expanding $k^3 = \bigl(\sum_{u=0}^{b-1} 2^u z_u\bigr)^3$ compiles the cubic phase directly into `RZ` (single-bit), `CP` (pairwise), and Toffoli-aided 3-qubit controlled-phase gates (`CCX + CP + CCX`) that return the ancilla to $\lvert 0\rangle$ with zero leakage ($< 10^{-26}$). The full coherent GAW $m = 2$ circuit (`a_1 = 4/3`, `a_2 = -1/3`) decomposes to $219$ elementary logical gates ($89$ `CX`, $61$ `RZ`, $53$ `T`/`Tdg`, depth $164$). We also test the transcendental function $f(x) = \sin(x)$ at $x_0 = \pi/3$ ($f'(x_0) = 0.5$, all higher derivatives nonzero) using an exact Walsh–Hadamard `CX`/`RZ` diagonal phase compiler (`build_sin_gaw_gradient_circuit`):

| Step $h$ | Cubic Forward RMSE [$O(h)$] | Cubic Degree-1 ($m=1$) RMSE [$O(h^2)$] | Cubic GAW ($m=2$) RMSE [exact] | $\sin x$ Forward RMSE [$O(h)$] | $\sin x$ Degree-1 ($m=1$) RMSE [$O(h^2)$] | $\sin x$ GAW ($m=2$) RMSE [$O(h^4)$] |
|---:|---:|---:|---:|---:|---:|---:|
| $0.02$ | $3.60 \times 10^{-1}$ | $5.30 \times 10^{-3}$ | $8.34 \times 10^{-16}$ | $2.23 \times 10^{-1}$ | $1.67 \times 10^{-3}$ | $1.77 \times 10^{-6}$ |
| $0.04$ | $7.17 \times 10^{-1}$ | $2.12 \times 10^{-2}$ | $6.94 \times 10^{-16}$ | $4.28 \times 10^{-1}$ | $6.67 \times 10^{-3}$ | $2.83 \times 10^{-5}$ |
| $0.08$ | $1.12$ | $8.58 \times 10^{-2}$ | $4.51 \times 10^{-16}$ | $6.69 \times 10^{-1}$ | $2.66 \times 10^{-2}$ | $4.49 \times 10^{-4}$ |
| $0.16$ | $1.99$ | $3.53 \times 10^{-1}$ | $1.31 \times 10^{-15}$ | $5.93 \times 10^{-1}$ | $1.04 \times 10^{-1}$ | $6.98 \times 10^{-3}$ |

On the cubic objective, symmetrized degree-$1$ Jordan cancels the quadratic curvature identically yet retains an exact $O(h^2)$ cubic error (doubling $h$ scales RMSE by $4.01\times$, $4.04\times$, $4.11\times$), whereas the coherent GAW $m = 2$ stencil eliminates the cubic error completely to machine precision ($\mathrm{RMSE} \le 1.3 \times 10^{-15}$, circular-mean error $0.0$, $P(\text{exact peak}) = 1.000000$ at every $h$). On $\sin(x)$, GAW $m = 2$ exhibits exact $O(h^4)$ scaling ($15.97\times$, $15.88\times$, $15.53\times$ per doubling of $h$), cutting RMSE at $h = 0.02$ by **$943\times$** over degree-$1$ centered Jordan and **$126,000\times$** over forward Jordan.

### MMWU $2 \times 2$ SDP and zero-sum game verification

Independent dual optimization confirms $\gamma^* = 0.100000$ (duality gap $2.78 \times 10^{-17}$, numerical dual $y^* = (0.600000, 0.0)$), and a companion classical three-constraint diagonal zero-sum matrix game verified via `scipy.optimize.linprog` confirms exact LP strong duality ($v^* = 0.5$, gap $5.55 \times 10^{-17}$).

Running MMWU at $\gamma = \gamma^* = 0.1$ for $T = 150$ iterations with our explicit two-qubit TFD Gibbs circuit:

- **Gibbs circuit fidelity:** Across all $150$ iterations, the reduced density matrix $\rho^{(t)}$ extracted from the three-gate `RY + CX + RY` circuit matches `scipy.linalg.expm` to maximum Frobenius error $8.66 \times 10^{-15}$.
- **Primal-dual convergence:** At $T = 150$, $P_{150} = +0.06110$, $D_{150} = -0.00014$, giving duality gap $0.06123$ (tracking the theoretical $O(1/\sqrt{t})$ envelope) and recovered dual weights $\bar{p}_{150} = (0.6333, 0.3667, 0.0)$ close to exact $p^* = (0.625, 0.375, 0.0)$, while correctly identifying constraint $A_2$ as inactive.
- **Total quantum workload:** $150 \times 3 = 450$ quantum circuit calls totaling $1,347$ decomposed logical gates ($450$ `CX` gates).
- **Outer binary search:** Eight bisection steps over $\gamma \in [0, 0.5]$ ($240$ MMWU iterations per step, $5,760$ circuit calls total) recover $\hat{\gamma} = 0.100586$ against exact $\gamma^* = 0.1$ (error $5.86 \times 10^{-4}$).

![MMWU primal-dual convergence and O(1/sqrt(t)) duality gap on 2x2 SDP](../../assets/generated/convex-optimization/mwu-sdp-convergence.svg)

### Concrete LP central-path and QIPM Newton-system conditioning audit

To quantify the QIPM conditioning barrier directly, we audit two concrete $3$-variable, $2$-equality-constraint standard-form linear programs ($\min c^T x$ s.t. $A x = b$, $x \ge 0$), each independently solved via `scipy.optimize.linprog` (HiGHS) and traced along the exact logarithmic-barrier central path across $15$ geometric barrier steps $\mu_k = 10^{-k/2}$ from $\mu = 1.0$ down to $\mu = 10^{-7}$:

1. **Non-degenerate benchmark:** $A = \begin{pmatrix} 1 & 1 & 1 \\ 1 & 2 & 0.5 \end{pmatrix}$, $b = \begin{pmatrix} 3 \\ 4 \end{pmatrix}$, $c = \begin{pmatrix} 1 \\ 1 \\ 3 \end{pmatrix}$, with unique optimum $x^* = (2, 1, 0)^T$, $y^* = (1, 0)^T$, $s^* = (0, 0, 2)^T$, $c^T x^* = 3$.
2. **Primal-degenerate companion:** $A = \begin{pmatrix} 1 & 1 & 0.5 \\ 1 & 0.5 & 1 \end{pmatrix}$, $b = \begin{pmatrix} 2 \\ 2 \end{pmatrix}$, $c = \begin{pmatrix} 1 \\ 2 \\ 3 \end{pmatrix}$, with unique primal-degenerate vertex $x^* = (2, 0, 0)^T$, $c^T x^* = 2$.

| Barrier $\mu$ | Duality gap $x^T s = 3\mu$ | Non-deg. $\kappa(N_{\mathrm{aug}}(\mu))$ | Non-deg. $\kappa(M(\mu))$ | Non-deg. $\sum \kappa(N_{\mathrm{aug}})$ | Deg. $\kappa(A D^{1/2})$ | Deg. $\kappa(M(\mu))$ | Classical $K n^3$ ops |
|---:|---:|---:|---:|---:|---:|---:|---:|
| $10^{0}$ | $3.00 \times 10^{0}$ | $3.07 \times 10^{1}$ | $35.54$ | $3.07 \times 10^{1}$ | $9.30 \times 10^{0}$ | $8.65 \times 10^{1}$ | $27$ |
| $10^{-1}$ | $3.00 \times 10^{-1}$ | $1.13 \times 10^{2}$ | $39.12$ | $1.88 \times 10^{2}$ | $9.70 \times 10^{1}$ | $9.41 \times 10^{3}$ | $81$ |
| $10^{-2}$ | $3.00 \times 10^{-2}$ | $1.06 \times 10^{3}$ | $40.10$ | $1.58 \times 10^{3}$ | $9.88 \times 10^{2}$ | $9.76 \times 10^{5}$ | $135$ |
| $10^{-3}$ | $3.00 \times 10^{-3}$ | $1.05 \times 10^{4}$ | $40.21$ | $1.54 \times 10^{4}$ | $9.90 \times 10^{3}$ | $9.80 \times 10^{7}$ | $189$ |
| $10^{-4}$ | $3.00 \times 10^{-4}$ | $1.05 \times 10^{5}$ | $40.22$ | $1.53 \times 10^{5}$ | $9.90 \times 10^{4}$ | $9.80 \times 10^{9}$ | $243$ |
| $10^{-5}$ | $3.00 \times 10^{-5}$ | $1.05 \times 10^{6}$ | $40.23$ | $1.53 \times 10^{6}$ | $9.90 \times 10^{5}$ | $9.80 \times 10^{11}$ | $297$ |
| $10^{-6}$ | $3.00 \times 10^{-6}$ | $1.05 \times 10^{7}$ | $40.23$ | $1.53 \times 10^{7}$ | $9.90 \times 10^{6}$ | $9.80 \times 10^{13}$ | $351$ |
| $10^{-7}$ | $3.00 \times 10^{-7}$ | $1.05 \times 10^{8}$ | $40.23$ | $1.53 \times 10^{8}$ | $9.90 \times 10^{7}$ | $9.80 \times 10^{15}$ | $405$ |

At every outer step, primal, dual, and centrality residuals remain below $10^{-13}$ and $x^T s = 3\mu$ holds identically. On the non-degenerate LP, $\kappa\bigl(N_{\mathrm{aug}}(\mu)\bigr) = \Theta(1/\mu)$ grows by **$3.41 \times 10^6\times$**, driving the cumulative QLS query proxy to $1.53 \times 10^8$ (with **$68.4\%$** consumed by the final $\mu = 10^{-7}$ step alone!) versus just $405$ dense arithmetic operations ($O(n^3 \log(1/\epsilon))$) in classical IPM. On the primal-degenerate LP, even the Schur-complement matrix $M(\mu) = A X S^{-1} A^T$ suffers a $\Theta(1/\mu^2)$ catastrophe ($9.80 \times 10^{15}$ at $\mu = 10^{-7}$, with Cholesky/SVD factor $\kappa(A D^{1/2}) = \Theta(1/\mu)$ growing by $1.06 \times 10^7\times$).

![GAW higher-order quantum gradient stencil scaling and QIPM central-path Newton conditioning blowup](../../assets/generated/convex-optimization/gaw-and-qipm-conditioning.svg)

## Size scaling and fault-tolerant surface-code resource analysis

### Scalable Jordan gradient gate counts ($d = 1..8$, $b = 2..6$)

For separable quadratic objectives, each coordinate register contributes $O(b^2)$ gates from the `CP` quadratic phase oracle and inverse QFT, giving $O(db^2)$ total logical gates across $db$ qubits in a single oracle query (selected slices from `logical-scaling.csv`):

| Dimension $d$ | Bits $b$ | Logical qubits $db$ | Total logical gates | `CX` gates | Continuous rotations | Depth | Oracle queries |
|---:|---:|---:|---:|---:|---:|---:|---:|
| $1$ | $3$ | $3$ | $40$ | $15$ | $20$ | $33$ | $1$ |
| $2$ | $3$ | $6$ | $80$ | $30$ | $40$ | $33$ | $1$ |
| $4$ | $4$ | $16$ | $316$ | $128$ | $164$ | $61$ | $1$ |
| $6$ | $5$ | $30$ | $768$ | $324$ | $402$ | $99$ | $1$ |
| $8$ | $6$ | $48$ | $1,512$ | $656$ | $792$ | $143$ | $1$ |

Because the coordinate registers act in parallel for a separable objective, circuit depth depends only on $b$ (not $d$), whereas coupled Hessians ($q_{ij} x_i x_j$) add $O(d^2 b^2)$ cross-register `CP` gates.

### QDK surface-code physical resource estimate (2D Jordan gradient)

We estimate physical resources for the complete measured six-qubit 2D quadratic Jordan gradient circuit (`jordan-gradient.qasm`, $b=3$, centered grid, $h=0.02$) using QDK `qdk.qre` (v1.34.0) rotated surface-code and round-based factory models at $p \in \{10^{-3}, 10^{-4}\}$ ($100\text{ ns}$ gates, $500\text{ ns}$ measurements).

- **Compiled logical workload per trial:** $6$ logical qubits, depth $33$, $30$ `CX`, $40$ rotations (`38 RZ`, `2 RY`), $10$ `H`, and $6$ final measurements. QDK canonical lowering records $26$ `RZ`, $12$ `T`, and $6$ `MEAS_Z` operations.
- **Repetition and error budget:** A single query recovers the exact grid gradient $(1.0, -0.5)$ with probability $p_{\mathrm{hit}} = 0.993541$. Running $3$ serial majority-vote trials reduces the ideal sampling-failure probability to $1.25 \times 10^{-4} < 0.005$. Each trial receives a per-execution QDK PSSPC synthesis-model allowance of $10^{-6}$, and all $3$ trials share a physical-fault union-bound budget of $0.005$.

| Physical error rate | Pareto selection | Data code distance | Peak physical qubits | Per-trial runtime (ms) | All-trial serial runtime (ms) |
|---:|---|---:|---:|---:|---:|
| $10^{-3}$ | Fewest qubits | $23$ | $91,980$ | $5.152$ | $15.456$ |
| $10^{-3}$ | Shortest runtime | $9$ | $340,620$ | $2.016$ | $6.048$ |
| $10^{-4}$ | Fewest qubits | $13$ | $17,520$ | $2.912$ | $8.736$ |
| $10^{-4}$ | Shortest runtime | $5$ | $29,400$ | $1.120$ | $3.360$ |

**Explicit scope and exclusions:**
- *Included:* uniform grid superposition $H^{\otimes 6}$, explicit quadratic `RZ`/`CP` phase oracle, explicit inverse QFTs on both registers, all six final measurements, three serial majority-vote trials, rotated surface-code data patches, and round-based magic-state factories.
- *Excluded:* reversible fixed-point arithmetic circuits for a general black-box objective $f(x)$ (our oracle compiles the explicit quadratic directly into `RZ`/`CP` phases), fresh logical-zero reset timing/faults, classical median postprocessing and outer gradient-descent loops, and concrete Clifford+T synthesis sequence certification beyond QDK's PSSPC mean linear fit.

## Verification and formalization

The test suite (`tests/test_convex_optimization.py`, 18 test cases) checks:

- exact Frobenius agreement ($< 2 \times 10^{-14}$) between our explicit `SWAP`/`H`/`CP` inverse QFT and the analytic adjoint Fourier matrix for widths $b = 1, 2, 3, 4$;
- exact diagonal phase equality of the explicit `RZ`/`CP` phase oracle against $\exp\bigl(2\pi i f(x_0 + h\delta)/(2^b h \Delta g)\bigr)$ for both forward and centered grids;
- exact probability-$1$ single-query linear recovery, $O(h)$ forward-grid RMSE scaling, $O(h^2)$ peak-loss scaling, and centered-grid odd-order bias cancellation;
- exact diagonal phase agreement and clean ancilla uncomputation ($< 10^{-26}$ leakage) for the elementary `RZ`/`CP`/`CCX` cubic phase oracle ($b = 3, 4$), exact machine-precision cubic cancellation ($< 10^{-14}$) for the GAW $m = 2$ stencil, and exact $O(h) \to O(h^2) \to O(h^4)$ RMSE scaling on $\sin(x)$;
- zero opaque gates across the scalable $(d, b)$ generator and all GAW circuits;
- Frobenius agreement ($< 10^{-13}$) between our two-qubit TFD Gibbs circuit and `scipy.linalg.expm` across four test Hamiltonians and all $150$ MMWU iterations;
- independent SDP dual optimality, `scipy.optimize.linprog` strong duality for the companion zero-sum LP, monotonic MMWU duality-gap reduction, outer binary-search convergence to $\gamma^* = 0.1$, and QDK surface-code record validity;
- independent `scipy.optimize.linprog` verification and exact central-path tracking ($x^T s = 3\mu$, residuals $< 10^{-11}$) for both non-degenerate and primal-degenerate $3$-variable, $2$-constraint LPs, confirming the $> 3.4 \times 10^6\times$ $\kappa(N_{\mathrm{aug}}(\mu)) = \Theta(1/\mu)$ and $> 10^{14}\times$ degenerate $\kappa(M(\mu)) = \Theta(1/\mu^2)$ blowups.

No Lean or Coq formal proof is integrated for these Python circuit generators or their fault-tolerant lowering.

## Downloads, reproduction, and references

Reproduce all generated artifacts, figures, and tests from a source checkout:

```bash
python scripts/generate_convex_optimization.py
pytest tests/test_convex_optimization.py
```

- {download}`Executable notebook <../../notebooks/convex_optimization.ipynb>`
- [Decomposed measured Jordan gradient circuit (OpenQASM 3)](../../assets/generated/convex-optimization/jordan-gradient.qasm)
- [Logical scaling table ($d=1..8, b=2..6$, CSV)](../../assets/generated/convex-optimization/logical-scaling.csv)
- [QDK surface-code Pareto frontier (CSV)](../../assets/generated/convex-optimization/surface-code.csv)
- [Full QDK surface-code report (JSON)](../../assets/generated/convex-optimization/surface-code.json)
- [Generated numerical summary (JSON)](../../assets/generated/convex-optimization/summary.json)

```{bibliography}
```
