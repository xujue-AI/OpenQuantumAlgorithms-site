---
title: "Chemistry and materials: fermion encodings and Fermi–Hubbard simulation"
description: "Explicit Jordan–Wigner and Bravyi–Kitaev transformations, 2-site to 4x4 Fermi–Hubbard S2 dynamics, QDK surface-code comparison, and modern electronic-structure factorizations."
downloads:
  - file: ../../notebooks/chemistry_materials.ipynb
    title: "Executable chemistry & materials notebook"
  - file: ../../assets/generated/chemistry-materials/hubbard-dimer-jw.qasm
    title: "4-qubit dimer circuit (Jordan–Wigner, OpenQASM 3)"
  - file: ../../assets/generated/chemistry-materials/hubbard-dimer-bk.qasm
    title: "4-qubit dimer circuit (Bravyi–Kitaev, OpenQASM 3)"
---

## Motivation and intuition

Simulating interacting electrons in molecules and crystalline solids is one of the highest-leverage targets for fault-tolerant quantum computers {cite:p}`chem_reiher_femoco_2017,chem_kivlichan_hubbard_2020`. Unlike distinguishable spins, electrons obey fermionic anticommutation relations: exchanging two electrons flips the sign of the many-body wavefunction. Before a quantum computer can evolve a fermionic Hamiltonian or estimate its ground-state energy, the creation and annihilation operators $a_p^\dagger, a_p$ must be mapped to qubit Pauli operators, and the resulting operator sum must be decomposed into elementary quantum gates.

Two complementary questions dominate fault-tolerant cost in chemistry and materials:

1. **How should fermionic modes be encoded into qubits?** The Jordan–Wigner (JW) mapping {cite:p}`chem_jordan_wigner_1928` stores occupations locally but incurs $O(M)$ parity strings for distant orbitals, whereas the Bravyi–Kitaev (BK) mapping {cite:p}`chem_bravyi_kitaev_2002,chem_seeley_2012` balances occupation and parity information in a binary tree to cap worst-case Pauli weight at $O(\log M)$.
2. **How should electronic interactions be represented as system size grows?** While the 2D Fermi–Hubbard model {cite:p}`chem_hubbard_1963` is already sparse and local, generic molecular Hamiltonians in second quantization contain $O(N^4)$ two-electron integrals. Modern fault-tolerant chemistry therefore relies on low-rank tensor factorizations—double factorization {cite:p}`chem_von_burg_df_2021`, tensor hypercontraction {cite:p}`chem_lee_thc_2021`, and first-quantized plane waves {cite:p}`chem_su_first_quantized_2021`—to shrink both 1-norms and Toffoli counts by orders of magnitude.

:::{note} Implemented scope
This chapter implements pure-Python Jordan–Wigner and Bravyi–Kitaev mappers for arbitrary one-body hopping and two-body number-number operators, verifies canonical anticommutation and full Fock-space isospectrality on a 4-spin-orbital (2-site spinful) interacting Fermi–Hubbard dimer, constructs explicit elementary Pauli-gadget second-order Trotter–Suzuki ($S_2$) circuits (zero `PauliEvolutionGate` or dense unitary gates), checks observables and $O(1/r^2)$ convergence against `scipy.linalg.expm` and closed-form analytic formulas, executes **8-qubit QPE ground-state energy estimation** on the Hubbard dimer using controlled Pauli-gadget $S_2$ evolution, runs **analytical STO-3G Double Factorization (DF)** on a 4-spatial-orbital linear $\mathrm{H}_4$ molecular integral tensor, scales compiled logical counts up to a $4\times 4$ lattice ($M=32$ qubits) without dense simulation, and runs matched QDK `qdk.qre` surface-code physical estimates comparing JW and BK at equal problem and accuracy. Cited FeMoco and periodic-material Toffoli figures in the representation survey come from the published literature and are kept strictly separate from our executed 4-qubit Hubbard and 4-orbital $\mathrm{H}_4$ benchmarks.
:::

## Problem contract and fermionic encodings

### Fermionic operators and the 1D/2D Fermi–Hubbard model

Consider $M$ spin-orbitals indexed $p \in \{0, \dots, M-1\}$ with fermionic creation operators $a_p^\dagger$, annihilation operators $a_p$, and number operators $n_p = a_p^\dagger a_p$ satisfying the canonical anticommutation relations (CAR):

$$
\{a_p, a_q\} = 0, \qquad \{a_p^\dagger, a_q^\dagger\} = 0, \qquad \{a_p, a_q^\dagger\} = \delta_{pq} I.
$$

On an $L_x \times L_y$ open-boundary lattice of $N_{\rm sites} = L_x L_y$ spatial sites ($M = 2 N_{\rm sites}$ spin-orbitals in interleaved ordering $p_{i,\uparrow} = 2i$, $p_{i,\downarrow} = 2i+1$), the spinful Fermi–Hubbard Hamiltonian is

$$
H_{\rm FH} = -t_{\rm hop} \sum_{\langle i,j\rangle,\, \sigma \in \{\uparrow,\downarrow\}} \left(a_{i\sigma}^\dagger a_{j\sigma} + a_{j\sigma}^\dagger a_{i\sigma}\right) + U \sum_{i=0}^{N_{\rm sites}-1} n_{i\uparrow} n_{i\downarrow},
$$

where $t_{\rm hop} > 0$ is the nearest-neighbor hopping amplitude and $U$ is the on-site Coulomb repulsion {cite:p}`chem_hubbard_1963`. Because $H_{\rm FH}$ conserves both spin-up and spin-down particle numbers $N_\uparrow$ and $N_\downarrow$, evolution from a definite particle-number sector remains inside that sector.

### Linear-algebraic Jordan–Wigner and Bravyi–Kitaev transformations

Both JW and BK belong to the unified family of invertible unit lower-triangular binary basis transformations $x = B n \pmod 2$ over $\mathbb{F}_2^M$, where $n = (n_0, \dots, n_{M-1})^T$ is the fermionic occupation vector and $x = (x_0, \dots, x_{M-1})^T$ is the computational-basis qubit register {cite:p}`chem_bravyi_kitaev_2002,chem_tranter_2015`:

- **Jordan–Wigner ($B = I_M$):** Qubit $j$ stores occupation $n_j$ directly.
- **Bravyi–Kitaev ($B = \beta_M$):** $\beta_M$ is the leading $M \times M$ principal submatrix of the recursive Fenwick-tree matrix $\beta_{2m} = \begin{pmatrix}\beta_m & 0 \\ A_m & \beta_m\end{pmatrix}$, where $A_m$ has all ones in its bottom row and zeros elsewhere. Even-indexed qubits store local occupations while odd-indexed qubits store hierarchical partial parities.

Let $\pi_M \in \mathbb{F}_2^{M \times M}$ denote the strict lower-triangular parity matrix ($(\pi_M)_{jk} = 1 \iff k < j$). From $B$ and $B^{-1}$ over $\mathbb{F}_2$, every mode $j$ acquires four index sets {cite:p}`chem_seeley_2012`:

- **Update set** $U(j) = \{i > j : B_{ij} = 1\}$ (qubits whose stored parity flips when $n_j$ changes),
- **Flip set** $F(j) = \{i < j : (B^{-1})_{ji} = 1\}$ (qubits needed to reconstruct $n_j = x_j \oplus \bigoplus_{i \in F(j)} x_i$),
- **Parity set** $P(j) = \{i < j : (\pi_M B^{-1})_{ji} = 1\}$ (qubits whose XOR gives $\bigoplus_{k<j} n_k$),
- **Remainder set** $\rho(j) = P(j) \triangle F(j)$.

The Majorana operators $\gamma_{2j} = a_j + a_j^\dagger$ and $\gamma_{2j+1} = i(a_j^\dagger - a_j)$ then take the exact closed form

$$
\gamma_{2j} = \left(\prod_{i \in U(j)} X_i\right) X_j \left(\prod_{i \in P(j)} Z_i\right), \qquad
\gamma_{2j+1} = \left(\prod_{i \in U(j)} X_i\right) Y_j \left(\prod_{i \in \rho(j)} Z_i\right).
$$

Every Hermitian one-body hopping term and two-body number-number interaction maps directly without intermediate dense matrices:

$$
a_p^\dagger a_q + a_q^\dagger a_p = \frac{i}{2}\left(\gamma_{2p}\gamma_{2q+1} - \gamma_{2p+1}\gamma_{2q}\right) \quad (p \neq q), \qquad
n_p n_q = \frac{1}{4}\left(I - Z_{F'(p)}\right)\left(I - Z_{F'(q)}\right),
$$

where $F'(p) = F(p) \cup \{p\}$. In JW, $\lvert P(j) \rvert = j$ so worst-case Pauli weight grows linearly as $O(M)$. In BK, every index set has size at most $\lceil \log_2 M \rceil$, capping worst-case Pauli weight at $O(\log M)$.

## Algorithm and complexity

### Explicit Pauli-gadget second-order Trotter–Suzuki ($S_2$) evolution

To simulate $U(t) = e^{-i H_{\rm FH} t}$ using only elementary gates, we decompose each mapped Pauli exponential $\exp(-i\theta P)$ on support $S = \{k : P_k \neq I\}$ into a basis-change layer (`H` for $X$, `Sdg` followed by `H` for $Y$), a linear CNOT parity ladder of length $\lvert S \rvert - 1$, a single `RZ(2\theta)` rotation on the final qubit of $S$, the inverse CNOT ladder, and the inverse basis-change layer. Each Pauli term of weight $w$ uses $2(w-1)$ `CX` gates and one arbitrary-angle `RZ` gate.

We partition $H_{\rm FH}$ into mutually commuting layers $H_{\rm FH} = H_0 + H_1 + \dots + H_{K-1}$:

1. **Interaction layer $H_0$:** all diagonal Pauli-$Z$ terms from $U \sum_i n_{i\uparrow} n_{i\downarrow}$, which mutually commute in both JW and BK.
2. **Edge-colored hopping layers $H_1, \dots, H_{K-1}$:** nearest-neighbor lattice bonds partitioned into at most four disjoint layers (horizontal-even, horizontal-odd, vertical-even, vertical-odd). Because the two Majorana products in $a_p^\dagger a_q + a_q^\dagger a_p$ always commute and disjoint bonds act on distinct fermionic modes, every Pauli string inside a single layer commutes regardless of encoding.

For $r$ steps of duration $\Delta t = t / r$, the symmetric second-order Trotter–Suzuki formula {cite:p}`chem_suzuki_1991` is

$$
S_2(\Delta t) = \left(\prod_{\ell=0}^{K-2} e^{-i \frac{\Delta t}{2} H_\ell}\right) e^{-i \Delta t H_{K-1}} \left(\prod_{\ell=K-2}^{0} e^{-i \frac{\Delta t}{2} H_\ell}\right),
$$

with trailing and leading $H_0$ half-steps merged across consecutive steps. By commutator scaling {cite:p}`chem_childs_trotter_2021`, the global simulation error decays quadratically with step count as

$$
\left\lVert S_2(t/r)^r - e^{-i H_{\rm FH} t} \right\rVert = O\!\left(\frac{\alpha_{\rm comm}\, t^3}{r^2}\right),
$$

so achieving target accuracy $\epsilon$ requires $r = O(t^{3/2} \epsilon^{-1/2})$ steps and $O(L \bar{w}\, t^{3/2} \epsilon^{-1/2})$ elementary two-qubit gates, where $L$ is the number of non-identity Pauli terms and $\bar{w}$ is their average weight.

Because both JW and BK map occupation states $|n\rangle$ to computational-basis states $|B n \bmod 2\rangle$, preparing any Slater determinant (such as the Néel state $|\uparrow_0, \downarrow_1\rangle$) requires only single-qubit `X` gates, and measuring occupation observables such as $\langle n_{0\uparrow} n_{0\downarrow}\rangle$ requires only standard $Z$-basis measurement followed by classical inversion $n = B^{-1} x \pmod 2$.

## Small circuit and classical verification: 2-site Hubbard dimer

Our executed benchmark is the 2-site spinful Fermi–Hubbard dimer ($L_x = 2, L_y = 1$, $M = 4$ spin-orbitals) with $t_{\rm hop} = 1.0$ and $U = 4.0$.

### Exact algebraic and spectral checks

Independent dense verification over the full $16$-dimensional Fock space confirms:

- **Canonical anticommutation:** maximum Frobenius-norm residual across all $\{a_p, a_q\}$, $\{a_p^\dagger, a_q^\dagger\}$, and $\{a_p, a_q^\dagger\}$ pairs is $0.0$ for both JW and BK.
- **Exact isospectral equivalence:** $\max_k \lvert \lambda_k(H_{\rm JW}) - \lambda_k(H_{\rm BK}) \rvert = 2.22 \times 10^{-16}$.
- **Closed-form half-filled singlet ground energy:** in the conserved half-filled sector ($N_\uparrow = 1, N_\downarrow = 1$), the four basis states decouple into a triplet ($E = 0$), an antisymmetric doubly occupied state ($E = U = 4$), and a $2 \times 2$ singlet block $\begin{pmatrix}0 & -2t_{\rm hop} \\ -2t_{\rm hop} & U\end{pmatrix}$ whose exact ground-state energy is

$$
E_0 = \frac{U - \sqrt{U^2 + 16 t_{\rm hop}^2}}{2} = 2 - 2\sqrt{2} \approx -0.828427124746190.
$$

Exact diagonalization yields $E_0 = -0.828427124746190$ in both JW and BK, matching the closed form to $10^{-16}$ (and matching all four half-filled eigenvalues $\{2-2\sqrt{2},\, 0,\, 4,\, 2+2\sqrt{2}\}$). Note that in the unconstrained grand-canonical Fock space with chemical potential $\mu = 0$, the single-particle sector reaches $E = -t_{\rm hop} = -1.0$; the Hubbard singlet ground state is specifically the ground state of the half-filled ($N_\uparrow = N_\downarrow = 1$) sector inhabited by the Néel initial state.

### Explicit circuit and Néel-state dynamics

Preparing the localized Néel state $|\uparrow_0, \downarrow_1\rangle$ (occupation vector $n = (1, 0, 0, 1)$) applies `X(0), X(3)` in JW and `X(0), X(1)` in BK (since $\beta_4 (1,0,0,1)^T \bmod 2 = (1,1,0,0)^T$). Below is one step of the explicit elementary JW $S_2$ circuit before transpilation:

![4-qubit Fermi-Hubbard dimer explicit S2 Jordan-Wigner circuit](../../assets/generated/chemistry-materials/hubbard-circuit.svg)

Starting from $|\uparrow_0, \downarrow_1\rangle$, exact analytical evolution exhibits coherent Rabi oscillations between singly and doubly occupied configurations with frequency $\Omega = \frac{1}{2}\sqrt{U^2 + 16 t_{\rm hop}^2} = 2\sqrt{2}$:

$$
\langle n_{0\uparrow} n_{0\downarrow}\rangle(t) = \frac{4 t_{\rm hop}^2}{U^2 + 16 t_{\rm hop}^2}\sin^2(\Omega t) = \frac{1}{8}\sin^2(2\sqrt{2}\, t),
$$

$$
\langle n_{0\uparrow} - n_{0\downarrow}\rangle(t) = \cos\!\left(\frac{U}{2} t\right)\cos(\Omega t) + \frac{U}{2\Omega}\sin\!\left(\frac{U}{2} t\right)\sin(\Omega t).
$$

Our dense `scipy.linalg.expm(-i H t)` reference reproduces both closed-form curves to $< 10^{-12}$. At $t = 1.5$ with $r = 4$ steps of $S_2$, both JW and BK produce identical state fidelity **$0.977666$** (state $L_2$ error $0.14987$, site-0 double occupancy $0.09702$ vs. exact $0.09939$). Sweeping $r \in \{1, 2, 4, 8, 16, 32\}$ confirms clean second-order error decay: doubling $r$ from $4 \to 8 \to 16 \to 32$ reduces the phase-aligned state error from $0.14987 \to 0.03557 \to 0.00876 \to 0.00218$ (ratios $4.21\times$, $4.06\times$, and $4.01\times$, matching the asymptotic $4\times$ factor of $O(1/r^2)$).

![Fermi-Hubbard dimer dynamics against exact matrix exponential and S2 O(1/r^2) error scaling](../../assets/generated/chemistry-materials/hubbard-dynamics.svg)

### Explicit 8-qubit QPE ground-state energy estimation

To extract the interacting ground-state energy $E_0 = 2 - 2\sqrt{2} \approx -0.828427$ directly on a quantum circuit rather than from time-series observables, we build an explicit 8-qubit Quantum Phase Estimation (QPE) circuit ($m = 4$ phase qubits plus $4$ JW spin-orbital qubits) strictly from elementary gates (`H, X, Z, S, Sdg, CX, RZ, P, CP, SWAP`—zero opaque blocks):

1. **Spin-singlet trial state preparation:** Whereas the localized Néel product state $\lvert 1001\rangle$ splits $50\%$ of its weight into the $E = 0$ spin triplet (leaving $42.68\%$ overlap with the ground singlet), preparing the spin-adapted singlet superposition $\lvert S_{\rm single}\rangle = \frac{1}{\sqrt{2}}(\lvert 1001\rangle - \lvert 0110\rangle)$ via a single `H` + `Z` + `X` + `CX` circuit eliminates triplet contamination and achieves exact analytic ground-state overlap

   $$
   \lvert\langle \psi_0 \vert S_{\rm single}\rangle\rvert^2 = \frac{1}{2}\!\left(1 + \frac{U}{\sqrt{U^2 + 16 t_{\rm hop}^2}}\right) = \frac{1 + 1/\sqrt{2}}{2} \approx 0.853553 \quad (85.36\%).
   $$

2. **Controlled $S_2$ phase oracle and energy decoding:** Choosing shift $E_{\rm shift} = -2.0$ and scale $\Delta E = 8.0$ maps the entire half-filled spectrum $[-0.8284, 4.8284]$ cleanly inside $[0, 1)$ via $U = \exp\!\bigl(+i \frac{2\pi}{\Delta E}(H_{\rm JW} - E_{\rm shift})\bigr)$, with each controlled-$U^{2^j}$ decomposed into controlled Pauli-gadget $S_2$ steps ($6$ steps per unit evolution) followed by an exact elementary inverse QFT.

Exact 8-qubit statevector simulation confirms that the dominant peak lands at phase bin $y = 2$ ($P(y=2) = 0.5218$, total variation distance $0.0538$ vs. zero-Trotter-error exact-expm QPE), decoding to **$\hat{E}(2) = -1.0000$**—within $0.1716$ of $E_0 = -0.828427$ (well inside a single 4-bit QPE bin $\Delta E / 16 = 0.5000$). Lowering to `ROTATION_BASIS` produces $6{,}740$ elementary operations at depth $5{,}312$.

## Size scaling: Jordan–Wigner vs. Bravyi–Kitaev up to $4\times 4$ ($M = 32$)

To move beyond the 4-qubit dimer without attempting exponentially costly classical statevector simulation, the scalable 2D generator builds and decomposes 1-step $S_2$ circuits into the logical basis (`h, x, z, s, sdg, t, tdg, rx, ry, rz, cx`) across five lattice sizes from $2\times 1$ ($M = 4$) up to $4\times 4$ ($M = 32$). All rows with $M > 4$ are generated and compiled only—never simulated.

| Lattice | Qubits $M$ | Encoding | Non-ID Terms | 2D Max Weight | 2D Avg Weight | All-to-All Max Weight | 1-Step CX | 1-Step RZ | Total Logical Ops |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| $2\times 1$ | 4 | JW | 10 | 3 | 2.00 | 4 | 24 | 16 | 57 |
| $2\times 1$ | 4 | BK | 10 | 3 | 2.10 | 3 | 30 | 16 | 62 |
| $2\times 2$ | 8 | JW | 28 | 5 | 2.86 | 8 | 144 | 48 | 274 |
| $2\times 2$ | 8 | BK | 28 | 5 | 2.86 | 5 | 150 | 48 | 278 |
| $3\times 2$ | 12 | JW | 46 | 7 | 3.39 | 12 | 296 | 80 | 524 |
| $3\times 2$ | 12 | BK | 46 | 7 | 3.54 | 7 | 344 | 80 | 577 |
| $4\times 2$ | 16 | JW | 64 | 9 | 3.88 | 16 | 480 | 112 | 808 |
| $4\times 2$ | 16 | BK | 64 | 7 | 3.53 | 7 | 466 | 112 | 788 |
| $4\times 4$ | 32 | JW | 144 | 9 | 4.44 | 32 | 1,728 | 272 | 2,588 |
| $4\times 4$ | 32 | BK | 144 | 9 | 4.06 | 9 | 1,478 | 272 | 2,348 |

Two structural lessons emerge directly from the compiled data:

1. **Locality vs. tree overhead on small lattices:** On $2\times 1$, $2\times 2$, and $3\times 2$, JW matches or beats BK on `CX` count because horizontal bonds and on-site interactions are nearly adjacent in JW while BK spreads number-operator parity bits across tree ancestors.
2. **Crossover at $M = 16$ and widening gap at $M = 32$:** By $4\times 2$ ($M = 16$), BK overtakes JW on maximum Pauli weight ($7$ vs. $9$), average weight ($3.53$ vs. $3.88$), and `CX` count ($466$ vs. $480$). On the $4\times 4$ lattice ($M = 32$), BK cuts compiled `CX` gates by **14.5%** ($1{,}478$ vs. $1{,}728$) and reduces average Pauli weight from $4.44$ to $4.06$, while keeping the exact same number of non-Clifford `RZ` rotations ($272$). For non-local all-to-all molecular one-body operators at $M = 32$, the separation is dramatic: JW reaches weight $32$ ($O(M)$) whereas BK stays capped at weight $9$ ($O(\log M)$).

![Jordan-Wigner vs Bravyi-Kitaev Pauli weights and compiled S2 CX/RZ gate counts up to 4x4](../../assets/generated/chemistry-materials/jw-vs-bk-scaling.svg)

## QDK surface-code physical resource estimates (JW vs. BK)

We pass the fully decomposed, measured 4-qubit Fermi–Hubbard dimer $S_2$ circuits ($t = 1.5$, $r = 4$ steps, starting from $|\uparrow_0, \downarrow_1\rangle$) to the local Microsoft QDK 1.34.0 `qdk.qre` rotated surface-code estimator under two illustrative hardware profiles ($p = 10^{-3}$ and $p = 10^{-4}$, 100 ns gate time, 500 ns measurement time). Both JW and BK share an identical single-execution budget: synthesis-model error allowance $\epsilon_{\rm syn} = 10^{-4}$ and physical-fault budget $1\%$ ($0.01$).

Both circuits lower to **46 canonical arbitrary rotations** and four final $Z$-basis measurements, requiring **15 T states per rotation** under QDK's PSSPC mixed-fallback mean fit (per-execution synthesis model scalar $8.01 \times 10^{-5} < 10^{-4}$). Compiled logical counts differ in Clifford depth: JW lowers to 188 operations (`84 CX`, depth 126), whereas BK lowers to 196 operations (`96 CX`, depth 158).

| Encoding | Physical Error $p$ | Pareto Choice | Data Distance $d$ | Peak Physical Qubits | Runtime (ms) | Space-Time Proxy (qubit-s) | Modeled Physical Fault |
|---|---:|---|---:|---:|---:|---:|---:|
| JW | $10^{-3}$ | Fewest qubits | 25 | 70,255 | 11.00 | 772.81 | $0.149\%$ |
| JW | $10^{-3}$ | Shortest runtime | 9 | 137,655 | 3.96 | 545.11 | $0.347\%$ |
| BK | $10^{-3}$ | Fewest qubits | 23 | 54,495 | 13.57 | 739.50 | $0.149\%$ |
| BK | $10^{-3}$ | Shortest runtime | 9 | 105,455 | 5.31 | 559.97 | $0.415\%$ |
| JW | $10^{-4}$ | Fewest qubits | 13 | 12,895 | 5.72 | 73.76 | $0.015\%$ |
| JW | $10^{-4}$ | Shortest runtime | 5 | 21,315 | 2.20 | 46.89 | $0.034\%$ |
| BK | $10^{-4}$ | Fewest qubits | 11 | 10,475 | 6.49 | 67.98 | $0.015\%$ |
| BK | $10^{-4}$ | Shortest runtime | 5 | 16,415 | 2.95 | 48.42 | $0.041\%$ |

Even at identical non-Clifford rotation count ($46$ arbitrary rotations), the Pareto frontiers differ noticeably: JW exposes slightly more parallel rotation layers (shorter runtime $2.20\text{ ms}$ vs. $2.95\text{ ms}$ at $p = 10^{-4}$), causing the scheduler to allocate more concurrent magic-state factories ($21{,}315$ vs. $16{,}415$ physical qubits), while the rectangular space-time products at the fastest points remain nearly identical ($46.89$ vs. $48.42\text{ qubit-s}$). Because magic-state factories dominate a 4-qubit circuit, reducing rotation counts—rather than Clifford `CX` counts alone—drives fault-tolerant cost.

### Scope and explicit exclusions

The surface-code numbers above are **conditional mean-fit projections** for a single circuit execution ($r = 4$ Trotter steps plus final readout). They explicitly **exclude**:

- Shot repetition overhead required to estimate $\langle n_{0\uparrow} n_{0\downarrow}\rangle(t)$ to a stated statistical confidence,
- Non-trivial initial state preparation beyond computational-basis `X` gates (e.g., adiabatic or quantum phase estimation ground-state preparation),
- Classical fermion-to-qubit mapping, circuit transpilation, and classical observable decoding,
- Concrete Clifford+T synthesis sequences (QDK's PSSPC formula is an expected linear fit over random angles rather than a per-angle approximation certificate) and classical decoder/control latency.

## Electronic structure representations: double factorization, THC, and first quantization

Why are raw Jordan–Wigner or Bravyi–Kitaev molecular Hamiltonians too expensive for industrial catalysis and materials design? In a general second-quantized molecular orbital basis of $N$ spatial orbitals ($M = 2N$ spin-orbitals), the electronic Hamiltonian

$$
H_{\rm chem} = \sum_{p,q,\sigma} h_{pq}\, a_{p\sigma}^\dagger a_{q\sigma} + \frac{1}{2} \sum_{p,q,r,s,\sigma,\tau} h_{pqrs}\, a_{p\sigma}^\dagger a_{r\tau}^\dagger a_{s\tau} a_{q\sigma}
$$

contains up to $O(N^4)$ two-electron Coulomb integrals $h_{pqrs}$. Under naive Pauli expansion, both the term count and the LCU 1-norm $\lambda = \sum_j \lvert c_j \rvert$ grow steeply with $N$, driving early Trotterized estimates for the nitrogenase active site FeMoco (54 spatial orbitals, chemical accuracy $1.6\text{ mHa}$) to $\sim 10^{14}\text{--}10^{15}$ T gates {cite:p}`chem_reiher_femoco_2017`.

Modern fault-tolerant quantum chemistry replaces raw $O(N^4)$ Pauli lists with structured low-rank factorizations or continuum-basis first quantization, coupled to block-encoding qubitization rather than naive Trotterization {cite:p}`chem_berry_qubitization_2019,chem_von_burg_df_2021,chem_lee_thc_2021,chem_su_first_quantized_2021`. The table below contrasts asymptotic scaling and **cited literature** resource benchmarks (clearly distinct from our executed 4-qubit Hubbard benchmark above):

| Representation | Basis & Target Regime | Qubit Scaling | 1-Norm $\lambda$ / Query Structure | Cited Literature Toffoli Scaling & Benchmark |
|---|---|---|---|---|
| Raw 2nd-quantized JW/BK | $N$ spatial orbitals | $2N$ | $O(N^4)$ terms, large $\lambda$ | Early FeMoco (54 orb.) Trotter estimates $\sim 10^{14}\text{--}10^{15}$ T gates {cite:p}`chem_reiher_femoco_2017` |
| 2D Fermi–Hubbard (Trotter / Qubitization) | $N_{\rm sites}$ lattice sites | $2 N_{\rm sites}$ | $O(N_{\rm sites})$ local terms | $8\times 8$ to $10\times 10$ benchmarks: $\sim 10^6\text{--}10^8$ Toffolis for dynamics/QPE {cite:p}`chem_kivlichan_hubbard_2020,chem_campbell_hubbard_2022` |
| Double Factorization (DF) | Compact molecular active spaces | $O(N)$ + ancillas | Low-rank eigendecomposed Cholesky factors; $\tilde{O}(N^{3/2})$–$\tilde{O}(N^2)$ block-encoding cost | $\sim 1.0 \times 10^{10}$ Toffolis on Reiher 54-orb. FeMoco; $\sim 6.4 \times 10^{10}$ on Li 76-orb. FeMoco {cite:p}`chem_von_burg_df_2021,chem_lee_thc_2021` |
| Tensor Hypercontraction (THC) | Strongly correlated active spaces | $O(N)$ + QROM ancillas | Non-orthogonal rank-$M_{\rm THC} = O(N)$ factorization; $\tilde{O}(N \lambda / \epsilon)$ | $\sim 3.2 \times 10^{10}$ Toffolis and $\sim 2{,}142$ logical qubits on Li 76-orb. FeMoco {cite:p}`chem_lee_thc_2021` |
| First-Quantized Plane Waves | Periodic materials & large basis sets ($\eta \ll N$) | $O(\eta \log N)$ | Analytic Coulomb kernel $4\pi / \lvert k_\nu \rvert^2$; zero integral loading | $\tilde{O}(\eta^{8/3} N^{1/3} / \epsilon)$ Toffolis; beats 2nd quantization when $N \gg \eta$ {cite:p}`chem_babbush_plane_waves_2018,chem_su_first_quantized_2021` |

### Why each representation wins in its regime

- **Double Factorization (DF)** first performs a Cholesky or density-fitting decomposition of the Coulomb tensor $h_{pqrs} \approx \sum_{\ell=1}^L L_{pq}^{(\ell)} L_{rs}^{(\ell)}$ ($L = O(N)$), then diagonalizes each $N \times N$ symmetric matrix $L^{(\ell)}$ via orbital rotations $U^{(\ell)}$. Inside a Givens-rotation basis, each factor becomes a square of one-body number operators, collapsing the 1-norm and reducing block-encoding cost relative to raw sparse lists {cite:p}`chem_von_burg_df_2021`.
- **Tensor Hypercontraction (THC)** goes one step further by factoring $h_{pqrs} \approx \sum_{\mu,\nu=1}^{M_{\rm THC}} \chi_p^{(\mu)} \chi_q^{(\mu)} \zeta_{\mu\nu} \chi_r^{(\nu)} \chi_s^{(\nu)}$ with $M_{\rm THC} = O(N)$, avoiding the $O(N^2)$ rank of nested DF rotations. Using QROM lookup of the $M_{\rm THC}$ non-orthogonal orbitals lowers the block-encoding Toffoli count to $\tilde{O}(N \lambda / \epsilon)$, cutting the 76-orbital Li et al. FeMoco cost roughly in half relative to DF {cite:p}`chem_lee_thc_2021`.
- **First-Quantized Plane Waves** store the momentum index of each of the $\eta$ electrons explicitly in $\eta \lceil \log_2 N \rceil$ qubits rather than allocating one qubit per orbital. Because kinetic and Coulomb operators are diagonal or analytically computable in momentum space, no classical $O(N^4)$ integral tensor needs to be loaded onto the quantum computer, making first quantization the architecture of choice for crystalline solids, batteries, and continuum-limit chemistry where $N \gg \eta$ {cite:p}`chem_su_first_quantized_2021`.

### Executed benchmark: Double Factorization on linear $\mathrm{H}_4$ (STO-3G)

To demonstrate Double Factorization end to end without external chemistry binaries, we implement exact analytical Gaussian Boys-function STO-3G integrals (cross-checked to 7 digits against the Szabo–Ostlund $\mathrm{H}_2$ $R = 1.4\text{ Bohr}$ benchmark: $S_{12} = 0.659318$, $T_{11} = 0.760032$, $E_{\rm HF} = -1.1167143\text{ Ha}$) and evaluate a symmetric linear $\mathrm{H}_4$ chain ($N = 4$ spatial orbitals, $M = 8$ spin-orbitals, $R = 1.5\text{ Bohr}$, $E_{\rm RHF} = -2.119858\text{ Ha}$, exact 4-electron FCI ground energy $E_{\rm FCI} = -2.165470\text{ Ha}$).

Eigendecomposing the $16 \times 16$ chemist's ERI supermatrix $V_{(pq),(rs)} = (pq \vert rs)$ produces $L_{\max} = N(N+1)/2 = 10$ Hermitian factors $L^{(\ell)}$, each diagonalized by an orthogonal orbital rotation $U^{(\ell)}$ ($L^{(\ell)} = U^{(\ell)} \operatorname{diag}(\gamma^{(\ell)}) (U^{(\ell)})^T$). Applying the Chebyshev identity $T_2(W_\ell) = 2 W_\ell^2 - I$ from von Burg et al. {cite:p}`chem_von_burg_df_2021` reproduces the full $256 \times 256$ Fock-space Hamiltonian to residual $2.02 \times 10^{-13}$ with block-encoding 1-norm

$$
\lambda_{\rm DF}(L) = \left\lVert H^{(1)}(L)\right\rVert_* + \frac{1}{4}\sum_{\ell=1}^L \left\lVert L^{(\ell)}\right\rVert_*^2,
$$

compared against the raw 8-qubit Jordan–Wigner Pauli expansion ($184$ non-identity Pauli terms, **$\lambda_{\rm JW} = 8.3393\text{ Ha}$**):

| Cholesky Rank $L$ | $\max\lvert g - g^{\rm DF}(L)\rvert$ | $\lVert g - g^{\rm DF}(L)\rVert_F$ | $\lvert\Delta E_{\rm FCI}(L)\rvert$ (mHa) | $\lambda_{\rm DF}(L)$ (Ha) | 1-Norm Reduction vs. $\lambda_{\rm JW}$ |
|---:|---:|---:|---:|---:|---:|
| 1 | $1.58 \times 10^{-1}$ | $9.44 \times 10^{-1}$ | 337.8242 | 4.1654 | $-50.1\%$ |
| 2 | $9.88 \times 10^{-2}$ | $5.24 \times 10^{-1}$ | 7.6135 | 4.9188 | $-41.0\%$ |
| 4 | $1.29 \times 10^{-2}$ | $4.81 \times 10^{-2}$ | 18.6743 | 5.5857 | $-33.0\%$ |
| 7 | $1.50 \times 10^{-4}$ | $5.03 \times 10^{-4}$ | **0.1790** | 5.6435 | $-32.3\%$ |
| 8 | $3.25 \times 10^{-5}$ | $1.56 \times 10^{-4}$ | 0.0414 | 5.6439 | $-32.3\%$ |
| 9 | $5.37 \times 10^{-7}$ | $1.47 \times 10^{-6}$ | 0.0004 | 5.6441 | $-32.3\%$ |
| 10 (full) | $2.22 \times 10^{-15}$ | $6.95 \times 10^{-15}$ | 0.0000 | **5.6441** | **$-32.3\%$** |

Three quantitative properties are verified directly: (i) full-rank $L = 10$ achieves machine-precision reconstruction ($\max\lvert g - g^{\rm DF}\rvert = 2.22 \times 10^{-15}$), (ii) once the nearly degenerate bond-overlap triplet ($\ell = 5, 6, 7$) completes at **$L = 7$**, the FCI ground-energy error plunges to **$0.179\text{ mHa}$**—nearly an order of magnitude tighter than chemical accuracy ($1.6\text{ mHa}$)—well before full rank, and (iii) Double Factorization slashes the LCU 1-norm by **32.3%** ($\lambda_{\rm DF} = 5.6441\text{ Ha}$ vs. $\lambda_{\rm JW} = 8.3393\text{ Ha}$) even on a 4-orbital chain.

![8-qubit Hubbard dimer QPE spectrum recovering E_0 = 2 - 2*sqrt(2) and H4 STO-3G Double Factorization convergence and 1-norm reduction](../../assets/generated/chemistry-materials/hubbard-qpe-and-df.svg)

## Tensor hypercontraction (THC) beyond 4 orbitals ($\mathrm{H}_4 \to \mathrm{H}_{10}$)

While Double Factorization compresses the 4-index ERI tensor to $O(N^2)$ rank factors, **Tensor Hypercontraction (THC)** (Lee et al., *PRX Quantum* 2, 030305, 2021) is evaluated here at an imposed linear rank $M_{\mathrm{THC}} = 2N$ {cite:p}`chem_lee_thc_2021`:

$$
g_{pqrs} \approx \sum_{\mu=1}^{M_{\mathrm{THC}}} \sum_{\nu=1}^{M_{\mathrm{THC}}} \chi_p^{(\mu)} \chi_q^{(\mu)} \zeta_{\mu\nu} \chi_r^{(\nu)} \chi_s^{(\nu)}, \qquad \lVert\chi^{(\mu)}\rVert_2 = 1.
$$

`src/openquantum/chemistry_thc.py` implements vectorized exact STO-3G linear hydrogen-chain integrals ($N \in \{4, 6, 8, 10\}$ spatial orbitals, $8$–$20$ spin-orbitals, matching `sto3g_hydrogen_chain_integrals` to $3.3 \times 10^{-16}$), column-pivoted QR ISDF + L1-regularized variable-projection THC at $M_{\mathrm{THC}} = 2N$, exact $O(N^4)$ analytic Jordan–Wigner 1-norm evaluation (verified to $1.78 \times 10^{-15}$ against full Pauli expansion at $\mathrm{H}_4$), and an elementary-gate component benchmark that combines a SelectSwap angle lookup with a fixed-column fermionic Givens rotation:

- **Exact $\mathrm{H}_4$ ($256 \times 256$ Fock space) checks:** On the 16-dimensional single-spin Fock space, a Givens rotation matches $U(\chi) Z_0 U(\chi)^\dagger = I - 2\sum_{pq} \chi_p \chi_q a_p^\dagger a_q$ to Frobenius error **$1.95 \times 10^{-14}$**; the spin-summed THC Pauli-$Z$ Hamiltonian identity on the 256-dimensional Fock space holds to **$3.23 \times 10^{-14}$**; and rank-$M_{\mathrm{THC}}=8$ THC recovers exact FCI ground energy within **$0.187\text{ mHa}$** ($8.5\times$ tighter than $1.6\text{ mHa}$ chemical accuracy).
- **1-norm crossover beyond 4 orbitals ($\mathrm{H}_4 \to \mathrm{H}_{10}$, [benchmark data (JSON)](../../assets/generated/frontiers-2026/thc-beyond-4-orbitals.json)):**

| Molecule | Orbitals $N$ ($2N$ qubits) | $M_{\mathrm{THC}}$ | JW Pauli terms | $\lambda_{\mathrm{JW}}$ (Ha) | $\lambda_{\mathrm{DF}}$ (Ha) | $\lambda_{\mathrm{THC}}$ (Ha) | ERI $\lVert\Delta g\rVert_F$ | Component circuit qubits / $T$ / rotations |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| $\mathrm{H}_4$ | 4 (8q) | 8 | 184 | 8.34 | **5.64** | 6.29 | $2.11\times 10^{-3}$ | 52q / 672 $T$ / 24 $R_Z$ |
| $\mathrm{H}_6$ | 6 (12q) | 12 | 918 | 20.37 | 11.45 | **11.34** | $6.14\times 10^{-3}$ | 58q / 784 $T$ / 40 $R_Z$ |
| $\mathrm{H}_8$ | 8 (16q) | 16 | 2,912 | 38.51 | 18.90 | **16.86** | $1.26\times 10^{-2}$ | 62q / 784 $T$ / 56 $R_Z$ |
| $\mathrm{H}_{10}$ | 10 (20q) | 20 | 7,150 | 63.14 | 28.45 | **22.66** | $1.55\times 10^{-2}$ | 68q / 1,008 $T$ / 72 $R_Z$ |

For these chains the estimated factorization 1-norm is lower for THC than for DF from $N=6$ onward. The component circuit loads one angle per address but uses the fixed orbital $\chi^{(0)}$ in the rotations. A coherent index-addressed rotation, PREPARE and a complete qubitized walk are still needed for a full THC block encoding and physical comparison. The $\mathrm{H}_4$ energy check does not establish equal energy error for the larger cases.

![Block-encoding 1-norm crossover of raw Jordan-Wigner, Double Factorization, and Tensor Hypercontraction across H4 to H10](../../assets/generated/frontiers-2026/thc-1norm-crossover.svg)

## Verification and formalization

The pytest suite `tests/test_chemistry_materials.py` verifies:

- Canonical anticommutation relations $\{a_p, a_q\} = 0$, $\{a_p^\dagger, a_q^\dagger\} = 0$, and $\{a_p, a_q^\dagger\} = \delta_{pq} I$ for both JW and BK across $M \in \{2, 3, 4, 5\}$ modes (residuals $< 10^{-13}$),
- Full Fock-space isospectral equivalence between $H_{\rm JW}$ and $H_{\rm BK}$ ($\max_k \lvert \lambda_k^{\rm JW} - \lambda_k^{\rm BK} \rvert < 10^{-12}$) and exact match to the closed-form singlet ground energy $2 - 2\sqrt{2}$ and full half-filled spectrum,
- Exact agreement between `scipy.linalg.expm(-i H t)` and the analytic Néel-state Rabi oscillation formulas,
- Pure elementary-gate construction (no `PauliEvolutionGate` or dense unitaries) and $O(1/r^2)$ Trotter convergence across $r \in \{2, 4, 8, 16\}$ for both JW and BK,
- Explicit 8-qubit Hubbard dimer QPE using strictly elementary gates, exact spin-singlet ground overlap $85.36\%$, and dominant peak recovery of $E_0 = 2 - 2\sqrt{2}$ within one QPE bin,
- Pure-NumPy STO-3G integrals cross-checked against Szabo–Ostlund $\mathrm{H}_2$ ($R = 1.4\text{ Bohr}$) and runnable $\mathrm{H}_4$ Double Factorization verifying zero full-rank ERI error ($< 10^{-13}$), exact $256 \times 256$ Chebyshev identity ($< 10^{-12}$), chemical accuracy at $L = 7 < 10$, and strict 1-norm reduction $\lambda_{\rm DF} < \lambda_{\rm JW}$,
- Scalable circuit generation up to $4\times 4$ ($M = 32$) without simulation, and QDK `qdk.qre` schema compliance.

**Formalization status:** In addition to the bounded numerical tests above, `formal/OpenQuantumFormal/Primitives/FermionEncodings.lean` (Lean 4 `v4.34.0-rc2`, zero `sorry`, zero custom axioms) proves the **unified arbitrary-$M$ canonical anticommutation theorem** (`binary_basis_majorana_car`, `binary_basis_fermion_car`) for *every* invertible binary encoding $B \in GL_M(\mathbb{F}_2)$ over $D_8 = \mathbb{Z}[\zeta_8, \tfrac{1}{2}]$, instantiating both Jordan–Wigner (`jordan_wigner_fermion_car`) and Bravyi–Kitaev (`bravyi_kitaev_fermion_car`) for all $M \in \mathbb{N}$—including non-powers of 2—plus encoding-independent hopping-pair commutativity ([verification receipt](../../assets/generated/formal-primitives/verification.json)). Trotter–Suzuki dynamics, STO-3G integral evaluation, Double Factorization, and QDK surface-code models remain validated by numerical unit tests rather than Lean.

## Reproduce and downloads

From a project checkout using the pinned environment:

```bash
python scripts/generate_chemistry_materials.py
python -m pytest tests/test_chemistry_materials.py
```

- [Executable notebook](../../notebooks/chemistry_materials.ipynb)
- [4-qubit dimer circuit, Jordan–Wigner (OpenQASM 3)](../../assets/generated/chemistry-materials/hubbard-dimer-jw.qasm)
- [4-qubit dimer circuit, Bravyi–Kitaev (OpenQASM 3)](../../assets/generated/chemistry-materials/hubbard-dimer-bk.qasm)
- [2D Fermi–Hubbard JW vs. BK logical scaling CSV](../../assets/generated/chemistry-materials/logical-scaling.csv)
- [QDK surface-code Pareto frontier CSV](../../assets/generated/chemistry-materials/surface-code.csv)
- [Full QDK surface-code report JSON](../../assets/generated/chemistry-materials/surface-code.json)
- [Verified benchmark summary JSON](../../assets/generated/chemistry-materials/summary.json)
