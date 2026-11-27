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

This chapter implements and verifies explicit elementary-gate circuits for three core mechanisms: (1) a 1D Dirichlet Poisson finite-difference solver using exact Pauli and shift-reflection block encodings plus a Neumann-series Pauli LCU inverse; (2) a classical/quantum time-marching and norm-decay study of the 1D heat equation; and (3) Carleman linearization for the scalar nonlinear Bernoulli ODE $\dot{u} = -u + \alpha u^2$, including an explicit two-qubit ($K=3$ padded) quantum Backward Euler circuit. Every circuit avoids opaque matrix or state-preparation gates and is verified against independent SciPy references, accompanied by a QDK `qdk.qre` rotated surface-code physical estimate for the $n=2$ Poisson solver.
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

### 2. 1D heat equation and dissipative time-marching

For diffusion $\partial_t u = \nu \partial_{xx} u$ with $u(0,t)=u(1,t)=0$, the same spatial discretization gives the linear ODE system

$$\frac{du}{dt} = -L u, \qquad L = \frac{\nu}{h^2} A_{\mathrm{FD}} \succ 0, \qquad u(t) = e^{-L t} u(0).$$

Unlike unitary Schrödinger evolution, $e^{-Lt}$ contracts every eigenmode exponentially at rate $\lambda_k(L) \ge \lambda_1(L) \approx \nu \pi^2$.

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

Given a block encoding of $A_{\mathrm{FD}} / \alpha$, optimal quantum linear-system algorithms based on QSVT or LCU polynomial approximations achieve query complexity $O(\alpha \kappa \log(1/\epsilon))$ to prepare $\lvert u\rangle$ within trace distance $\epsilon$ {cite:p}`de_cks2017,de_gilyen2019`. For the unpreconditioned 1D or $d$-dimensional finite-difference Laplacian, however, $\kappa(A_{\mathrm{FD}}) = \Theta(N^2) = \Theta(h^{-2})$ grows quadratically with the number of grid points per axis. Consequently, unpreconditioned QLS requires $\Omega(h^{-2})$ queries—wiping out an exponential speedup in 1D and even underperforming classical multigrid ($O(N^d)$) unless either the spatial dimension $d$ is high or an explicit quantum preconditioner (such as BPX/multigrid or spectral preconditioning) reduces the effective condition number {cite:p}`de_clader2013,de_montanaro2016,de_childs2021`.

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

### 1D heat equation time-marching check

For $n = 3$ ($N = 8$ interior points), diffusivity $\nu = 0.05$, and $40$ time steps up to $T = 0.4$ ($\Delta t = 0.01$, CFL ratio $\Delta t / \Delta t_{\max} = 0.0786$), Crank–Nicolson achieves $L_2$ error $2.26 \times 10^{-5}$ against the exact matrix exponential `expm(-L T) u0`, roughly $150\times$ more accurate than Forward Euler ($3.39 \times 10^{-3}$) and Backward Euler ($3.32 \times 10^{-3}$). Even over this short horizon, dissipative smoothing shrinks the Euclidean norm to $\|u(T)\|/\|u(0)\| = 0.7126$, producing decay factor $g(T) = 1.4033$ and a history-state final-slice probability of just $1.80\%$ across $41$ time slices. Extending $T$ increases $g(T)$ exponentially at rate $\lambda_{\min}(L) = 0.4885$.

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

### QDK surface-code physical resource estimate ($n = 2$ Poisson solver)

We estimate physical resources for the complete measured five-qubit $n = 2$ Poisson Neumann-LCU circuit (`poisson-n2.qasm`) using the local Microsoft QDK `qdk.qre` (v1.34.0) rotated surface-code and round-based magic-state factory models at illustrative physical error rates $p \in \{10^{-3}, 10^{-4}\}$ ($100\text{ ns}$ gates, $500\text{ ns}$ measurements).

- **Compiled logical workload per trial:** $5$ logical qubits, depth $306$, $170$ `CX`, $178$ single-qubit rotations (`125 RZ`, `46 RY`, `7 RX`), $13$ `X`, and $5$ final $Z$-basis measurements. QDK canonical lowering records $164$ `RZ`, $5$ `T`, and $5$ `MEAS_Z` operations.
- **Sampling, postselection, and error budget:** Estimating $\langle u \lvert Z_0 \rvert u \rangle$ to statistical error $\epsilon_S = 0.03$ with statistical failure $\delta_S = 0.005$ requires $M = 13,315$ accepted trials (Hoeffding bound). With $p_{\mathrm{acc}} = 0.525146$ and a separate no-acceptance failure allowance $\delta_A = 0.005$ across all $M$ slots, the capped retry budget is $20$ attempts per slot, or **$266,300$ total serial circuit executions**. Each execution receives a per-trial QDK PSSPC synthesis-model allowance of $10^{-6}$, and the full $266,300$-trial run shares a physical-fault union-bound budget of $0.005$.

| Physical error rate | Pareto selection | Data code distance | Peak physical qubits | Per-trial runtime ($\mu\text{s}$) | All-trial serial runtime (s) |
|---:|---|---:|---:|---:|---:|
| $10^{-3}$ | Fewest qubits | $25$ | $882,682$ | $72.85$ | $19,399.96$ |
| $10^{-3}$ | Shortest runtime | $21$ | $1,206,498$ | $61.19$ | $16,295.96$ |
| $10^{-4}$ | Fewest qubits | $23$ | $111,366$ | $67.02$ | $17,847.96$ |
| $10^{-4}$ | Shortest runtime | $11$ | $199,278$ | $32.05$ | $8,535.98$ |

**Explicit scope and exclusions:**
- *Included:* explicit two-qubit RHS $\lvert f\rangle$ preparation, all six-term Neumann-LCU PREPARE/SELECT/PREPARE$^\dagger$ gates, final measurements on all five qubits, all $266,300$ capped serial trials (including rejected postselection runs), rotated surface-code data patches, and round-based magic-state factories.
- *Excluded:* fresh logical-zero reset/initialization timing and faults between serial trials, classical Neumann Pauli-coefficient aggregation and angle computation, concrete Clifford+T rotation synthesis certificates (QDK PSSPC uses a mean linear fit for random angles rather than a per-angle synthesis sequence), classical readout postprocessing, control latency, routing, and decoder hardware beyond the QDK model.

## Verification and formalization

The test suite (`tests/test_differential_equations.py`, 19 test cases) verifies:

- exact matrix equality between `poisson_pauli_terms(n)` and $\mathrm{tridiag}(-1, 2, -1)$ for $n = 2, 3, 4, 5$, including exact $\ell_1$-norm $n + 2$ and term count $2^n$;
- exact agreement between $\cot^2(\pi/(2(N+1)))$ and numerical eigenvalues for $n = 2..8$;
- exact block-encoding top-left matrix equality for both the Pauli LCU ($n=2$) and shift-reflection LCU ($n=2, 3, 4$) with zero opaque gates;
- agreement of the $n=2$ Poisson Neumann-LCU statevector and $\langle u \lvert Z_0 \rvert u\rangle$ with `scipy.linalg.solve`;
- heat-equation time-marching order of accuracy (Crank–Nicolson vs. Forward/Backward Euler) and dissipative decay metrics;
- exact Bernoulli analytic derivative, finite blow-up time $t_* = \ln 3$ at $R = 1.5$, exponential Carleman convergence for $R < 1$ vs. divergence for $R > 1$, and one-step $K=3$ quantum Backward Euler agreement with classical `scipy.linalg.solve`;
- schema, budget, and feasibility validation of the QDK `qdk.qre` surface-code estimate.

These are bounded numerical and structural checks rather than machine-checked formal proofs; no Lean or Coq formalization is currently integrated for these generators or their surface-code lowering.

## Downloads, reproduction, and references

Reproduce all artifacts, figures, and tests from a source checkout:

```bash
python scripts/generate_differential_equations.py
pytest tests/test_differential_equations.py
```

- {download}`Executable notebook <../../notebooks/differential_equations.ipynb>`
- [Decomposed measured Poisson circuit (OpenQASM 3)](../../assets/generated/differential-equations/poisson-n2.qasm)
- [Logical scaling table ($n = 2..8$, CSV)](../../assets/generated/differential-equations/logical-scaling.csv)
- [QDK surface-code Pareto frontier (CSV)](../../assets/generated/differential-equations/surface-code.csv)
- [Full QDK surface-code report (JSON)](../../assets/generated/differential-equations/surface-code.json)
- [Generated numerical summary (JSON)](../../assets/generated/differential-equations/summary.json)

```{bibliography}
```
