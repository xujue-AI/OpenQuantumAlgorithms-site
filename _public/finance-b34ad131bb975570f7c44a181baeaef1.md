---
title: "Quantitative finance: option pricing and Value-at-Risk"
description: "End-to-end quantum Monte Carlo European call pricing and Value-at-Risk using explicit Gray-code distribution loading, reversible comparators, coherent QAE, and QDK surface-code resource analysis."
downloads:
  - file: ../notebooks/quantitative_finance.ipynb
    title: "Executable quantitative finance notebook"
  - file: ../assets/generated/finance/option-pricing-n3-m4.qasm
    title: "8-qubit option-pricing QAE circuit (OpenQASM 3)"
  - file: ../assets/generated/finance/option-pricing-iqae-k7.qasm
    title: "4-qubit Iterative QAE k=7 circuit (OpenQASM 3)"
---

## Motivation and intuition

Derivative pricing and portfolio risk measurement rely heavily on Monte Carlo simulation: draw $M_{\rm MC}$ independent paths from a stochastic market model, evaluate a discounted payoff or loss indicator on each path, and average the outcomes. Because the standard error of classical Monte Carlo decays as $\sigma_f / \sqrt{M_{\rm MC}}$, achieving additive pricing accuracy $\epsilon$ requires $M_{\rm MC} = O(\sigma_f^2 / \epsilon^2)$ samples.

Quantum Amplitude Estimation (QAE) {cite:p}`fin_bhmt_2002,fin_montanaro_2015` replaces random sampling with coherent Grover-like phase rotations, reducing the asymptotic query complexity from $O(1/\epsilon^2)$ classical samples to $O(1/\epsilon)$ coherent invocations of a state-preparation circuit $\mathcal{A}$ {cite:p}`fin_woerner_egger_2019,fin_stamatopoulos_2020`. Yet asymptotic query speedups hide critical end-to-end engineering costs: loading the probability distribution into quantum amplitudes, computing nonlinear payoffs or risk thresholds reversibly, uncomputing every ancilla cleanly, controlling $\mathcal{A}$ and $\mathcal{A}^\dagger$ inside Grover iterates, and synthesizing thousands of arbitrary-angle rotations into fault-tolerant Clifford+T gates {cite:p}`fin_chakrabarti_2021,fin_dalzell_survey_2025`.

:::{note} Implemented scope
This chapter constructs the complete European call option-pricing, Value-at-Risk (VaR), and Conditional Value-at-Risk (CVaR) pipeline strictly from elementary quantum gates—with zero `StatePreparation` or `UnitaryGate` shortcuts. It builds an exact Gray-code `RY`/`CX` log-normal distribution loader scalable up to $n = 8$ price qubits, both an exact $O(2^n)$ UCRY payoff and an explicit **$O(n)$ piecewise-linear call payoff** {cite:p}`fin_stamatopoulos_2020`, a reversible ripple-borrow comparator (`X`, `CX`, `CCX`) with full ancilla uncomputation for **VaR and exact CVaR (Expected Shortfall)**, coherent 8-qubit QAE, and **Iterative QAE (IQAE)** {cite:p}`fin_grinko_iqae_2021` on 4 logical qubits with 99% Clopper–Pearson confidence intervals. Compiled logical scaling spans $n \in \{2,\dots,8\}$ and $m \in \{3,\dots,6\}$, accompanied by matched Microsoft QDK 1.34.0 `qdk.qre` rotated surface-code physical resource estimates comparing Coherent QAE ($8$ logical qubits, $m = 4$) directly against IQAE ($4$ logical qubits, $k = 7$) on the exact same European call benchmark.
:::

## Problem contract and Black–Scholes benchmark

### Market model and continuous reference

Under risk-neutral geometric Brownian motion (the Black–Scholes model) {cite:p}`fin_black_scholes_1973`, an asset with spot price $S_0$, risk-free rate $r$, volatility $\sigma$, and maturity $T$ has log-normal terminal price

$$
S_T = S_0 \exp\!\left(\left(r - \frac{1}{2}\sigma^2\right)T + \sigma\sqrt{T}\, Z\right), \qquad Z \sim \mathcal{N}(0, 1).
$$

For a European call option with strike $K$, the exact continuous no-arbitrage price is

$$
C_{\rm BS} = e^{-rT}\mathbb{E}\!\left[\max(0, S_T - K)\right] = S_0 \Phi(d_1) - K e^{-rT}\Phi(d_2),
$$

where $d_{1,2} = \frac{\ln(S_0/K) + (r \pm \frac{1}{2}\sigma^2)T}{\sigma\sqrt{T}}$ and $\Phi$ is the standard normal CDF. Similarly, the continuous $\alpha$-Value-at-Risk ($\alpha$-VaR) price threshold $K_{{\rm VaR},\alpha}$ satisfies $\Pr(S_T \le K_{{\rm VaR},\alpha}) = 1 - \alpha$, i.e., $K_{{\rm VaR},\alpha} = S_0 \exp((r - \frac{1}{2}\sigma^2)T + \sigma\sqrt{T}\,\Phi^{-1}(1-\alpha))$.

Our canonical benchmark uses an at-the-money contract:

- Spot $S_0 = 100\text{ USD}$, strike $K = 100\text{ USD}$, risk-free rate $r = 5\%$, volatility $\sigma = 20\%$, maturity $T = 1.0\text{ yr}$.
- Exact continuous Black–Scholes call price: **$C_{\rm BS} = 10.450584\text{ USD}$**.
- Exact continuous risk-neutral exercise probability: $\Pr(S_T \ge K) = \Phi(0.15) = 0.559618$.
- Exact continuous 95% VaR price threshold: $K_{\rm VaR, 0.95} = 74.1581\text{ USD}$ ($\Pr(S_T \le 74.16\text{ USD}) = 5\%$).

### Grid discretization and truncation bias

We truncate $Z \in [-z_{\max}, +z_{\max}]$ with $z_{\max} = 3.0$ (capturing $99.73\%$ of probability mass) and partition $[-z_{\max}, z_{\max}]$ into $2^n$ uniform log-price bins with edges $z_x$, centers $\bar{z}_x = \frac{1}{2}(z_x + z_{x+1})$, prices $S_T(x) = S_0 \exp((r - \frac{1}{2}\sigma^2)T + \sigma\sqrt{T}\bar{z}_x)$, and exact truncated-normal bin probabilities

$$
p_x = \frac{\Phi(z_{x+1}) - \Phi(z_x)}{\Phi(z_{\max}) - \Phi(-z_{\max})}, \qquad x \in \{0, \dots, 2^n - 1\}.
$$

Normalizing the European call payoff by $S_{\max} - K$ (where $S_{\max} = S_T(2^n - 1)$) gives $\tilde{f}(x) = \frac{\max(0, S_T(x) - K)}{S_{\max} - K} \in [0, 1]$, with exact discrete expectation $a = \sum_{x=0}^{2^n-1} p_x \tilde{f}(x)$ and discrete call price $C_{\rm disc}(n) = e^{-rT}(S_{\max} - K)\, a$.

## Explicit elementary circuit architecture

### 1. Binary-tree log-normal distribution loader (zero `StatePreparation`)

To prepare $|\psi_p\rangle = \sum_{x=0}^{2^n-1} \sqrt{p_x}|x\rangle$ explicitly without opaque gates, we follow the Grover–Rudolph recursive binary split {cite:p}`fin_grover_rudolph_2002` from the most significant qubit $q_{n-1}$ down to $q_0$. At tree level $k \in \{0, \dots, n-1\}$, each prefix $b \in \{0, \dots, 2^k - 1\}$ splits its remaining probability mass into left ($P_{b,0}$) and right ($P_{b,1}$) halves, defining rotation angle $\theta_b = 2 \arcsin\sqrt{P_{b,1} / (P_{b,0} + P_{b,1})}$.

Rather than compiling multi-controlled rotations with extra ancillas, we decompose every level-$k$ uniformly controlled `RY` gate via the exact Möttönen et al. Gray-code Walsh–Hadamard network {cite:p}`fin_mottonen_2004`. Transforming target angles $\theta$ to multiplexed angles $\phi_j = 2^{-k} \sum_{i=0}^{2^k - 1} (-1)^{\operatorname{popcount}(i \mathbin{\&} g(j))} \theta_i$ (where $g(j) = j \oplus \lfloor j/2 \rfloor$ is the $j$-th reflected Gray code) implements the entire level using at most $2^k$ `RY` gates, $2^k$ `CX` gates, and **zero ancillas**. Across all $n$ levels, the loader uses at most $2^n - 1$ `RY` gates and $2^n - 2$ `CX` gates, and reproduces $p_x$ to $< 10^{-16}$ across $n \in \{2, \dots, 8\}$.

### 2. Exact European call payoff rotation and reversible VaR comparator

- **European call payoff (`CallPayoff`):** We apply a single $n$-controlled Gray-code uniformly controlled `RY` multiplexer onto an objective ancilla qubit $q_n$ with exact angles $\theta_x = 2 \arcsin\sqrt{\tilde{f}(x)}$ (`RY` and `CX` only). This maps

  $$
  \mathcal{A}|0\rangle^{\otimes(n+1)} = \sum_{x=0}^{2^n - 1} \sqrt{p_x}\, |x\rangle \left(\sqrt{1 - \tilde{f}(x)}|0\rangle + \sqrt{\tilde{f}(x)}|1\rangle\right),
  $$

  so measuring $q_n$ as $|1\rangle$ yields exact probability $a = \mathbb{E}_{\rm disc}[\tilde{f}(S_T)]$ with **zero linear-approximation bias** on the discrete grid.
- **VaR and digital-option threshold comparator (`Cmp`):** For tail-loss probability $\Pr(S_T \le K_{\rm VaR})$ (or digital call $\Pr(S_T \ge K)$), we implement an explicit reversible ripple-borrow integer comparator {cite:p}`fin_reentrant_cuccaro_2004` testing $[x < C]$ (with $C = x_{\rm VaR} + 1$ for $x \le x_{\rm VaR}$) using **only `X`, `CX`, and Toffoli (`CCX`) gates**. Starting from the lowest set bit $i_0$ of $C$, a forward borrow chain computes intermediate borrows into at most $n - 1$ clean work ancillas, XORs the final borrow bit into the objective flag, and then runs the exact inverse borrow chain to **uncompute every work ancilla cleanly back to $|0\rangle$**. Its gate count grows linearly as $O(n)$ Toffolis.

### 3. Coherent Quantum Amplitude Estimation (QAE)

Writing $a = \sin^2\theta_a$, we construct the exact amplitude-amplification iterate

$$
\mathcal{Q} = -\mathcal{A}\, S_0\, \mathcal{A}^\dagger\, S_\chi,
$$

where $S_\chi = Z_{\rm objective}$ reflects marked states, $S_0 = I - 2|0\dots 0\rangle\langle 0\dots 0|$ is decomposed via `X`/`H`/`MCX`, and the explicit global minus sign (`global_phase += pi`) is retained so controlled-$\mathcal{Q}$ carries eigenphases $\pm \theta_a / \pi$ {cite:p}`fin_bhmt_2002`. Standard QAE prepares $\mathcal{A}|0\rangle$, initializes $m$ estimation qubits in $|+\rangle^{\otimes m}$, applies explicitly repeated controlled-$\mathcal{Q}^{2^j}$ gates for $j = 0, \dots, m-1$, and finishes with an exact inverse QFT and $Z$-basis measurement. An integer outcome $y \in \{0, \dots, 2^m - 1\}$ decodes to

$$
\hat{a}(y) = \sin^2\!\left(\frac{\pi y}{2^m}\right), \qquad \widehat{C}(y) = e^{-rT}(S_{\max} - K)\, \hat{a}(y).
$$

With $M = 2^m$, BHMT Theorem 12 guarantees single-run probability at least $8/\pi^2 \approx 0.8106$ of satisfying

$$
\lvert \hat{a} - a \rvert \le \frac{2\pi \sqrt{a(1-a)}}{M} + \frac{\pi^2}{M^2}.
$$

Taking the median of $R = 15$ independent QAE runs reduces the ideal sampling failure bound below $0.5\%$ (exact binomial majority-tail bound $0.2968\%$).

## Small circuit and exact 8-qubit verification

### State-preparation operator $\mathcal{A}$ ($n = 3$)

For $n = 3$ price qubits ($8$ bins) plus $1$ payoff qubit, the complete state-preparation operator $\mathcal{A}$ consists of 6 `RY` and 6 `CX` gates for the log-normal loader followed by 8 `RY` and 8 `CX` gates for the exact call payoff:

![Explicit state-preparation operator A for n=3 log-normal loader and European call payoff](../assets/generated/finance/option-pricing-circuit.svg)

### Exact 8-qubit QAE simulation and discretization convergence

Simulating the full 8-qubit option-pricing QAE circuit ($n = 3, m = 4$, 15 controlled-$\mathcal{Q}$ calls) yields:

- **Exact discrete grid expectation:** $a = 0.15137549$, giving exact discrete call price **$C_{\rm disc}(3) = 10.683417\text{ USD}$**.
- **Exact QAE spectrum match:** the simulated 16-bin phase distribution agrees with the closed-form analytic QPE mixture to **$2.14 \times 10^{-14}$**.
- **Sharp estimation peaks:** outcomes $y \in \{2, 14\}$ capture **$99.603\%$** combined probability and decode to $\hat{a} = \sin^2(\pi/8) = 0.146447$, yielding estimated call price **$10.335559\text{ USD}$** (within $0.348\text{ USD}$ of $C_{\rm disc}(3)$ and $0.115\text{ USD}$ of continuous $C_{\rm BS} = 10.450584\text{ USD}$).
- **Verified VaR comparator & 9-qubit VaR QAE:** marking tail bins $x \le 1$ ($S_T \le 70.82\text{ USD}$, exact discrete tail probability $6.5635\%$) uses one work ancilla that returns to $|0\rangle$ with probability $1.000000000000000$; its 9-qubit QAE spectrum ($m = 4$) matches the analytic QPE mixture to $9.96 \times 10^{-14}$.

![Discretized log-normal price grid with call payoff and exact 8-qubit QAE phase distribution](../assets/generated/finance/payoff-and-qae-distribution.svg)

Increasing the price-register width $n \in \{3, 4, 5, 6, 8\}$ verifies exact binary-tree state loading across all sizes and separates **bin-width discretization error** from **domain-truncation bias**:

| Price Qubits $n$ | Bins $2^n$ | Discrete Call Price (USD) | Error vs. Black–Scholes (USD) | Loader Max Prob. Error | Loader `RY` / `CX` Gates |
|---:|---:|---:|---:|---:|---:|
| 3 | 8 | 10.683417 | 0.232834 | $6.94 \times 10^{-17}$ | 6 / 6 |
| 4 | 16 | 10.368939 | 0.081644 | $1.39 \times 10^{-16}$ | 14 / 14 |
| 5 | 32 | 10.371267 | 0.079317 | $1.25 \times 10^{-16}$ | 29 / 30 |
| 6 | 64 | 10.352440 | 0.098144 | $1.04 \times 10^{-16}$ | 56 / 62 |
| 8 | 256 | 10.351489 | 0.099095 | $8.50 \times 10^{-17}$ | 222 / 254 |

Notice that as $n$ increases from $3$ to $8$, the discrete price converges smoothly to $10.3515\text{ USD}$—leaving a fixed $0.099\text{ USD}$ residual relative to continuous $C_{\rm BS} = 10.4506\text{ USD}$. That residual is the exact right-tail truncation bias from cutting off $Z > 3.0$ ($0.135\%$ probability mass in the skewed log-normal upside tail). Driving total pricing bias below $0.01\text{ USD}$ requires widening $z_{\max}$ alongside increasing $n$.

(explorer-finance)=
## Interactive exploration: option pricing & amplitude estimation

Adjust the strike price $K$, volatility $\sigma$, and QAE phase qubits $m$ below to see how discretized log-normal pricing compares against exact Black–Scholes and how classical Monte Carlo shot counts scale versus QAE queries.

::::{div}
:class: explorer-frame

```{iframe} /OpenQuantumAlgorithms-site/interactive/finance-ae.html
:width: 100%
:title: Quantum option pricing and amplitude estimation explorer
```

::::

## Classical Monte Carlo vs. QAE scaling and honest end-to-end caveats

For the discretized European call benchmark ($\sigma_f^2 = \operatorname{Var}(e^{-rT}\max(0, S_T - K))$), comparing 99%-confidence classical Monte Carlo sample counts against coherent QAE $\mathcal{A}$-oracle queries across target pricing tolerances $\epsilon$ illustrates the quadratic query speedup:

| Target Price Error $\epsilon$ (USD) | Classical MC (CLT, 99%) | Classical MC (Hoeffding, 99%) | QAE Precision Bits $m$ | Single-Run $\mathcal{A}$-Queries | 15-Run Median $\mathcal{A}$-Queries |
|---:|---:|---:|---:|---:|---:|
| 2.00 | 359 | 3,299 | 7 | 255 | 3,825 |
| 1.00 | 1,436 | 13,196 | 8 | 511 | 7,665 |
| 0.50 | 5,743 | 52,781 | 9 | 1,023 | 15,345 |
| 0.25 | 22,970 | 211,124 | 10 | 2,047 | 30,705 |
| 0.10 | 143,562 | 1,319,524 | 11 | 4,095 | 61,425 |
| 0.05 | 574,246 | 5,278,096 | 12 | 8,191 | 122,865 |
| 0.01 | 14,356,129 | 131,952,387 | 14 | 32,767 | 491,505 |

### Why query crossover does not imply immediate wall-clock advantage

Even though 15-run median QAE crosses below classical CLT Monte Carlo in oracle-query count around $\epsilon \approx 0.20\text{ USD}$ and beats it by **29×** in queries at $\epsilon = 0.01\text{ USD}$ ($4.9 \times 10^5$ vs. $1.44 \times 10^7$), end-to-end financial advantage faces four substantial constant-factor barriers {cite:p}`fin_stamatopoulos_2020,fin_chakrabarti_2021,fin_dalzell_survey_2025`:

1. **Distribution-loading cost:** Exact arbitrary-distribution loading via binary-tree UCRY grows as $O(2^n)$ gates. For realistic high-dimensional or path-dependent derivatives, this must be replaced by structured parametric/quantum-walk or reparameterization loaders (e.g., coherent Gaussian sums or quantum arithmetic) whose gate depth still adds hundreds to thousands of Toffolis per path step.
2. **Controlled-$\mathcal{A}$ and $\mathcal{A}^\dagger$ depth:** Every Grover iterate applies both $\mathcal{A}^\dagger$ and $\mathcal{A}$ coherently, plus a multi-controlled reflection $S_0$; controlling $\mathcal{Q}$ adds additional decomposition overhead.
3. **Fault-tolerant T-gate synthesis and clock speed:** Classical Monte Carlo evaluates millions of paths per second on CPUs/GPUs using 64-bit floating-point arithmetic, whereas each surface-code logical T gate takes microseconds. Chakrabarti et al. {cite:p}`fin_chakrabarti_2021` estimate that achieving practical quantum advantage on multi-asset autocallable derivatives requires thousands of logical qubits and logical T-gate rates of $10^7\text{--}10^8\text{ Hz}$—far beyond near-term hardware.
4. **Classical variance reduction and closed forms:** Single-asset European options have an analytical Black–Scholes formula, and multi-asset derivatives benefit from classical quasi-Monte Carlo (Sobol sequences) and control variates that shrink classical prefactors dramatically.

### Executed algorithmic upgrades: $O(n)$ piecewise-linear payoffs, exact CVaR, and Iterative QAE

#### 1. Explicit $O(n)$ piecewise-linear call payoff (Stamatopoulos et al. 2020)

For large $n$, an exact Gray-code UCRY payoff requires $2^n$ `RY` and $2^n$ `CX` gates. Following Stamatopoulos et al. {cite:p}`fin_stamatopoulos_2020`, we combine our $O(n)$-Toffoli reversible comparator $f = [x \ge k_{\rm strike}]$ with flag-controlled linear `RY` rotations over the individual price bits $x_0, \dots, x_{n-1}$ using small-angle rescaling $c_{\rm approx} \in (0, 1)$, cleanly uncomputing both the comparator flag and all comparator work ancillas back to $\lvert 0\rangle$:

$$
P_{\rm pl}(1 \vert x) = \sin^2\!\left(\frac{\pi}{4} + c_{\rm approx}\!\left(\tilde{f}_{\rm pl}(x) - \frac{1}{2}\right)\right) = \frac{1}{2} + c_{\rm approx}\!\left(\tilde{f}_{\rm pl}(x) - \frac{1}{2}\right) + O(c_{\rm approx}^3),
$$

where $\tilde{f}_{\rm pl}(x) = \max(0, x - k_{\rm strike}) / ((2^n - 1) - k_{\rm strike})$. Exhaustive statevector verification at $n = 4$ matches the exact $\sin^2$ law to $< 5.6 \times 10^{-16}$ with zero ancilla leakage, and sweeping $c_{\rm approx} \in \{0.50, 0.25, 0.10, 0.05\}$ shrinks the decoded Taylor bias cleanly as $O(c_{\rm approx}^2)$ ($0.01427 \to 0.00360 \to 0.00058 \to 0.00014$, a $4\times$ drop per halving of $c_{\rm approx}$) in exchange for a $1/c_{\rm approx}$ sensitivity factor in QAE.

Compiling both payoff encoders into `ROTATION_BASIS` across $n \in \{3,\dots,8\}$ demonstrates concretely how linear $O(n)$ scaling overtakes $O(2^n)$ exact UCRY:

| Price Qubits $n$ | Exact UCRY `RY` ($2^n$) | Piecewise-Linear `RY` ($2n+3$) | Exact UCRY Total Ops | Piecewise-Linear Total Ops | Exact UCRY T-Proxy ($18 R_Y$) | Piecewise-Linear T-Proxy ($18 R_Y + 7\,\text{CCX}$) |
|---:|---:|---:|---:|---:|---:|---:|
| 3 | 8 | 9 | 16 | 30 | 144 | 162 |
| 4 | 16 | 11 | 32 | 36 | 288 | 198 |
| 5 | 32 | 13 | 64 | 252 | 576 | 332 |
| 6 | 64 | 15 | 128 | 258 | 1,152 | 368 |
| 7 | 128 | 17 | 256 | 380 | 2,304 | 460 |
| 8 | 256 | **19** | 512 | **386** | 4,608 | **496** |

Arbitrary `RY` counts and fault-tolerant T-equivalent proxies already cross over at **$n = 4$**, reaching a **$13.5\times$ rotation reduction** ($19$ vs. $256$) and **$9.3\times$ T-proxy reduction** ($496$ vs. $4{,}608$) at $n = 8$, where even raw compiled total logical operations cross strictly below exact UCRY ($386$ vs. $512$).

#### 2. Exact Conditional Value-at-Risk (CVaR / Expected Shortfall)

Whereas VaR reports only the tail quantile $K_{{\rm VaR},\alpha}$, regulators and portfolio managers require **Conditional Value-at-Risk** (Expected Shortfall), the expected terminal value conditioned on falling in the tail:

$$
\operatorname{CVaR}_\alpha(S_T) = \mathbb{E}\!\left[S_T \;\middle\vert\; S_T \le K_{{\rm VaR},\alpha}\right] = \frac{\mathbb{E}\!\left[S_T \cdot \mathbf{1}_{S_T \le K_{{\rm VaR},\alpha}}\right]}{\Pr(S_T \le K_{{\rm VaR},\alpha})}.
$$

For risk-neutral log-normal dynamics, integrating the truncated tail analytically yields the closed-form continuous benchmark

$$
\operatorname{CVaR}_\alpha^{\rm cont} = \frac{S_0 e^{rT}\,\Phi\!\left(\Phi^{-1}(1 - \alpha) - \sigma\sqrt{T}\right)}{1 - \alpha} = 68.3945\text{ USD} \quad (\alpha = 0.95),
$$

corresponding to an expected tail loss of $31.6055\text{ USD}$ below $S_0 = 100\text{ USD}$. Our explicit elementary-gate operator $\mathcal{A}_{\rm CVaR}$ combines the Gray-code log-normal loader, the reversible comparator $f = [x \le x_{\rm VaR}]$, and a flag-controlled payoff rotation onto an objective qubit so that $P(f = 1)$ gives the VaR denominator and $S_{\rm scale}\, P(\text{obj} = 1)$ gives the exact CVaR numerator (with all comparator work ancillas cleanly uncomputed to $\lvert 0\rangle$). Statevector verification across $n \in \{3, 4, 5, 6\}$ (up to 12 qubits) matches exact discrete CVaR to **$< 3 \times 10^{-14}$** (`$69.1831`, `$70.1435`, `$68.2397`, `$68.3040` vs. continuous `$68.3945`, and `$68.8541` at $n = 8$ without dense simulation, leaving a $0.46\text{ USD}$ left-tail truncation residual from cutting off $Z < -3.0$).

#### 3. Iterative QAE (IQAE) with Clopper–Pearson bounds

To eliminate the $m$-qubit phase register, controlled-$\mathcal{Q}$, and inverse QFT entirely, we implement **Iterative QAE** {cite:p}`fin_grinko_iqae_2021` on the exact same 4-qubit ($n = 3$) European call state-preparation operator $\mathcal{A}$. Running uncontrolled Grover powers $\mathcal{Q}^k \mathcal{A}\lvert 0\rangle$ (`shots_per_round = 100`, target $\varepsilon_a = 0.01$, $99\%$ confidence) visits the adaptive schedule $k \in \{0, 1, 3, 7\}$ ($300, 100, 100, 100$ shots respectively; $600$ total shots, $1{,}100$ total $\mathcal{Q}$-calls), producing the rigorous 99% Clopper–Pearson price estimate **$10.5827 \pm 0.5737\text{ USD}$** (enclosing the exact discrete price $10.6834\text{ USD}$ with absolute error $0.1007\text{ USD}$—a **$22\times$ tighter certified interval** than Coherent QAE $m = 4$'s $12.65\text{ USD}$ BHMT bound, on **half the logical qubits**!).

![O(n) piecewise-linear vs O(2^n) UCRY payoff scaling, Coherent QAE vs IQAE QDK surface-code comparison, and 95% CVaR convergence](../assets/generated/finance/piecewise-cvar-and-iqae.svg)

## Compiled logical scaling and QDK surface-code resource estimates

### Logical gate scaling across $n \in \{2,\dots,6\}$ and $m \in \{3,\dots,6\}$

Compiling the explicit lowered option-pricing QAE circuits (distribution loader + payoff encoder + controlled Grover iterates + inverse QFT + measurements) into `ROTATION_BASIS` yields exact logical counts without simulating registers above 8 qubits:

| $n$ | $m$ | Logical Qubits | $Q$-Calls | `CX` | `RZ + RY + RX` | `T + Tdg` | Total Logical Ops | BHMT Price Bound (USD) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 4 | 7 | 15 | 2,289 | 1,270 | 1,725 | 5,506 | 11.54 |
| 3 | 3 | 7 | 7 | 2,396 | 1,241 | 1,876 | 5,753 | 30.75 |
| 3 | 4 | 8 | 15 | 5,117 | 2,642 | 4,020 | 12,286 | 12.65 |
| 3 | 6 | 10 | 63 | 21,410 | 11,021 | 16,884 | 51,412 | 2.65 |
| 4 | 4 | 9 | 15 | 11,733 | 6,525 | 9,225 | 28,530 | 13.28 |
| 5 | 4 | 10 | 15 | 25,445 | 15,865 | 19,365 | 62,322 | 13.66 |
| 6 | 4 | 11 | 15 | 45,369 | 27,719 | 34,830 | 110,255 | 13.84 |
| 6 | 6 | 13 | 63 | 190,110 | 116,066 | 146,286 | 462,245 | 2.87 |

Notice the clear two-axis scaling visible in the right panel below: total logical operations double with each extra estimation qubit $m$ (via $2^m - 1$ Grover iterates) and roughly double with each extra price qubit $n$ (because our exact Gray-code loader and payoff UCRY scale as $O(2^n)$).

![Classical Monte Carlo vs QAE query complexity and compiled QAE logical gate scaling](../assets/generated/finance/mc-vs-qae-scaling.svg)

### QDK `qdk.qre` surface-code physical estimates: Coherent QAE ($m = 4$) vs. IQAE ($k = 7$)

We estimate both the complete decomposed 8-qubit Coherent QAE circuit (`option-pricing-n3-m4.qasm`, 12,258 primitive operations, **1,355 arbitrary rotations**, 15 controlled-$\mathcal{Q}$ iterates + inverse QFT) and the deepest 4-qubit Iterative QAE circuit (`option-pricing-iqae-k7.qasm`, 659 primitive operations, **270 arbitrary rotations**, 7 uncontrolled-$\mathcal{Q}$ iterates, zero QFT) with Microsoft QDK 1.34.0 `qdk.qre` under an identical budget: $R = 15$ serial executions (meeting the $0.5\%$ ideal median sampling failure bound $0.2968\%$), $0.5\%$ modeled physical failure across all 15 runs ($0.0333\%$ per run), and per-execution synthesis-model allowance $\epsilon_{\rm syn} = 10^{-4}$ (yielding 18 T states/rotation for Coherent QAE and 17 T states/rotation for IQAE $k = 7$).

| Workload (Logical Qubits) | Physical Error $p$ | Pareto Choice | Data Distance $d$ | Peak Physical Qubits | 1-Run Runtime (ms) | 15-Run Serial Runtime (s) | Space-Time Proxy (qubit-s) | Total Failure Bound |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Coherent QAE $m=4$ (8q) | $10^{-3}$ | Fewest qubits | 25 | 297,425 | 757.35 | 11.360 | 3,378,822 | $0.404\%$ |
| IQAE $k=7$ (4q) | $10^{-3}$ | Fewest qubits | 25 | **126,575** | **103.25** | **1.549** | **196,033** | $0.684\%$ |
| Coherent QAE $m=4$ (8q) | $10^{-3}$ | Shortest runtime | 15 | 463,765 | 454.41 | 6.816 | 3,161,092 | $0.745\%$ |
| IQAE $k=7$ (4q) | $10^{-3}$ | Shortest runtime | 13 | 510,621 | **53.69** | **0.805** | **411,229** | $0.725\%$ |
| Coherent QAE $m=4$ (8q) | $10^{-4}$ | Fewest qubits | 11 | 21,545 | 333.23 | 4.999 | 107,693 | $0.391\%$ |
| IQAE $k=7$ (4q) | $10^{-4}$ | Fewest qubits | 17 | **20,295** | **70.21** | **1.053** | **21,374** | $0.312\%$ |
| Coherent QAE $m=4$ (8q) | $10^{-4}$ | Shortest runtime | 7 | 27,645 | 212.06 | 3.181 | 87,935 | $0.732\%$ |
| IQAE $k=7$ (4q) | $10^{-4}$ | Shortest runtime | 7 | 30,555 | **28.91** | **0.434** | **13,250** | $0.340\%$ |

Eliminating the 4-qubit phase register, controlled-$\mathcal{Q}$, and inverse QFT cuts arbitrary rotations by **$5.0\times$** ($270$ vs. $1{,}355$). At $p = 10^{-3}$ (min-Q Pareto point), IQAE $k = 7$ slashes physical qubits by **$2.35\times$** ($126{,}575$ vs. $297{,}425$) and serial runtime by **$7.34\times$** ($1.549\text{ s}$ vs. $11.360\text{ s}$)—a **$17.2\times$ reduction in space-time volume**! At $p = 10^{-4}$, IQAE $k = 7$ cuts min-Q runtime by **$4.75\times$** ($1.053\text{ s}$ vs. $4.999\text{ s}$) and min-T runtime by **$7.34\times$** ($0.434\text{ s}$ vs. $3.181\text{ s}$). Even after these large IQAE savings, fault-tolerant overhead remains substantial relative to millisecond CPU Monte Carlo for a single-asset call—confirming why multi-asset path-dependent derivatives and low-depth loaders remain essential for practical financial advantage.

### Explicit exclusions and modeling caveats

These projections are **conditional mean-fit surface-code models** using 100 ns gate time and 500 ns measurement time. They explicitly **exclude**:

- Classical parameter calibration, Gray-code angle precomputation, and circuit transpilation,
- Fresh logical-zero initialization/reset between serial executions and classical median / Clopper–Pearson post-processing,
- Concrete per-angle Clifford+T synthesis sequences (QDK's PSSPC model provides an expected linear fit for random angles rather than a certified synthesis error bound on the QAE phase law),
- Classical decoder, control, and communication latencies beyond the rotated surface-code and round-based magic-state factory models.

## Verification and formalization

The pytest suite `tests/test_finance.py` independently verifies:

- The closed-form continuous Black–Scholes call price ($10.450583572185565$), put-call lower bound, and exact analytical continuous 95% CVaR ($68.3945\text{ USD}$),
- Exact statevector probabilities $|\langle x|\psi_p\rangle|^2 = p_x$ to $< 10^{-14}$ for the pure `RY`/`CX` Gray-code log-normal loader across $n \in \{2, 3, 4, 6, 8\}$,
- Exhaustive truth-table permutation and full clean-ancilla uncomputation for the `X`/`CX`/`CCX` reversible threshold comparator (`<`, `<=`, `>=`) across all $n \in \{1, 2, 3, 4\}$, all thresholds, and both incoming flag values,
- Exact statevector verification of the $O(n)$ piecewise-linear call payoff (`< 1e-13`), $O(c_{\rm approx}^2)$ Taylor bias scaling, and concrete gate-count crossover below $O(2^n)$ exact UCRY by $n = 6\text{--}8$,
- Exact discrete call payoff amplitude, VaR tail probability, and exact elementary-gate CVaR statevector verification (`< 1e-12`) across $n \in \{3, 4, 5, 6\}$ with clean ancilla uncomputation,
- Exact 8-qubit QAE distribution agreement with the analytic QPE mixture ($< 10^{-12}$), Iterative QAE (Grinko et al. 2021) 99% Clopper–Pearson coverage, and QDK `qdk.qre` surface-code verification proving IQAE $k = 7$ beats Coherent QAE $m = 4$ in both physical qubits and runtime.

**Formalization status:** All checks are bounded numerical and structural tests; **no formal proof (Lean or Coq/Rocq) is integrated** for this pipeline or its physical compilation.

## Reproduce and downloads

From a project checkout using the pinned environment:

```bash
python scripts/generate_finance.py
python -m pytest tests/test_finance.py
```

- [Executable notebook](../notebooks/quantitative_finance.ipynb)
- [8-qubit option-pricing QAE circuit (OpenQASM 3)](../assets/generated/finance/option-pricing-n3-m4.qasm)
- [4-qubit Iterative QAE k=7 circuit (OpenQASM 3)](../assets/generated/finance/option-pricing-iqae-k7.qasm)
- [Compiled logical scaling CSV ($n=2..6, m=3..6$)](../assets/generated/finance/logical-scaling.csv)
- [QDK surface-code Pareto frontier CSV](../assets/generated/finance/surface-code.csv)
- [Full QDK surface-code report JSON](../assets/generated/finance/surface-code.json)
- [Verified benchmark summary JSON](../assets/generated/finance/summary.json)
