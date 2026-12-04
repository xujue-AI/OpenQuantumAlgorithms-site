---
title: "Differential equations and fluid dynamics"
description: "Finite-difference Poisson solvers, dissipative heat-equation time-marching, Carleman linearization for nonlinear ODEs, and explicit surface-code resources."
downloads:
  - file: ../../notebooks/differential_equations.ipynb
    title: "Executable notebook"
  - file: ../../assets/generated/openquantum-code.zip
    title: "Implementation and tests"
---

## Motivation and intuition

Partial and ordinary differential equations govern electrostatics, heat diffusion, acoustics, structural mechanics, and fluid flow. Discretizing a $d$-dimensional boundary-value or initial-value problem onto $N$ grid points per spatial axis produces a linear or nonlinear algebraic system of dimension $N^d$. Classical finite-difference, finite-element, and spectral solvers must store all $O(N^d)$ field values in memory, which becomes prohibitive in high dimensions or across multi-scale turbulent cascades.

Quantum differential-equation algorithms replace the dense state vector $u \in \mathbb{R}^{N^d}$ with an amplitude-encoded quantum state $\lvert u\rangle \propto \sum_j u_j \lvert j\rangle$ on $O(d \log N)$ qubits, and apply quantum linear-system or quantum simulation primitives to prepare $\lvert u(T)\rangle$ and estimate a few scalar physical observables such as drag, flux, or localized energy {cite:p}`de_hhl2009,de_berry2014,de_childs2021,de_dalzell2025`. Whether this compression translates into an end-to-end advantage depends critically on four bottlenecks: the condition number $\kappa$ of the discretized operator, the cost of loading boundary and source data, the dissipative norm decay of non-unitary dynamics, and the strength of nonlinearity in equations such as Navier–Stokes.

```{note}
Implementation scope

This chapter implements and verifies explicit elementary-gate circuits for five core mechanisms: (1) a 1D Dirichlet Poisson finite-difference solver using exact Pauli and shift-reflection block encodings plus a Neumann-series Pauli LCU inverse; (2) a preconditioned Laplacian condition-number audit comparing unpreconditioned, Jacobi, BPX hierarchical multilevel, and DST-I spectral preconditioning across 1D ($n = 2..8$) and 2D ($4\times 4..32\times 32$) grids; (3) a classical/quantum time-marching and norm-decay study of the 1D heat equation; (4) an explicit three-qubit unitary 1D acoustic wave Hamiltonian solver (Costa–Jordan–Ostrander 2019) using Pauli-gadget second-order Trotter–Suzuki $S_2$ evolution; and (5) Carleman linearization for the scalar nonlinear Bernoulli ODE $\dot{u} = -u + \alpha u^2$, including an explicit two-qubit ($K=3$ padded) quantum Backward Euler circuit. Every circuit avoids opaque matrix or state-preparation gates and is verified against independent SciPy references, accompanied by side-by-side QDK `qdk.qre` rotated surface-code physical estimates for both the $n=2$ Poisson solver and the three-qubit unitary Wave $S_2$ solver.
```

## Problem and input/output contract

We focus on three concrete differential-equation models that isolate the principal algorithmic trade-offs.

### 1. 1D Dirichlet Poisson boundary-value problem

Consider the elliptic PDE

$$-u''(x) = f(x), \qquad x \in (0, 1), \qquad u(0) = u(1) = 0.$$

Discretizing $(0, 1)$ on $N = 2^n$ interior grid points $x_j = (j+1)h$ with spacing $h = 1/(N+1)$ and second-order central differences yields the $N \times N$ symmetric positive-definite linear system $A_{\mathrm{FD}} u = h^2 f$, where

$$A_{\mathrm{FD}} = \mathrm{tridiag}(-1, 2, -1) = \begin{pmatrix} 2 & -1 & & 0 \\ -1 & 2 & \ddots & \\ & \ddots & \ddots & -1 \\ 0 & & -1 & 2 \end{pmatrix}.$$

Its exact Dirichlet sine-mode eigenvalues and condition number are

$$\lambda_k = 4 \sin^2\!\left(\frac{k\pi}{2(N+1)}\right) \quad (k = 1, \dots, N), \qquad \kappa(A_{\mathrm{FD}}) = \frac{\lambda_N}{\lambda_1} = \cot^2\!\left(\frac{\pi}{2(N+1)}\right) = \Theta(N^2).$$

The quantum solver takes an explicit circuit preparing the normalized source state $\lvert f\rangle = \sum_{j=0}^{N-1} f_j \lvert j\rangle / \|f\|_2$ and outputs a postselected state $\lvert u\rangle \propto A_{\mathrm{FD}}^{-1}\lvert f\rangle$, from which we estimate a single scalar observable $\langle u \lvert Z_0 \rvert u\rangle$ (where $q_0$ denotes the least-significant grid qubit in Qiskit's wire convention). The quantum circuit does not return all $N$ entries of $u$ or the overall norm $\|A_{\mathrm{FD}}^{-1} f\|_2$.

### 2. 1D heat equation vs. unitary 1D acoustic wave equation

For diffusion $\partial_t u = \nu \partial_{xx} u$ with $u(0,t)=u(1,t)=0$, the same spatial discretization gives the linear ODE system

$$\frac{du}{dt} = -L u, \qquad L = \frac{\nu}{h^2} A_{\mathrm{FD}} \succ 0, \qquad u(t) = e^{-L t} u(0).$$

Unlike unitary Schrödinger evolution, $e^{-Lt}$ contracts every eigenmode exponentially at rate $\lambda_k(L) \ge \lambda_1(L) \approx \nu \pi^2$.

By contrast, the 1D acoustic wave equation $\partial_{tt} \phi = c^2 \partial_{xx} \phi$ (setting $c = 1$ and unit grid spacing) discretizes via an $N \times N$ incidence (discrete gradient) matrix $B$ satisfying $B B^T = L$—for instance, $B = I - U_{+1}$ on a periodic ring of $N = 4$ nodes (yielding $B B^T = B^T B = \operatorname{circ}(2, -1, 0, -1)$) or an open Dirichlet–Neumann chain {cite:p}`de_costa2019`. Forming the $2N \times 2N$ Hermitian wave Hamiltonian

$$H_{\mathrm{wave}} = \begin{pmatrix} 0 & B \\ B^T & 0 \end{pmatrix} = X_{\mathrm{anc}} \otimes \frac{B + B^T}{2} + i Y_{\mathrm{anc}} \otimes \frac{B - B^T}{2}$$

satisfies $H_{\mathrm{wave}}^2 = \operatorname{diag}(B B^T, B^T B)$. Encoding velocity and spatial strain into the normalized quantum state $\lvert \psi(t) \rangle = \frac{1}{\sqrt{2 E_0}} \begin{pmatrix} \dot{\phi}(t) \\ -i B^T \phi(t) \end{pmatrix}$, Schrödinger evolution $\lvert \psi(t) \rangle = e^{-i H_{\mathrm{wave}} t} \lvert \psi(0) \rangle$ integrates $\ddot{\phi} = -B B^T \phi$ **strictly unitarily**, conserving both state norm $\|\psi(t)\|_2 \equiv 1$ ($g(T) = 1$) and discrete acoustic energy $E(t) = \frac{1}{2}\bigl(\|\dot{\phi}(t)\|_2^2 + \|B^T \phi(t)\|_2^2\bigr) = E_0$.

### 3. Scalar nonlinear Bernoulli ODE via Carleman linearization

To study nonlinear dynamics directly, consider the quadratic dissipative ODE

$$\frac{du}{dt} = -u + \alpha u^2, \qquad u(0) = u_0 > 0,$$

whose exact analytic solution is

$$u(t) = \frac{u_0 e^{-t}}{1 - \alpha u_0 (1 - e^{-t})}.$$

The dimensionless nonlinearity ratio $R = \lvert \alpha u_0 \rvert$ governs global stability: for $R < 1$, linear damping dominates and $u(t) \to 0$ smoothly for all $t \ge 0$; for $R > 1$, the solution blows up at the finite time $t_* = \ln\bigl(R/(R-1)\bigr)$.

## Fundamental algorithms and complexity

### Block encodings of the discrete Laplacian

To invert $A_{\mathrm{FD}}$ on a quantum computer without invoking an opaque sparse-matrix oracle, we construct an explicit block encoding $U_A$ satisfying $(\langle 0^a \rvert \otimes I) U_A (\lvert 0^a \rangle \otimes I) = A_{\mathrm{FD}} / \alpha$. Two complementary decompositions reveal why operator structure matters:

1. **Exact Pauli decomposition.** Writing the lower-shift operator $S = \sum_{j=0}^{2^n - 2} \lvert j+1\rangle\langle j\rvert$ in terms of binary carry transitions yields

   $$S = \sum_{k=0}^{n-1} I^{\otimes(n-1-k)} \otimes \left(\frac{X - iY}{2}\right) \otimes \left(\frac{X + iY}{2}\right)^{\otimes k}.$$

   Expanding $A_{\mathrm{FD}} = 2I - (S + S^\dagger)$ produces **exact** real Pauli words with an even number of $Y$ factors. For $n = 2$ ($N = 4$), using Qiskit's little-endian wire convention ($q_0$ is the least-significant bit, so `IX` acts with $X$ on the LSB; in MSB-first textbook indices $X_1$ acts on the LSB),

   $$A_{\mathrm{FD}} = 2I - I\otimes X - \frac{1}{2}(X\otimes X + Y\otimes Y) = 2I - X_{\mathrm{LSB}} - \frac{1}{2}(X_0 X_1 + Y_0 Y_1).$$

   For general $n$, this exact Pauli expansion has $1 + \sum_{k=0}^{n-1} 2^k = 2^n = N$ terms and $\ell_1$-norm $\alpha_{\mathrm{Pauli}} = n + 2$. Because the term count grows exponentially with $n$, direct Pauli LCU is transparent for tiny grids ($n=2$) but is not scalable to large $n$.

2. **Scalable shift-reflection LCU.** Let $U_{+1}\lvert j\rangle = \lvert (j+1) \bmod 2^n\rangle$ be the cyclic modular incrementer and let $R_{N-1} = I - 2\lvert 1\cdots 1\rangle\langle 1\cdots 1\rvert$ be the reflection about the boundary index $N-1$. Because $\frac{1}{2}(I + R_{N-1})$ projects out $\lvert N-1\rangle$, the non-cyclic Dirichlet shift satisfies $S = U_{+1} \frac{I + R_{N-1}}{2}$, giving the exact five-unitary decomposition

   $$A_{\mathrm{FD}} = 2I - \frac{1}{2} U_{+1} - \frac{1}{2} U_{+1} R_{N-1} - \frac{1}{2} U_{+1}^\dagger - \frac{1}{2} R_{N-1} U_{+1}^\dagger.$$

   Its $\ell_1$-normalization is **constant** ($\alpha = 4$) for every $n \ge 2$, its PREPARE circuit is simply $H^{\otimes 3}$ over three ancilla qubits, and its decomposed gate count grows only polynomially in $n$ (via an $n$-bit controlled incrementer and multi-controlled $Z$).

### Linear-system inversion and preconditioning

Given a block encoding of $A_{\mathrm{FD}} / \alpha$, optimal quantum linear-system algorithms based on QSVT or LCU polynomial approximations achieve query complexity $O(\alpha \kappa \log(1/\epsilon))$ to prepare $\lvert u\rangle$ within trace distance $\epsilon$ {cite:p}`de_cks2017,de_gilyen2019`. For the unpreconditioned 1D or $d$-dimensional finite-difference Laplacian, however, $\kappa(A_{\mathrm{FD}}) = \Theta(N^2) = \Theta(h^{-2})$ grows quadratically with the number of grid points per axis. Consequently, unpreconditioned QLS requires $\Omega(h^{-2})$ queries—wiping out an exponential speedup in 1D and even underperforming classical multigrid ($O(N^d)$) unless either the spatial dimension $d$ is high or an explicit quantum preconditioner reduces the effective condition number {cite:p}`de_clader2013,de_montanaro2016,de_childs2021`.

Three canonical preconditioners illustrate the sharp separation in spectral effectiveness:

1. **Jacobi diagonal preconditioning ($P_{\mathrm{Jac}} = \operatorname{diag}(A_{\mathrm{FD}})$):** Because the uniform-grid Dirichlet Laplacian has constant diagonal ($2I$ in 1D, $4I$ in 2D), diagonal rescaling leaves the condition number **unchanged**: $\kappa(P_{\mathrm{Jac}}^{-1} A_{\mathrm{FD}}) = \kappa(A_{\mathrm{FD}}) = \Theta(N^2)$.
2. **BPX hierarchical multilevel preconditioning {cite:p}`de_bpx1990`:** Combining coarse-to-fine piecewise-linear hat-function prolongations $R_\ell^T$ across grid levels $\ell = 1, \dots, n-1$ with Galerkin diagonal weights $D_\ell = \operatorname{diag}(R_\ell A_{\mathrm{FD}} R_\ell^T)$ and a fine-level smoother yields the additive multilevel operator
   $$P_{\mathrm{BPX}}^{-1} = D_{\mathrm{fine}}^{-1} + \sum_{\ell=1}^{n-1} R_\ell^T D_\ell^{-1} R_\ell.$$
   By the Bramble–Pasciak–Xu spectral equivalence theorem, $\kappa(P_{\mathrm{BPX}}^{-1} A_{\mathrm{FD}}) = O(1)$ independent of mesh spacing $h$ in any spatial dimension $d$, using purely local hierarchical bases that generalize to variable-coefficient elliptic operators.
3. **Discrete Sine Transform (DST-I) spectral preconditioning:** Because the Dirichlet sine basis $S_{jk} = \sqrt{\frac{2}{N+1}} \sin\!\bigl(\frac{\pi j k}{N+1}\bigr)$ diagonalizes $A_{\mathrm{FD}}$ (and $S \otimes S$ diagonalizes $A_{\mathrm{FD}}^{(2\mathrm{D})}$), inverting in the DST-I basis achieves exact $\kappa(P_{\mathrm{DST}}^{-1} A_{\mathrm{FD}}) = 1.0$, though it is restricted to separable constant-coefficient tensor domains.

For our explicit $n=2$ solver, the optimal Richardson scaling $B = \frac{1}{2} A_{\mathrm{FD}}$ places $\operatorname{spec}(C) = \operatorname{spec}(I - B) \subset [-\cos(\pi/5), \cos(\pi/5)]$ with spectral radius $\rho = \cos(\pi/5) \approx 0.8090$. The finite Neumann series

$$T_K(A_{\mathrm{FD}}) = \frac{1}{2} \sum_{m=0}^K \left(I - \frac{1}{2} A_{\mathrm{FD}}\right)^m \approx A_{\mathrm{FD}}^{-1}$$

converges geometrically as $O(\rho^{K+1})$. At $n=2$, every power of $C$ closes inside the six-element symmetric Pauli subspace $\{II, IX, XI, XX, YY, ZZ\}$, allowing exact rational aggregation without calling any numerical matrix inverse and direct compilation into a five-qubit PREPARE/SELECT/PREPARE$^\dagger$ circuit.

### Time-marching for linear ODEs and dissipative decay

To integrate $\dot{u} = A u + b$ over $[0, T]$, quantum ODE algorithms assemble a coupled history-state linear system across $M$ time steps—using high-order multistep/Taylor methods {cite:p}`de_berry2014,de_berry2017`, spectral Chebyshev collocation {cite:p}`de_childs2020`, or Schrödingerisation into a dilated Hamiltonian evolution {cite:p}`de_jin2023`. When $A$ is dissipative (all eigenvalues have strictly negative real part, as in the heat equation $A = -L$), the solution norm $\|u(t)\|$ decays with time. Extracting $\lvert u(T)\rangle$ from the history state requires postselecting on the final time register, whose success probability scales inversely with the squared decay factor

$$g(T) = \frac{\max_{t \in [0, T]} \|u(t)\|_2}{\|u(T)\|_2}.$$

When all modes decay exponentially at rate $\lambda_{\min} > 0$, $g(T)$ grows exponentially with $\lambda_{\min} T$, imposing an exponential amplitude-amplification or postselection overhead unless the dynamics preserve norm (as in the acoustic or electromagnetic wave equation {cite:p}`de_costa2019`) or are driven by a sustained source term.

### Carleman linearization for nonlinear ODEs

For a quadratic autonomous ODE $\dot{u} = F_1 u + F_2 u^{\otimes 2}$, Carleman linearization embeds the nonlinear dynamics into an infinite hierarchy of linear ODEs for tensor powers $y_k = u^{\otimes k}$ {cite:p}`de_liu2021,de_krovi2023`. For our scalar Bernoulli ODE $\dot{u} = -u + \alpha u^2$, differentiating $u^k$ gives

$$\frac{d}{dt}(u^k) = -k u^k + k \alpha u^{k+1}, \qquad k = 1, 2, \dots, K.$$

Truncating at order $K$ yields the upper-bidiagonal $K \times K$ linear ODE $\dot{y} = C_K y$ with $(C_K)_{k,k} = -k$ and $(C_K)_{k,k+1} = k\alpha$. Liu et al. proved that whenever the nonlinearity-to-dissipation ratio satisfies $R < 1$, the Carleman truncation error decays exponentially in $K$, allowing a quantum linear ODE solver to achieve complexity $\mathrm{poly}(\log N, T, \log(1/\epsilon))$ with truncation order $K = O(\log(1/\epsilon))$ {cite:p}`de_liu2021`. Conversely, when $R \ge 1$, the truncated matrix $C_K$ retains strictly negative eigenvalues $\{-1, \dots, -K\}$, so the Carleman approximation cannot represent finite-time blow-up or strongly nonlinear attractors and diverges from the true solution.

## Important variants and fluid-dynamics barriers

### Classical vs. quantum PDE discretization families

- **Quantum finite-element and spectral methods:** Higher-order spectral discretizations reduce the number of grid points required for precision $\epsilon$ from $\mathrm{poly}(1/\epsilon)$ to $\mathrm{polylog}(1/\epsilon)$, improving end-to-end scaling when solutions are analytic {cite:p}`de_montanaro2016,de_childs2021`.
- **Hamiltonian wave and Maxwell solvers:** Energy-conserving hyperbolic PDEs map directly to Hermitian Hamiltonian simulation $e^{-iHt}$ without postselection decay ($g(T) = 1$), making them structurally far better suited to quantum simulation than parabolic diffusive PDEs {cite:p}`de_costa2019,de_dalzell2025`.
- **Schrödingerisation:** Lifting a non-unitary linear PDE $\dot{u} = A u$ into one extra auxiliary variable converts the evolution into a unitary Schrödinger equation, though measuring the final physical slice still pays the same norm-decay factor $g(T)$ {cite:p}`de_jin2023`.

### Fluid dynamics: Navier–Stokes, Lattice Boltzmann, and the Reynolds-number barrier

Applying Carleman linearization to computational fluid dynamics—either directly to the incompressible Navier–Stokes equations or via the weakly nonlinear Lattice Boltzmann Method (LBM) {cite:p}`de_succi2023,de_sanavio2024`—exposes a fundamental physical barrier governed by the Reynolds number $\mathrm{Re} = U L / \nu$:

1. **Nonlinearity threshold ($R \propto \mathrm{Re}$):** In Navier–Stokes, the ratio of the quadratic convective term $(u \cdot \nabla) u$ to viscous dissipation $\nu \nabla^2 u$ scales directly with the Reynolds number. Carleman convergence guarantees of the form $R < 1$ correspond to laminar or creeping flows ($\mathrm{Re} \lesssim O(1)$–$O(10)$). In turbulent regimes ($\mathrm{Re} \sim 10^4$–$10^7$), quadratic energy cascades drive $R \gg 1$, causing Carleman truncation errors to explode unless $K$ grows prohibitively large.
2. **Tensor-dimension and conditioning growth:** For a $d$-dimensional flow discretized on $M$ spatial variables, order-$K$ Carleman embedding raises the linear-system dimension to $O(M^K)$—which requires $O(K \log M)$ qubits, manageable in qubit count only if $K$ stays small, while the block-encoding norm and condition number grow rapidly with both $K$ and $\mathrm{Re}$ {cite:p}`de_liu2021,de_krovi2023`.
3. **Lattice Boltzmann streaming and collision:** In LBM, advection is exact linear streaming on a regular lattice and nonlinearity enters solely through a local quadratic collision operator {cite:p}`de_sanavio2024`. This locality simplifies Carleman block encodings at moderate Reynolds numbers, yet the same $R < 1$ convergence envelope, dissipative norm decay over long integration times, and readout of macroscopic velocity fields prevent general-purpose quantum CFD speedups in high-$\mathrm{Re}$ turbulence {cite:p}`de_succi2023`.

## Small explicit circuits and independent classical checks

### 1D Dirichlet Poisson ($n = 2$, $N = 4$)

For $n = 2$, `build_poisson_pauli_block_encoding(2)` implements $A_{\mathrm{FD}} / 4$ on four qubits (two data qubits, two index ancillas) using explicit `RY`, `X`, `H`, `S`, `Sdg`, `P`, and `MCX` gates. The top-left $4\times 4$ block matches $A_{\mathrm{FD}} / 4$ to machine precision ($< 10^{-13}$).

![1D Dirichlet Poisson n=2 explicit Pauli PREPARE/SELECT block encoding](../../assets/generated/differential-equations/poisson-circuit.svg)

To solve $A_{\mathrm{FD}} u = f$, we prepare the asymmetric normalized source state $\lvert f\rangle = \bigl(R_y(1.10)\lvert 0\rangle\bigr) \otimes \bigl(R_y(0.65)\lvert 0\rangle\bigr)$ (which mixes all four Dirichlet sine modes) and apply the five-qubit Neumann-series Pauli LCU circuit (`degree = 36`, six aggregated Pauli terms). Postselecting the three index ancillas on $\lvert 000\rangle$ yields the normalized solution $\lvert u\rangle$ with acceptance probability $p_{\mathrm{acc}} = 0.525146$:

| Metric | Classical (`scipy.linalg.solve`) | Quantum Neumann-LCU ($K=36$) | Absolute difference |
|---|---:|---:|---:|
| Normalized $u(0.2)$ | $0.478918$ | $0.478965$ | $4.69 \times 10^{-5}$ |
| Normalized $u(0.4)$ | $0.586216$ | $0.586196$ | $1.94 \times 10^{-5}$ |
| Normalized $u(0.6)$ | $0.568296$ | $0.568292$ | $3.95 \times 10^{-6}$ |
| Normalized $u(0.8)$ | $0.322534$ | $0.322506$ | $2.74 \times 10^{-5}$ |
| Observable $\langle u \lvert Z_0 \rvert u \rangle$ | $0.104647$ | $0.104727$ | $8.09 \times 10^{-5}$ |
| Pure-state trace distance | $0$ | $5.78 \times 10^{-5}$ | $5.78 \times 10^{-5}$ |

![1D Poisson normalized solution comparison and n=2..8 scaling](../../assets/generated/differential-equations/poisson-solution-and-scaling.svg)

### 1D heat equation vs. unitary 1D acoustic wave Hamiltonian solver

For the dissipative 1D heat equation ($n = 3$, $N = 8$ interior points, diffusivity $\nu = 0.05$, $40$ time steps up to $T = 0.4$, $\Delta t = 0.01$, CFL ratio $\Delta t / \Delta t_{\max} = 0.0786$), Crank–Nicolson achieves $L_2$ error $2.26 \times 10^{-5}$ against `expm(-L T) u0`, roughly $150\times$ more accurate than Forward Euler ($3.39 \times 10^{-3}$) and Backward Euler ($3.32 \times 10^{-3}$). Even over this short horizon, dissipative smoothing shrinks the Euclidean norm to $\|u(T)\|/\|u(0)\| = 0.7126$, producing decay factor $g(T) = 1.4033$ and a history-state final-slice probability of just $1.80\%$ across $41$ time slices. Extending $T$ increases $g(T)$ exponentially at rate $\lambda_{\min}(L) = 0.4885$.

In direct contrast, our explicit three-qubit unitary 1D acoustic wave solver (`build_wave_s2_circuit`) discretizes $\partial_{tt}\phi = \partial_{xx}\phi$ on $N = 4$ periodic nodes with $B = I - U_{+1}$ ($H_{\mathrm{wave}}^2 = \operatorname{diag}(B B^T, B^T B)$ to $0.0$ residual) and decomposes $H_{\mathrm{wave}}$ into **five exact dyadic Pauli strings** (zero reconstruction residual; $q_2$ is the ancilla MSB distinguishing velocity $\dot{\phi}$ from strain $-i B^T \phi$):

$$H_{\mathrm{wave}} = X I I - \frac{1}{2} X I X - \frac{1}{2} X X X - \frac{1}{2} Y I Y + \frac{1}{2} Y X Y.$$

Starting from a localized velocity wave packet at node $1$ ($\dot{\phi}(0) = (0, 1, 0, 0)^T$, $\phi(0) = 0$, initial acoustic energy $E_0 = 0.5$, prepared by a single `X(0)` gate), independent second-order ODE integration (`scipy.integrate.solve_ivp`, DOP853) matches `expm(-i H_wave t)` to $4.27 \times 10^{-13}$ over $t \in [0, 1.5]$. Evolving to $T = 1.5$ with explicit elementary-gate Pauli-gadget second-order Trotter–Suzuki $S_2$ circuits (`H`, `S`, `Sdg`, `CX`, `RZ` only) yields exact unitary norm conservation ($\|\psi(T)\|_2 = 1.000000000000$, $g(T) = 1.0$), exact acoustic energy conservation ($E(T) = E_{\mathrm{kin}}(T) + E_{\mathrm{pot}}(T) = 0.500000000000$ to $< 6 \times 10^{-14}$), and clean $O(1/r^2)$ convergence across $r \in \{2, 4, 8, 16\}$ (error drops by $4.34\times$, $4.09\times$, $4.02\times$ per doubling of $r$):

| Trotter steps $r$ | $\lVert \psi_{S_2}(T) - e^{-i H_{\mathrm{wave}} T}\psi(0)\rVert_2$ | State fidelity | $\langle Z_2 \rangle$ abs. error | State norm $\lVert \psi_{S_2}\rVert_2$ | Energy drift $\lvert E(T) - E_0\rvert$ | Decomposed gates (`CX` / `RZ`) | Depth |
|---:|---:|---:|---:|---:|---:|---:|---:|
| $2$ | $1.228 \times 10^{-1}$ | $0.984967$ | $9.15 \times 10^{-2}$ | $1.000000000000$ | $5.94 \times 10^{-15}$ | $71$ ($40$ / $17$) | $63$ |
| $4$ | $2.832 \times 10^{-2}$ | $0.999198$ | $2.24 \times 10^{-2}$ | $1.000000000000$ | $1.30 \times 10^{-14}$ | $135$ ($80$ / $33$) | $123$ |
| $8$ | $6.931 \times 10^{-3}$ | $0.999952$ | $5.56 \times 10^{-3}$ | $1.000000000000$ | $2.55 \times 10^{-14}$ | $263$ ($160$ / $65$) | $243$ |
| $16$ | $1.724 \times 10^{-3}$ | $0.999997$ | $1.39 \times 10^{-3}$ | $1.000000000000$ | $5.40 \times 10^{-14}$ | $519$ ($320$ / $129$) | $483$ |

Measuring $Z_2$ on the ancilla qubit directly estimates the kinetic-to-potential energy imbalance $\langle \psi(T) \lvert Z_2 \rvert \psi(T) \rangle = 2\bigl(E_{\mathrm{kin}}(T) - E_{\mathrm{pot}}(T)\bigr)$ (exact value $0.263712$; $S_2$ at $r = 8$ gives $0.258154$, error $5.56 \times 10^{-3}$).

![Unitary 1D acoustic wave conservation and S2 convergence vs dissipative heat decay and preconditioned Poisson scaling](../../assets/generated/differential-equations/wave-and-preconditioning.svg)

### Carleman linearization and two-qubit quantum Backward Euler step

For $\dot{u} = -u + \alpha u^2$ with $u_0 = 1$ over $t \in [0, 1]$, independent `scipy.integrate.solve_ivp` (DOP853) integration matches the exact Bernoulli formula to $< 2 \times 10^{-10}$ across all four regimes $R \in \{0.2, 0.5, 0.9, 1.5\}$. At $t = 1.0$, the Carleman truncation error $\lvert y_1(1.0) - u(1.0)\rvert$ demonstrates the sharp threshold at $R = 1$:

| Regime $R = \lvert \alpha u_0 \rvert$ | Blow-up time $t_*$ | Error ($K=2$) | Error ($K=3$) | Error ($K=4$) | Error ($K=6$) | Error ($K=8$) |
|---|---:|---:|---:|---:|---:|---:|
| $R = 0.2$ | none | $6.73 \times 10^{-3}$ | $8.51 \times 10^{-4}$ | $1.08 \times 10^{-4}$ | $1.72 \times 10^{-6}$ | $2.75 \times 10^{-8}$ |
| $R = 0.5$ | none | $5.37 \times 10^{-2}$ | $1.70 \times 10^{-2}$ | $5.37 \times 10^{-3}$ | $5.36 \times 10^{-4}$ | $5.36 \times 10^{-5}$ |
| $R = 0.9$ | none | $2.76 \times 10^{-1}$ | $1.57 \times 10^{-1}$ | $8.94 \times 10^{-2}$ | $2.89 \times 10^{-2}$ | $9.36 \times 10^{-3}$ |
| $R = 1.5$ | $\ln 3 \approx 1.099$ | $6.38$ | $6.05$ | $5.74$ | $5.16$ | $4.64$ |

For $K = 3$ padded to four dimensions ($C_{\mathrm{pad}} = C_3 \oplus (-1)$) at $R = 0.5$ and step $h = 0.1$, we construct an explicit six-qubit (two data qubits plus four LCU ancillas) non-Hermitian Neumann-series LCU circuit solving one implicit Backward Euler step $(I - h C_{\mathrm{pad}}) y_{m+1} = y_m$ from an explicit binary-tree `RY` state preparation of $\lvert y_m\rangle$. Across a $10$-step rollout to $t = 1.0$, the decomposed quantum circuit ($2,349$ logical gates, $1,014$ `CX` gates) matches classical `scipy.linalg.solve` to trace distance $< 10^{-15}$ (max scalar difference $1.55 \times 10^{-15}$, dummy-mode leakage $1.31 \times 10^{-16}$) with mean per-step postselection probability $0.7375$.

![Carleman trajectories and truncation convergence across nonlinearity ratio R](../../assets/generated/differential-equations/carleman-convergence.svg)

## Size scaling and fault-tolerant surface-code resource analysis

### Logical scaling for 1D Poisson ($n = 2..8$)

The table below reports exact conditioning, exact Pauli term counts, and actual decomposed gate counts for our scalable shift-reflection LCU block encoding of $A_{\mathrm{FD}} / 4$ (constant $\alpha = 4$, logical width $n + 3$):

| System qubits $n$ | Grid points $N$ | $\kappa(A_{\mathrm{FD}})$ | Pauli terms ($2^n$) | Shift-LCU width | Total gates | `CX` gates | `T`/`Tdg` | Continuous rotations | Depth |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| $2$ | $4$ | $9.47$ | $4$ | $5$ | $270$ | $112$ | $45$ | $90$ | $216$ |
| $3$ | $8$ | $32.16$ | $8$ | $6$ | $578$ | $244$ | $61$ | $218$ | $372$ |
| $4$ | $16$ | $116.46$ | $16$ | $7$ | $983$ | $408$ | $149$ | $337$ | $599$ |
| $5$ | $32$ | $440.69$ | $32$ | $8$ | $1,403$ | $584$ | $235$ | $453$ | $828$ |
| $6$ | $64$ | $1,711.66$ | $64$ | $9$ | $1,899$ | $792$ | $339$ | $585$ | $1,106$ |
| $7$ | $128$ | $6,743.68$ | $128$ | $10$ | $2,600$ | $1,076$ | $499$ | $784$ | $1,414$ |
| $8$ | $256$ | $26,767.98$ | $256$ | $11$ | $3,276$ | $1,356$ | $645$ | $964$ | $1,747$ |

Even though the shift-reflection block-encoding gate count scales gently ($3,276$ gates at $N = 256$), the condition number $\kappa(A_{\mathrm{FD}})$ already exceeds $2.67 \times 10^4$ at $n = 8$, illustrating why preconditioning is essential for any large-grid elliptic PDE solver.

### Preconditioned Laplacian condition-number audit (1D and 2D Dirichlet Poisson)

Comparing unpreconditioned $\kappa(A_{\mathrm{FD}})$, Jacobi diagonal $\kappa(D^{-1} A_{\mathrm{FD}})$, BPX hierarchical multilevel $\kappa(P_{\mathrm{BPX}}^{-1} A_{\mathrm{FD}})$, and DST-I spectral $\kappa(P_{\mathrm{DST}}^{-1} A_{\mathrm{FD}})$ confirms quantitatively why multilevel preconditioning is decisive:

| Dimension & grid | DOF | Unpreconditioned $\kappa(A_{\mathrm{FD}})$ | Jacobi $\kappa(D^{-1}A_{\mathrm{FD}})$ | BPX multilevel $\kappa(P_{\mathrm{BPX}}^{-1}A_{\mathrm{FD}})$ | DST-I spectral $\kappa(P_{\mathrm{DST}}^{-1}A_{\mathrm{FD}})$ | BPX reduction |
|---|---:|---:|---:|---:|---:|---:|
| 1D, $n = 2$ ($N = 4$) | $4$ | $9.47$ | $9.47$ | $2.62$ | $1.0000$ | $3.6\times$ |
| 1D, $n = 4$ ($N = 16$) | $16$ | $116.46$ | $116.46$ | $3.55$ | $1.0000$ | $32.8\times$ |
| 1D, $n = 6$ ($N = 64$) | $64$ | $1,711.66$ | $1,711.66$ | $4.29$ | $1.0000$ | $398.8\times$ |
| 1D, $n = 8$ ($N = 256$) | $256$ | $26,767.98$ | $26,767.98$ | $4.87$ | $1.0000$ | $5,492.9\times$ |
| 2D, $4 \times 4$ ($4$ qubits) | $16$ | $9.47$ | $9.47$ | $4.10$ | $1.0000$ | $2.3\times$ |
| 2D, $8 \times 8$ ($6$ qubits) | $64$ | $32.16$ | $32.16$ | $4.38$ | $1.0000$ | $7.3\times$ |
| 2D, $16 \times 16$ ($8$ qubits) | $256$ | $116.46$ | $116.46$ | $5.42$ | $1.0000$ | $21.5\times$ |
| 2D, $32 \times 32$ ($10$ qubits) | $1,024$ | $440.69$ | $440.69$ | $6.04$ | $1.0000$ | $72.9\times$ |

Diagonal Jacobi scaling yields zero improvement ($1.00\times$) because the uniform-grid Laplacian diagonal is constant. By contrast, BPX hierarchical preconditioning holds $\kappa = O(1)$ across every refinement—cutting the 1D $n=8$ condition number by **$5,493\times$** (from $26,768$ down to $4.87$) and the 2D $32\times 32$ condition number by **$72.9\times$** (from $440.69$ down to $6.04$).

### QDK surface-code physical resource estimates: Poisson QLS vs. Unitary Wave $S_2$

We estimate physical resources using the local Microsoft QDK `qdk.qre` (v1.34.0) rotated surface-code and round-based magic-state factory models at illustrative physical error rates $p \in \{10^{-3}, 10^{-4}\}$ ($100\text{ ns}$ gates, $500\text{ ns}$ measurements) for **both** our postselected five-qubit $n = 2$ Poisson Neumann-LCU solver (`poisson-n2.qasm`) and our strictly unitary three-qubit 1D acoustic wave $S_2$ solver (`wave-s2-n3.qasm`, $r = 8$, $T = 1.5$), under the **identical** single-observable Hoeffding budget ($\epsilon_S = 0.03$, $\delta_S = 0.005 \implies M = 13,315$ accepted samples, per-trial PSSPC synthesis allowance $10^{-6}$, whole-run physical-fault union bound $0.005$):

- **Poisson Neumann-LCU ($n = 2$, 5 logical qubits):** Depth $306$, $170$ `CX`, $178$ single-qubit rotations (`125 RZ`, `46 RY`, `7 RX`), $13$ `X`, $5$ measurements; QDK canonical lowering records $164$ `RZ`, $5$ `T`, and $5$ `MEAS_Z`. Because LCU postselection succeeds with probability $p_{\mathrm{acc}} = 0.525146$, meeting the separate no-acceptance budget $\delta_A = 0.005$ across all $M$ slots requires a retry cap of $20$ attempts/slot, or **$266,300$ serial executions**.
- **Unitary 1D Wave $S_2$ ($N = 4$, $r = 8$, 3 logical qubits):** Depth $244$, $160$ `CX`, $98$ single-qubit rotations (`65 RZ`, `32 RX`, `1 RY`), $5$ `H`, $3$ measurements; QDK canonical lowering records $65$ `RZ` and $3$ `MEAS_Z`. Because the wave evolution is **strictly unitary** ($g(T) = 1.0$, $p_{\mathrm{acc}} = 1.0$), **zero postselection retries** are needed—requiring only **$13,315$ serial executions** ($20\times$ fewer shots!).

| Benchmark circuit | Physical error rate | Pareto selection | Data code distance | Peak physical qubits | Per-trial runtime (ms) | All-trial serial runtime (s) |
|---|---:|---|---:|---:|---:|---:|
| Poisson QLS ($5$q, $266{,}300$ runs) | $10^{-3}$ | Fewest qubits | $25$ | $882,682$ | $72.85$ | $19,399.96$ |
| Poisson QLS ($5$q, $266{,}300$ runs) | $10^{-3}$ | Shortest runtime | $21$ | $1,206,498$ | $61.19$ | $16,295.96$ |
| Wave $S_2$ ($3$q, $13{,}315$ runs) | $10^{-3}$ | Fewest qubits | $25$ | $549,228$ | $32.58$ | $433.74$ |
| Wave $S_2$ ($3$q, $13{,}315$ runs) | $10^{-3}$ | Shortest runtime | $19$ | $720,790$ | $24.76$ | $329.64$ |
| Poisson QLS ($5$q, $266{,}300$ runs) | $10^{-4}$ | Fewest qubits | $23$ | $111,366$ | $67.02$ | $17,847.96$ |
| Poisson QLS ($5$q, $266{,}300$ runs) | $10^{-4}$ | Shortest runtime | $11$ | $199,278$ | $32.05$ | $8,535.98$ |
| Wave $S_2$ ($3$q, $13{,}315$ runs) | $10^{-4}$ | Fewest qubits | $19$ | $27,972$ | $24.76$ | $329.64$ |
| Wave $S_2$ ($3$q, $13{,}315$ runs) | $10^{-4}$ | Shortest runtime | $9$ | $43,792$ | $11.73$ | $156.15$ |

At $p = 10^{-4}$, eliminating postselection decay ($g(T) = 1$) and using a compact unitary Pauli-gadget Hamiltonian cuts the fault-tolerant footprint by **$4.0\times$–$4.6\times$ in physical qubits** ($27,972$ vs. $111,366$ fewest-qubit design) and **$54\times$–$55\times$ in total serial runtime** ($329.6\text{ s}$ vs. $17,848\text{ s}$)—quantitatively underscoring Dalzell et al.'s conclusion that unitary hyperbolic wave PDEs enjoy a structural fault-tolerant advantage over postselected elliptic or dissipative PDE solvers {cite:p}`de_costa2019,de_dalzell2025`.

**Explicit scope and exclusions:**
- *Included:* explicit initial-state preparations (`RY` RHS $\lvert f\rangle$ for Poisson; localized velocity pulse `X(0)` for Wave), complete Neumann-LCU or $r=8$ Pauli-gadget $S_2$ evolution gates, final $Z$-basis measurements on all logical qubits, all capped serial trials ($266,300$ for Poisson including rejected postselection runs; $13,315$ for unitary Wave), rotated surface-code data patches, and round-based magic-state factories.
- *Excluded:* fresh logical-zero reset/initialization timing and faults between serial trials, classical Pauli aggregation and angle preprocessing, concrete Clifford+T rotation synthesis certificates (QDK PSSPC uses a mean linear fit for random angles rather than a per-angle synthesis sequence), classical readout postprocessing, control latency, routing, and decoder hardware beyond the QDK model.

## Multi-dimensional nonlinear fluid benchmark: 2D viscous Burgers

Extending the 1D scalar Bernoulli ODE to coupled multi-dimensional fluid dynamics, `src/openquantum/fluid_pde_2d.py` discretizes the **2D viscous Burgers PDE** $\partial_t u + \alpha(u \partial_x u + u \partial_y u) = \nu (\partial_{xx} u + \partial_{yy} u)$ on $(0,1)^2$ (homogeneous Dirichlet boundaries) into an exact quadratic vector ODE $\dot{\mathbf{u}} = F_1 \mathbf{u} + F_2(\mathbf{u}\otimes\mathbf{u})$ with $d = N_x N_y$ coupled grid variables and Liu nonlinearity number $R = \lVert F_2\rVert_2 \lVert\mathbf{u}_0\rVert_2 / \lambda_{\min}(-F_1)$:

- **2D Carleman convergence vs. independent SciPy RK45 ($2\times 2$ grid, $d=4$, $K=1,2,3 \implies D=4,20,84$):**
  - Weakly nonlinear ($\alpha = 1.0, R = 0.100$): relative $L_2$ error drops geometrically from $1.09\times 10^{-2}$ ($K=1$) $\to 1.46\times 10^{-4}$ ($K=2$) $\to 1.25\times 10^{-6}$ ($K=3$)—an **$8{,}760\times$ improvement** over linear diffusion.
  - Moderate nonlinearity ($\alpha = 5.0, R = 0.500$): $5.39\times 10^{-2} \to 3.63\times 10^{-3} \to 1.56\times 10^{-4}$ ($346\times$ reduction).
  - Strongly nonlinear ($\alpha = 15.0, R = 1.500$): convergence degrades sharply ($1.57\times 10^{-1} \to 3.23\times 10^{-2} \to 4.23\times 10^{-3}$). The errors still decrease here as $K$ increases; this finite test illustrates the effect of leaving the $R < 1$ regime and does not establish a sharp cutoff {cite:p}`de_liu2021`.
- **Symmetry-compressed multi-grid scaling ($K=2$, dimension $d + d(d+1)/2$ vs. $d + d^2$):** Across $2\times 2$ ($d=4 \to 14$ states, 4 qubits), $3\times 3$ ($d=9 \to 54$ states, 6 qubits), and $4\times 4$ ($d=16 \to 152$ states, 8 qubits), symmetric $K=2$ Carleman beats linear $K=1$ by **$115\times$–$141\times$** while keeping Backward-Euler condition numbers modest ($\kappa = 1.71, 2.55, 3.65$).
- **5-qubit elementary-gate SVD block-encoding Backward-Euler circuit ($2\times 2$ grid):** Prepares the normalized 14-state (padded to 16) initial fluid Carleman vector $\lvert y_0\rangle$ on 4 system qubits via elementary `RY+CX` tree, then applies an exact 1-ancilla SVD block encoding of $P = (I - \Delta t C_{\mathrm{sym}})^{-1}$ using multiplexed `RZ` phase encoding (`220 CX`, `638` rotations, depth `589`, zero opaque gates). Exact 5-qubit statevector simulation matches dense Backward-Euler to **$1.76 \times 10^{-14}$** with postselection probability **$0.6939$** (analytic $0.6939$, diff $5.5\times 10^{-15}$). This is a classically compiled one-step block encoding, without a scalable quantum linear solver or physical estimate.

[Benchmark data (JSON)](../../assets/generated/frontiers-2026/fluid-2d-burgers.json)

![2D Viscous Burgers Carleman linearization error convergence across orders K=1,2,3 and Reynolds regimes](../../assets/generated/frontiers-2026/burgers-2d-carleman.svg)

## Verification and formalization

The test suite (`tests/test_differential_equations.py`, 24 test cases) verifies:

- exact matrix equality between `poisson_pauli_terms(n)` and $\mathrm{tridiag}(-1, 2, -1)$ for $n = 2, 3, 4, 5$, including exact $\ell_1$-norm $n + 2$ and term count $2^n$;
- exact agreement between $\cot^2(\pi/(2(N+1)))$ and numerical eigenvalues for $n = 2..8$;
- exact block-encoding top-left matrix equality for both the Pauli LCU ($n=2$) and shift-reflection LCU ($n=2, 3, 4$) with zero opaque gates;
- agreement of the $n=2$ Poisson Neumann-LCU statevector and $\langle u \lvert Z_0 \rvert u\rangle$ with `scipy.linalg.solve`;
- unpreconditioned, Jacobi, BPX hierarchical multilevel ($O(1)$ bound: $4.87$ at 1D $n=8$ and $6.04$ at 2D $32\times 32$), and DST-I spectral ($\kappa = 1.0$) condition numbers across 1D and 2D Dirichlet grids;
- exact $H_{\mathrm{wave}}^2 = \operatorname{diag}(B B^T, B^T B)$ and zero-residual rational Pauli decomposition for both periodic and open 1D wave chains, independent `scipy.integrate.solve_ivp` vs. `expm` agreement ($< 10^{-11}$), exact unitary norm/energy conservation ($g(T) = 1.0$), and $O(1/r^2)$ convergence of the elementary-gate $S_2$ circuit across $r \in \{2, 4, 8, 16\}$;
- heat-equation time-marching order of accuracy (Crank–Nicolson vs. Forward/Backward Euler) and dissipative decay metrics;
- exact Bernoulli analytic derivative, finite blow-up time $t_* = \ln 3$ at $R = 1.5$, exponential Carleman convergence for $R < 1$ vs. divergence for $R > 1$, and one-step $K=3$ quantum Backward Euler agreement with classical `scipy.linalg.solve`;
- schema, budget, and feasibility validation of both QDK `qdk.qre` surface-code estimates (Poisson QLS and Wave $S_2$).

**Integrated Lean 4 analytic proofs (`OpenQuantumAnalytic.CarlemanODE`):** Complementing the 24 numerical tests above, our Phase 2 Mathlib4 package (`formal-analytic/OpenQuantumAnalytic/CarlemanODE.lean`, pinned `v4.36.0`, zero `sorry`, zero custom axioms) mechanically proves:

- The exact Bernoulli ODE solution, global decay for $R = |\alpha u_0| < 1$, and exact finite-time blowup at $t_* = \ln(R/(R-1))$ for $\alpha u_0 > 1$ (`bernoulliSol_hasDerivAt`, `bernoulliSol_decay_bound`, `bernoulliSol_tendsto_zero`, `bernoulliSol_blowup_time`),
- The exact closed-form order-$K$ Carleman ODE solution (`carlemanY_hasDerivAt_top`, `carlemanY_hasDerivAt_step`), Liu et al.'s exponential convergence bound $|u(t) - y_1^{(K)}(t)| \le \frac{u_0}{1 - R} R^K$ (`carleman_exponential_convergence`), and the explicit sufficient truncation order $K$ (`carleman_order_sufficient`),
- The exact 1D Dirichlet Poisson eigenvectors and eigenvalues $\lambda_k = 4\sin^2(\frac{k\pi}{2(N+1)})$, exact condition number $\kappa(A_{\mathrm{FD}}) = \cot^2(\frac{\pi}{2(N+1)})$ (`dirichletLaplacian_mulVec_mode`, `dirichletLaplacian_cond_number`), and Hermitian wave-Hamiltonian squaring $H_{\mathrm{wave}}^2 = \operatorname{diag}(BB^\dagger, B^\dagger B)$ (`waveHamiltonian_isHermitian`, `waveHamiltonian_sq`; see [Phase 2 verification receipt](../../assets/generated/formal-analytic/verification.json)).

*Scope boundary:* Qiskit circuit lowering, BPX numerical preconditioning sweeps, and QDK `qdk.qre` surface-code projections remain verified by Python unit tests rather than Lean.

## Downloads, reproduction, and references

Reproduce all artifacts, figures, and tests from a source checkout:

```bash
python scripts/generate_differential_equations.py
pytest tests/test_differential_equations.py
```

- {download}`Executable notebook <../../notebooks/differential_equations.ipynb>`
- [Decomposed measured Poisson circuit (OpenQASM 3)](../../assets/generated/differential-equations/poisson-n2.qasm)
- [Decomposed measured 3-qubit Wave S2 circuit (OpenQASM 3)](../../assets/generated/differential-equations/wave-s2-n3.qasm)
- [Logical scaling table ($n = 2..8$, CSV)](../../assets/generated/differential-equations/logical-scaling.csv)
- [QDK surface-code Pareto frontier (Poisson & Wave, CSV)](../../assets/generated/differential-equations/surface-code.csv)
- [Full QDK surface-code report (Poisson & Wave, JSON)](../../assets/generated/differential-equations/surface-code.json)
- [Generated numerical summary (JSON)](../../assets/generated/differential-equations/summary.json)

```{bibliography}
```
