---
title: "Cryptography beyond factoring: DLP, ECDLP, symmetric cryptanalysis, and lattices"
description: "Shor's 2D QFT for finite-field and elliptic-curve discrete logarithms, reversible Feistel–Grover (Q1) and Kuwakado–Morii Simon (Q2) cryptanalysis with QDK surface-code estimates, and concrete LWE LLL/Babai/Kannan and BKZ-beta quantum sieving analysis."
downloads:
  - file: ../../notebooks/cryptography_beyond_factoring.ipynb
    title: "Executable cryptography notebook"
  - file: ../../assets/generated/cryptography/feistel-grover.qasm
    title: "Feistel–Grover (Q1) OpenQASM 3 circuit"
  - file: ../../assets/generated/cryptography/km-feistel-simon.qasm
    title: "Kuwakado–Morii 3-round Feistel Simon (Q2) OpenQASM 3 circuit"
---

## Motivation and intuition

Integer factoring is only one pillar of deployed public-key cryptography. Diffie–Hellman key exchange, DSA, and elliptic-curve digital signatures (ECDSA, Ed25519) rely instead on the **discrete logarithm problem (DLP)** in finite fields $\mathbb{F}_p^\times$ and elliptic-curve groups $E(\mathbb{F}_p)$, while symmetric ciphers (AES, ChaCha20) and cryptographic hashes (SHA-256) rely on unstructured key search and collision resistance.

Shor's 1997 paper already solved finite-field DLP in polynomial time using a **two-dimensional quantum Fourier transform (2D QFT)** over a hidden Abelian subgroup {cite:p}`crypto_shor1997`, and Proos and Zalka adapted the same group-law reduction to elliptic curves {cite:p}`crypto_proos_zalka2003`. Remarkably, in fault-tolerant gate counts, breaking 256-bit elliptic-curve cryptography requires *fewer* logical qubits than breaking 2048-bit RSA {cite:p}`crypto_roetteler2017,crypto_haner2020`. By contrast, symmetric primitives expose a sharp distinction between **classical-query ($Q_1$)** and **superposition-query ($Q_2$)** threat models: under $Q_1$ access, Grover's algorithm offers at most a quadratic query speedup whose serial depth penalty under NIST's `MAXDEPTH` constraints dramatically reduces the effective threat to 128-bit and 256-bit keys {cite:p}`crypto_grassl2016,crypto_jaques2020,crypto_nist_pqc2016`; under $Q_2$ superposition oracle access, Kuwakado and Morii showed that Simon's algorithm exponentially breaks 3-round Feistel ciphers in $O(n)$ queries {cite:p}`qf_kuwakado_morii2010,qf_kaplan2016`. Finally, post-quantum **lattice schemes** (ML-KEM / LWE and SIS) avoid Abelian hidden-subgroup structure altogether; the best known quantum attacks provide at most a modest polynomial improvement inside exponential BKZ lattice sieving that largely vanishes under realistic circuit-model QRAM costs {cite:p}`crypto_regev2009,crypto_albrecht2020,crypto_fips203,survey2025`.

```{note}
Implementation status

All quantum circuits in `src/openquantum/cryptography.py`—finite-field DLP over $\mathbb{F}_5^\times$ and $\mathbb{F}_7^\times$, toy ECDLP over $E(\mathbb{F}_5)$, an 11-qubit reversible 2-round 4-bit Feistel–Grover ($Q_1$) key search, and a **13-qubit reversible Kuwakado–Morii Simon ($Q_2$) attack on a 3-round nonlinear Feistel cipher**—are assembled from explicit elementary gates (`H`, `X`, `CX`, `CCX`, `CP`, `SWAP`) with zero opaque unitaries. Both symmetric-cryptanalysis circuits compile to exact Clifford+T with full ancilla uncomputation and receive real Microsoft QDK rotated surface-code physical estimates below. In addition, the module provides exact pure-Python/NumPy **LLL lattice reduction, Babai nearest-plane, and Kannan embedding** solvers on concrete LWE instances together with a quantitative **BKZ-$\beta$ sieving security model** for FIPS 203 ML-KEM parameters.
```

## Discrete logarithm problem (DLP) via Shor's 2D QFT

### Problem contract and algorithm

Given a prime modulus $p$, a generator $g \in \mathbb{F}_p^\times$ of known order $r$, and a target $h \equiv g^x \pmod p$, the discrete logarithm problem asks for the unique secret exponent $x \in \{0, \ldots, r-1\}$.

Prepare two $t$-qubit exponent registers `a` and `b` in uniform superposition over $\{0, \ldots, Q-1\}$ ($Q = 2^t$) and a target register `w` of $m = \lceil\log_2 p\rceil$ qubits initialized to the multiplicative identity $\lvert 1\rangle$. Using controlled modular multiplications by $g^{2^j} \bmod p$ and $(h^{-1})^{2^j} \bmod p$, compute

$$\frac{1}{Q}\sum_{a=0}^{Q-1}\sum_{b=0}^{Q-1} \lvert a\rangle \lvert b\rangle \lvert g^a h^{-b} \bmod p\rangle.$$

Every pair $(a, b)$ mapping to the same group element $g^c \bmod p$ satisfies the linear congruence $a - x b \equiv c \pmod r$. Applying an explicit inverse QFT independently to `a` and `b` concentrates measurement probability onto the **two-dimensional Fourier ridge**

$$\frac{s}{Q} \approx -\frac{x k}{Q} \pmod 1 \quad \Longleftrightarrow \quad s \equiv -x k \pmod r \text{ when } r \mid Q.$$

When $r$ divides $Q$, the interference is exact: only the $r$ grid points $(k, s) = \bigl((Q/r)j,\, (Q/r)(-xj \bmod r)\bigr)$ for $j \in \{0, \ldots, r-1\}$ carry nonzero amplitude, each with probability $1/r$. Whenever $\gcd(j, r) = 1$ (probability $\varphi(r)/r$), classical modular inversion recovers $x \equiv -u \cdot j^{-1} \pmod r$ immediately; even when $d = \gcd(j, r) > 1$ is small, checking the $d$ lifts modulo $r$ against $g^x \equiv h \pmod p$ recovers $x$ cleanly. When $r \nmid Q$, spectral leakage spreads probability around the rational peaks $(j/r, (-xj\bmod r)/r)$, and classical nearest-grid rounding $(j, u) = \bigl(\operatorname{round}(rk/Q),\, \operatorname{round}(rs/Q)\bigr) \bmod r$ (checking $\pm 1$ neighbors when needed) recovers $x$ and verifies $g^x \equiv h \pmod p$.

### Reversible permutation arithmetic and worked examples

For our small finite-field demonstrations, each controlled modular multiplication $y \mapsto c y \bmod p$ is factored into disjoint cycles and compiled into elementary controlled state transpositions using `X`, `CX`, and exact Toffoli v-chains (`CCX` with one clean work ancilla returned to $\lvert 0\rangle$). We simulate two complementary instances:

1. **Power-of-two order ($p=5, g=2, r=4, x=3 \implies h=3, t=2, Q=4$, 8 qubits):** Because $r = Q = 4$, probability concentrates strictly on the four diagonal ridge points $(0,0), (1,1), (2,2), (3,3)$ obeying $s \equiv -3k \equiv k \pmod 4$, each with exact probability $1/4$ (maximum discrepancy $3.33\times 10^{-16}$ against the independent 2D DFT). Strict coprime recovery succeeds with probability $1/2$ ($k \in \{1,3\}$), rising to $3/4$ when checking the two lifts of $k=2$.
2. **Non-power-of-two order ($p=7, g=3, r=6, x=2 \implies h=2, t=4, Q=16$, 12 qubits):** Because $6 \nmid 16$, finite-grid leakage appears around the six rational ridge peaks—for example $(k, s) = (3, 11)$ and $(13, 5)$, each carrying probability $0.07853$—matching the exact analytic finite Fourier sum to $5.27\times 10^{-16}$. Strict coprime rounding recovers $x=2$ with probability $25.91\%$, lift-assisted rounding recovers $x=2$ with probability $69.94\%$, and checking $\pm 1$ nearest-grid neighbors raises single-shot recovery to **82.94%**.

In both instances, the clean work ancilla returns to $\lvert 0\rangle$ with probability $1.000000000000$. For cryptographic moduli ($n \ge 2048$ bits), permutation cycle compilation is replaced by polynomial-size reversible modular adders and multipliers as in [Shor's factoring chapter](../shor.md), and short-exponent variants such as Ekerå–Håstad further reduce register widths {cite:p}`crypto_ekera_hastad2017`.

## Toy elliptic-curve DLP (ECDLP) and 256-bit scaling

### Group law verification and non-circular point encoding

An elliptic curve over a prime field $\mathbb{F}_p$ ($p > 3$) in short Weierstrass form is the smooth projective locus

$$E(\mathbb{F}_p) = \{(x, y) \in \mathbb{F}_p^2 : y^2 \equiv x^3 + a x + b \pmod p\} \cup \{\mathcal{O}\}, \qquad 4a^3 + 27b^2 \not\equiv 0 \pmod p.$$

Our module independently verifies the full Abelian group axioms—closure, identity $\mathcal{O}$, inverses, commutativity, associativity on all triples, and exact equality between affine chord-and-tangent addition and inversion-free homogeneous projective addition $(X:Y:Z)$—for both $E(\mathbb{F}_5): y^2 \equiv x^3 + x + 1 \pmod 5$ (cyclic order 9) and our primary runnable quantum instance:

$$E(\mathbb{F}_5): y^2 \equiv x^3 + 4x + 1 \pmod 5 \qquad (\lvert E(\mathbb{F}_5)\rvert = 8,\; P = (0, 1),\; k = 5 \implies Q = 5P = (1, 1)).$$

To ensure the discrete logarithm $k$ is **never leaked into the qubit representation**, the eight curve points are encoded on three qubits in strict lexicographic coordinate order depending only on the curve equation ($\lvert 000\rangle \leftrightarrow \mathcal{O}$, followed by the seven affine points sorted by $(x, y)$). Starting `ec` at $\lvert 000\rangle = \lvert\operatorname{code}(\mathcal{O})\rangle$, Shor's 2D QFT circuit computes $\lvert a\rangle\lvert b\rangle\lvert\operatorname{code}(aP - bQ)\rangle$ on 10 qubits ($t=3$ per exponent register, $3$ curve qubits, $1$ clean ancilla).

Exact statevector simulation reproduces the sharp eight-point ridge $s \equiv -5k \equiv 3k \pmod 8$, with probability $1/8$ on each of $(0,0), (1,3), (2,6), (3,1), (4,4), (5,7), (6,2), (7,5)$ and clean ancilla restoration ($P(0)=1.0$). Coprime outcomes $k \in \{1,3,5,7\}$ directly recover $k_{\text{secret}} = 5$ in a single shot (probability $1/2$), rising to $7/8 = 87.5\%$ with lift verification against $kP = Q$.

![2D QFT probability ridges for DLP mod 5, DLP mod 7, and toy ECDLP over F_5](../../assets/generated/cryptography/dlp-ridge.svg)

### Honest comparison with 256-bit cryptographic ECDLP resources

Our toy curve proves the exact **2D QFT group-law reduction** on explicit reversible gates, *not* cryptographic-scale projective point-addition arithmetic. At 256-bit cryptographic strength (such as NIST P-256), points are represented directly as field-coordinate registers $(x, y) \in \mathbb{F}_p^2$ and point addition is executed via reversible modular multiplication and Kaliski / binary-GCD inversion. Literature resource benchmarks illustrate why ECC is actually *more* vulnerable in logical qubit width than RSA-2048:

| Target problem | Arithmetic & oracle construction | Logical qubits | Toffoli / T-gate cost | Reference |
|---|---|---:|---:|---|
| Toy ECDLP ($E(\mathbb{F}_5)$, $r=8$) | Lexicographic permutation transpositions (this chapter; proves 2D QFT reduction only) | 10 | $O(10^2)$ Clifford+T | Implemented here |
| 256-bit ECDLP (P-256) | Reversible affine point addition with binary-GCD modular inversion | $\approx 2{,}330$ | $\approx 1.26 \times 10^{11}$ Toffolis | Roetteler et al. (2017) {cite:p}`crypto_roetteler2017` |
| 256-bit ECDLP (P-256) | Windowed point addition with improved modular inversion & carry circuits | $\approx 2{,}124$ | $\approx 1.38 \times 10^{10}$ Toffolis (depth-optimized) to $\approx 3.1 \times 10^{10}$ (width-optimized) | Häner et al. (2020) {cite:p}`crypto_haner2020` |
| 2048-bit RSA factoring | Windowed modular exponentiation (for contrast) | $\approx 6{,}189$ (width-optimized) to $\approx 20\text{M}$ physical | $\approx 2.7 \times 10^{9}$ Toffolis (with ~20M physical qubits, ~8 h) | Survey summary {cite:p}`survey2025` |

## Symmetric cryptanalysis: Grover search on a reversible Feistel cipher

### Explicit 2-round 4-bit Feistel cipher and full uncomputation

Unlike DLP or ECDLP, a block cipher provides no hidden Abelian subgroup under classical known-plaintext–ciphertext access ($Q_1$ model). The best generic quantum attack is [Grover search](../grover.md) over the key space $\{0,1\}^k$, where every single Grover oracle call must **reversibly encrypt the known plaintext**, check equality with the target ciphertext to kick back a $-1$ phase, and **completely uncompute the encryption rounds** so that all cipher state wires disentangle cleanly back to $\lvert 0\rangle$.

To demonstrate this full compute–check–uncompute pipeline without opaque black boxes, we construct a reversible **2-round 4-bit Feistel cipher** on 2-bit halves $(L_0, R_0)$ with 4-bit key $K = (K_1, K_2)$:

$$L_1 = L_0 \oplus F(R_0, K_1), \qquad R_1 = R_0, \qquad R_2 = R_1 \oplus F(L_1, K_2), \qquad L_2 = L_1,$$

with the explicit degree-2 nonlinear round function $F(x, rk) : \{0,1\}^2 \times \{0,1\}^2 \to \{0,1\}^2$:

$$F_0(x, rk) = rk_0 \oplus x_0 \oplus (x_1 \land rk_1) \oplus (x_0 \land x_1), \qquad F_1(x, rk) = rk_1 \oplus x_1 \oplus (x_0 \land x_1).$$

Each round executes in-place using only four `CX` and three `CCX` (Toffoli) gates and zero scratch qubits. Exhaustive verification over all $16\times 16 = 256$ plaintext–key pairs confirms three properties:

1. **Exact invertibility:** $D_K(E_K(P)) = P$ for every key $K$ and plaintext $P$.
2. **Unique key recovery:** For every fixed plaintext $P$, $K \mapsto E_K(P)$ is a bijection on $\{0,1\}^4$, so a single known pair $(P, C)$ marks a unique secret key $K^*$ among $N = 16$ candidates.
3. **Nonlinearity:** $F$ is non-affine in both data and round-key bits (requiring `CCX` Toffoli gates rather than pure linear `CX` gates).

Our complete **11-qubit Feistel–Grover circuit** consists of 4 key qubits `k[0..3]`, 4 Feistel data qubits `s[0..3]`, 2 clean work ancillas `a[0..1]` for exact Clifford+T Toffoli v-chains, and 1 phase-kickback ancilla `p[0]`. Inside every Grover iteration, the oracle loads $P$, executes Rounds 1 and 2, tests $s = C$ onto `p[0]` via a 4-controlled Toffoli v-chain, and runs Rounds 2 and 1 plus the plaintext load in reverse.

![Reversible 2-round 4-bit Feistel-Grover oracle showing compute, equality check, and complete uncomputation](../../assets/generated/cryptography/feistel-grover-circuit.svg)

### Exact simulation and QDK surface-code physical estimates

For the concrete instance $P = 1010$, secret key $K^* = 1101$, and ciphertext $C = 1001$, exact 11-qubit statevector simulation across $r = 0, \ldots, 6$ Grover iterations matches the closed-form single-target formula $P(K^*) = \sin^2\bigl((2r+1)\arcsin(1/4)\bigr)$ to $6.11\times 10^{-15}$, while all seven non-key qubits (`s`, `a`, `p`) return to $\lvert 0\rangle^{\otimes 7}$ with probability $1.000000000000$:

- At the optimal iteration count $r = 3$, the simulated key-recovery probability is **0.961318969727** (exact rational value $15{,}759{,}361 / 16{,}777{,}216 = 0.961318969727$).
- Because every multi-controlled gate uses an exact Toffoli v-chain, transpiling with `optimization_level=0` into the Clifford+T basis yields **zero arbitrary rotations**, **420 logical `T`/`Tdg` states** (140 per Grover iteration), **408 `CX` gates**, decomposed depth **576**, and **11 final measurements**.

Running $R = 2$ serial trials pushes ideal sampling failure down to $(1 - 0.961319)^2 \approx 0.150\% < 0.5\%$. Allocating the remaining $0.5\%$ of a $1\%$ total failure target to physical faults ($0.25\%$ per trial), Microsoft QDK `qdk.qre` (rotated surface code, round-based magic-state factories, 100 ns gates, 500 ns measurements) returns exact physical Pareto frontiers:

| Physical error $p$ | Pareto choice | Code distance $d$ | Magic-state factories | Peak physical qubits | All-trial runtime (ms) | Full failure bound |
|---:|---|---:|---:|---:|---:|---:|
| $10^{-3}$ | Min qubits | 17 | 7 copies (45,080 phys. qubits) | 64,121 | 14.654 | 0.332% |
| $10^{-3}$ | Min runtime | 11 | 11 copies (70,840 phys. qubits) | 78,793 | 9.482 | 0.417% |
| $10^{-4}$ | Min qubits | 7 | 10 copies (9,800 phys. qubits) | 13,001 | 6.034 | 0.168% |
| $10^{-4}$ | Min runtime | 5 | 13 copies (12,740 phys. qubits) | 14,357 | 4.310 | 0.253% |

Notice how even a tiny 4-bit Feistel cipher with 420 `T` states requires **13k–79k physical qubits**—dominated by magic-state distillation factories—once reversible cipher evaluation, uncomputation, and error correction are properly counted! Classical verification $E_K(P)=C$, compilation, and multi-block key-uniqueness checks are explicitly excluded from the reported surface-code runtime.

![Feistel-Grover iteration curve against closed form and QDK surface-code Pareto frontier](../../assets/generated/cryptography/crypto-scaling.svg)

### Symmetric cryptanalysis ($Q_2$): Kuwakado–Morii Simon attack on a 3-round Feistel cipher

If an adversary gains **coherent superposition oracle access ($Q_2$ model)** to a keyed cipher, algebraic structures invisible to classical Luby–Rackoff distinguishers collapse exponentially. Kuwakado and Morii proved that a **3-round balanced Feistel cipher** $E_3(L_0, R_0)$ can be distinguished from a random permutation in $O(n)$ quantum queries using [Simon's algorithm](../query-foundations.md) {cite:p}`qf_kuwakado_morii2010`, even though 3 rounds are classically indistinguishable up to $\Omega(2^{n/2})$ queries.

We construct a concrete reversible **3-round 6-bit Feistel cipher** on 3-bit halves $(L_0, R_0) \in \{0,1\}^3 \times \{0,1\}^3$ with round functions $F_r(u; k_r) = \chi_3(u \oplus k_r)$ built from the nonlinear degree-2 bijective **3-bit Keccak $\chi_3$ S-box** $\chi_3(z)_i = z_i \oplus (\neg z_{(i+1)\bmod 3} \land z_{(i+2)\bmod 3})$ (`[0, 3, 6, 1, 5, 4, 2, 7]`), requiring only 3 `CX` and 3 `CCX` (Toffoli) gates per round:

$$L_1 = R_0,\; R_1 = L_0 \oplus F_1(R_0), \qquad L_2 = R_1,\; R_2 = L_1 \oplus F_2(R_1), \qquad L_3 = R_2,\; R_3 = L_2 \oplus F_3(R_2).$$

Fixing two distinct 3-bit constants $\alpha_0 = 000 \neq \alpha_1 = 001$ and secret round keys $(k_1, k_2, k_3) = (110, 011, 101)$, the Kuwakado–Morii function

$$g(b, x) = L_3(x, \alpha_b) \oplus \alpha_b = F_2\bigl(x \oplus F_1(\alpha_b)\bigr)$$

satisfies $g(b \oplus 1,\, x \oplus s_x) = g(b, x)$ identically for all 16 inputs $(b, x) \in \{0,1\}\times\{0,1\}^3$, with key-dependent hidden XOR period $s = (1,\, F_1(\alpha_0) \oplus F_1(\alpha_1)) = (1, 101) = \text{`1101`}$ because the input to $F_2$ remains invariant! Since $\chi_3$ is a bijection, $g$ is strictly 2-to-1 (image size 8).

Our **13-qubit Kuwakado–Morii Simon circuit** (`x[0..2]`, `b[0]`, `out[0..2]`, plus 6 clean Feistel workspace qubits `L[0..2], R[0..2]`) executes the complete 3-round cipher $E_3(x, \alpha_b)$, copies $L_3 \oplus \alpha_b$ into `out`, and completely uncomputes $E_3^{-1}$ and the plaintext load back to $\lvert 0^6\rangle$:

- **Exact orthogonal subspace:** Statevector simulation concentrates **100.000000%** of probability mass strictly inside $s^\perp = \{0000, 0010, 0101, 0111, 1001, 1011, 1100, 1110\}$, with exact uniform $1/8 = 0.125$ on each bitstring (maximum discrepancy $1.94\times 10^{-16}$) and clean ancilla restoration ($P(0^6) = 1.000000000000$).
- **GF(2) period recovery:** Sampling $R = 11$ trials across 2,000 seeded runs recovers $s = \text{`1101`}$ in **99.65%** of runs versus exact theory $\prod_{k=9}^{11}(1-2^{-k}) = 99.659\%$.
- **Exact Clifford+T & QDK surface-code comparison ($Q_2$ Simon vs. $Q_1$ Grover):** Unlike the 0-`T` linear XOR Simon oracle in [Query foundations](../query-foundations.md) (`4,025` physical qubits at $p=10^{-3}$), the nonlinear $\chi_3$ Feistel S-box introduces **18 Toffoli gates (126 logical `T`/`Tdg` states)**, `138` `CX` gates, depth `245`, and **zero arbitrary rotations** per trial. Running real Microsoft QDK `qdk.qre` across all $R = 11$ serial trials ($\le 1\%$ full failure target) contrasts $Q_2$ Simon directly against $Q_1$ Grover:

| Attack & model | Logical qubits | Logical T / trial | Scaling (asymptotic) | Serial trials $R$ | $p = 10^{-3}$ phys. qubits / runtime | $p = 10^{-4}$ phys. qubits / runtime | Full failure bound |
|---|---:|---:|---|---:|---|---|---:|
| **Linear Simon** (Query Found., $n=4$) | 8 | 0 (Clifford) | $O(n)$ queries | 11 | 4,025 / 0.792 ms ($d=9$) | 1,225 / 0.440 ms ($d=5$) | 0.348%–0.407% |
| **Kuwakado–Morii $Q_2$ Simon** (3-rd Feistel) | 13 | 126 | $O(n)$ queries | 11 | 66,038–73,558 / 16.82–29.05 ms ($d=11\text{--}19$) | 12,506–14,602 / 7.65–10.70 ms ($d=5\text{--}7$) | 0.373%–0.816% |
| **Feistel–Grover $Q_1$** (2-rd, $k=4$, $r=3$) | 11 | 420 | $O(2^{k/2})$ serial | 2 | 64,121–78,793 / 9.48–14.65 ms ($d=11\text{--}17$) | 13,001–14,357 / 4.31–6.03 ms ($d=5\text{--}7$) | 0.168%–0.417% |

Notice the architectural lesson: adding realistic nonlinear S-boxes to Simon's oracle raises the physical footprint by **16×** relative to the Clifford linear oracle because magic-state distillation factories dominate physical qubits—yet the *query scaling* remains polynomial $O(n)$ in the $Q_2$ model versus exponential $O(2^{k/2})$ serial depth in the $Q_1$ Grover model!

### Comparison with AES-128, SHA-256, and NIST `MAXDEPTH`

A naïve reading of Grover's $\sqrt{N}$ query complexity suggests that AES-128 falls from 128-bit to 64-bit security. Fault-tolerant cryptanalysis shows why reality is far more nuanced: Grover's speedup requires **serial** sequential oracle evaluations—splitting a search across $P$ parallel quantum processors only reduces depth by $\sqrt{P}$, not $P$, increasing total gate cost by $\sqrt{P}$. Under NIST's `MAXDEPTH` security categories ($\text{MAXDEPTH} \in \{2^{40}, 2^{64}, 2^{96}\}$ logical depth caps) {cite:p}`crypto_nist_pqc2016`, concrete reversible oracle counts for AES-128 are enormous:

| Primitive | Key / digest space | Reversible oracle T-cost (per call) | Logical qubits (full search) | Depth-constrained total gate cost | Reference |
|---|---:|---:|---:|---:|---|
| Toy 2-round Feistel ($Q_1$ Grover) | $2^4$ | 140 T (119 oracle + 21 diffuser) | 11 | 420 T ($r=3$), 13k–79k phys. qubits | Implemented here |
| Toy 3-round Feistel ($Q_2$ Simon) | $2^6$ block | 126 T (18 Toffoli $\chi_3$ + uncomp.) | 13 | 126 T $\times 11$ trials ($O(n)$), 12.5k–73.6k phys. qubits | Implemented here |
| AES-128 (known plaintext) | $2^{128}$ | $\approx 1.0\times 10^6$ to $1.6\times 10^6$ T (2-block check) | $\approx 2{,}953$ (Grassl) / $\approx 1{,}664$ (Jaques) | $\sim 2^{81}\text{--}2^{86}$ total gates (unconstrained); $\sim 2^{157}$ G-cost at $\text{MAXDEPTH}=2^{40}$ | Grassl et al. (2016) {cite:p}`crypto_grassl2016`, Jaques et al. (2020) {cite:p}`crypto_jaques2020` |
| SHA-256 preimage | $2^{256}$ | $\sim 10^5\text{--}10^6$ T per compression | $\sim 2{,}000\text{--}3{,}000$ | $\sim 2^{145+}$ gates (far beyond `MAXDEPTH` $= 2^{96}$) | NIST PQC {cite:p}`crypto_nist_pqc2016`, Survey {cite:p}`survey2025` |

Consequently, NIST Category 1 (equivalent to AES-128 key search) remains well outside foreseeable fault-tolerant depths even though AES-256 provides a conservative long-term margin.

## Lattice cryptography and Learning With Errors (LWE)

Modern post-quantum standards (FIPS 203 **ML-KEM** / Kyber and ML-DSA / Dilithium) rest on the hardness of **Learning With Errors (LWE)** and **Short Integer Solution (SIS)** over structured and unstructured Euclidean lattices {cite:p}`crypto_ajtai1996,crypto_regev2009,crypto_peikert2016,crypto_fips203`.

### Why Shor and Hidden Subgroup algorithms do not break LWE

Shor's algorithms for factoring, DLP, and ECDLP succeed because each problem reduces to finding a hidden periodicity subgroup inside a **finite Abelian group** ($\mathbb{Z}_r$ or $\mathbb{Z}_r \times \mathbb{Z}_r$), where the quantum Fourier transform diagonalizes group translations cleanly. By contrast:

- **No periodic Abelian symmetry:** An LWE sample $(A, b = A s + e \bmod q)$ perturbs linear equations with small discrete Gaussian or bounded noise $e$. This noise breaks exact coset periodicity; attempting to formulate lattice problems like Unique-SVP or GapSVP as a hidden-subgroup problem yields the **dihedral hidden subgroup problem (DHSP)** over the non-Abelian group $D_N$, for which no polynomial-time quantum algorithm is known (the best known algorithm, Kuperberg's sieve, runs in subexponential time $2^{O(\sqrt{\log N})}$ and does not break standard LWE parameters) {cite:p}`crypto_regev2009,crypto_peikert2016`.
- **Worst-case to average-case reductions:** Regev proved a quantum reduction from worst-case lattice problems ($\text{GapSVP}_\gamma$, $\text{SIVP}_\gamma$) to average-case LWE, anchoring security to geometric shortest-vector problems that lack algebraic period structure {cite:p}`crypto_regev2009`.

### Concrete LWE lattice reduction: LLL, Babai nearest plane, and Kannan embedding

To demonstrate empirically how noise magnitude controls algebraic recoverability, `src/openquantum/cryptography.py` implements pure-Python/NumPy **Lenstra–Lenstra–Lovász (LLL) reduction** ($\delta = 0.75$) {cite:p}`crypto_lll1982`, **Babai's nearest-plane BDD solver** {cite:p}`crypto_babai1986`, and **Kannan's unique-SVP embedding** on the $q$-ary primal lattice $\Lambda_q(A) = \{v \in \mathbb{Z}^m : v \equiv A s \pmod q\}$ for a concrete instance with dimension $n = 4$, $m = 8$ samples, and prime modulus $q = 17$ (Gaussian heuristic $\lambda_1(\Lambda_q) \approx 2.822$, LLL-reduced shortest vector $\|b_0\| = 2.449$, verified unimodular $\det U = 1$, $\max\lvert \mu_{i,j}\rvert = 0.500$, Lovász condition satisfied):

- **Low noise ($\|e\| \ll \lambda_1$):** For $e = (1, 0, -1, 0, 0, 1, 0, 0)$ ($\|e\| = \sqrt{3} \approx 1.732$), **both** Babai nearest-plane and Kannan embedding recover the exact secret $s = (11, 7, 7, 5) \bmod 17$.
- **High noise ($\|e\| \gg \lambda_1$):** For $e = (4, -3, 3, -4, 2, -3, 4, -2)$ ($\|e\| = \sqrt{83} \approx 9.110$), **both** solvers fail completely (returning bogus candidate $(10, 0, 10, 2)$).
- **Empirical phase transition (40 seeded trials per bound $e_i \in [-B, B]$):**

| Noise bound $B$ | Mean $\lVert e\rVert$ | Ratio $\lVert e\rVert / \lambda_1(\Lambda_q)$ | Babai nearest-plane recovery | Kannan embedding uSVP recovery |
|---:|---:|---:|---:|---:|
| 0 | 0.00 | 0.00 | **100.0%** | **100.0%** |
| 1 | 2.23 | 0.79 | 90.0% | **97.5%** |
| 2 | 3.90 | 1.38 | 17.5% | 45.0% |
| 3 | 5.65 | 2.00 | 2.5% | 7.5% |
| 4 | 7.29 | 2.58 | 0.0% | 0.0% |
| 5 | 8.92 | 3.16 | **0.0%** | **0.0%** |

Once noise exceeds the Hermite/Gaussian-heuristic threshold, polynomial-time LLL collapses to $0\%$ recovery—forcing attackers to switch to exponential **BKZ-$\beta$ block reduction**.

### BKZ-$\beta$ lattice sieving and FIPS 203 ML-KEM quantum security

At cryptographic dimensions ($n \in \{512, 768, 1024\}$), breaking LWE requires running BKZ with block size $\beta \in [400, 900]$, invoking a shortest-vector (SVP) sieve in dimension $\beta$ with exponential list memory $2^{0.2075\,\beta}$:

- **Classical BDGL sieving:** Time $2^{0.292\,\beta}$ (Core-SVP; $\approx 2^{0.292\,\beta + 16.4}$ concrete gate count) {cite:p}`crypto_becker2016`.
- **Grover-assisted sieving (idealized free QRAM):** Reduces the exponent to $2^{0.265\,\beta}$ (at most a 9.2% exponent reduction).
- **Chailloux–Loyer quantum-walk sieving (idealized free QRAM):** Uses Johnson-graph quantum walks to reach $2^{0.257\,\beta}$ {cite:p}`crypto_chailloux_loyer2021`, still requiring $2^{0.2075\,\beta}$ coherent QRAM.
- **Albrecht et al. QRAM-penalized circuit G-cost:** Once unit-cost QRAM is replaced by realistic circuit-model quantum memory access over the $2^{0.2075\,\beta}$ database, gate-count overhead lifts the asymptotic quantum G-cost back up to **$2^{0.297\,\beta}$**—*above* the classical $2^{0.292\,\beta}$ Core-SVP exponent {cite:p}`crypto_albrecht2020,survey2025`!

| Scheme (FIPS 203) | NIST Cat. | BKZ $\beta$ | Classical BDGL ($0.292\beta$) | Grover free-QRAM ($0.265\beta$) | Chailloux–Loyer QW ($0.257\beta$) | Albrecht et al. QRAM G-cost ($0.297\beta$) | Sieve memory $\log_2 M$ ($0.2075\beta$) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **ML-KEM-512** | 1 | 406 | 118.6 bits | 107.6 bits | 104.3 bits | **120.6 bits** | 84.2 |
| **ML-KEM-768** | 3 | 625 | 182.5 bits | 165.6 bits | 160.6 bits | **185.6 bits** | 129.7 |
| **ML-KEM-1024** | 5 | 875 | 255.5 bits | 231.9 bits | 224.9 bits | **259.9 bits** | 181.6 |

![Kuwakado-Morii 3-round Feistel Simon orthogonal subspace probabilities and BKZ-beta classical vs quantum sieving security curves with ML-KEM benchmarks](../../assets/generated/cryptography/km-simon-and-lwe-bkz.svg)

In short, while Shor collapses DLP and ECDLP from subexponential/exponential classical complexity down to polynomial quantum time, and $Q_2$ Simon breaks 3-round Feistel ciphers in $O(n)$ queries, lattice cryptography degrades at most gently from $2^{0.292\beta}$ to $2^{0.257\beta\text{--}0.265\beta}$ under idealized free QRAM, and retains full classical-grade security once realistic circuit-model QRAM costs are enforced.

## Parameterized projective elliptic-curve point-addition generator

Moving beyond permutation-table toy ECDLP oracles, `src/openquantum/projective_ec_arithmetic.py` implements an explicit elementary-gate (`{x, cx, ccx}`, zero lookup tables, zero modular inversions) reversible prime-field arithmetic stack (`ModAdd_p`, `ModSub_p`, odd-prime LSB-parity `ModDouble_p`, shift-and-add `ModMul_p`) and a homogeneous projective point-addition circuit using Algorithm 1 of Renes–Costello–Batina for $E(\mathbb{F}_p): y^2 = x^3 + ax + b$, with full Bennett uncomputation restoring all $16n + 3$ scratch qubits to $\lvert 0\rangle$:

- **Exhaustive $E(\mathbb{F}_5): y^2 = x^3 + x + 1$ verification (order 9, $n=3$ bits, 78 logical qubits):** All **$9 \times 9 = 81$ pairs of canonical point representatives**—covering distinct addition, point doubling $P+P$, identity $P+\mathcal{O}$, $\mathcal{O}+\mathcal{O}$, and additive inverses $P + (-P) = \mathcal{O} = (0:1:0)$—passes bit-for-bit on the compiled Qiskit circuit with zero ancilla garbage ([benchmark data (JSON)](../../assets/generated/frontiers-2026/projective-ec-addition.json)).
- **Compiled scaling ($n = 3 \dots 12$) and cryptographic projection ($n = 32 \dots 256$):**

| Field width $n$ | Prime / regime | Logical qubits ($25n + 3$) | Single EC add `CCX` | $7T/\mathrm{CCX}$ equiv. | `CCX` $/ n^2$ | Illustrative $2n$-addition subtotal (`CCX`) |
|---:|---|---:|---:|---:|---:|---:|
| $3$ | $p = 5$ (compiled & 81/81 verified) | 78 | 6,054 | 42,378 | 672.7 | $3.63 \times 10^4$ |
| $4$ | $p = 13$ (compiled) | 103 | 9,736 | 68,152 | 608.5 | $7.79 \times 10^4$ |
| $6$ | $p = 61$ (compiled) | 153 | 19,596 | 137,172 | 544.3 | $2.35 \times 10^5$ |
| $8$ | $p = 251$ (compiled) | 203 | 32,784 | 229,488 | 512.2 | $5.25 \times 10^5$ |
| $12$ | $p = 4093$ (compiled) | 303 | 69,144 | 484,008 | 480.2 | $1.66 \times 10^6$ |
| $256$ | P-256 (compositional extrapolation) | 6,403 | $3.15 \times 10^7$ | $2.20 \times 10^8$ | 480.2 | $1.61 \times 10^{10}$ |

The circuit avoids inversions in the point addition. The finite exhaustive check covers this curve and these representatives; the paper’s completeness conditions must be checked for other curves. The $2n$-addition subtotal extrapolates the uncontrolled kernel. It excludes controlled-addition overhead, preparation, phase estimation, postprocessing, and physical costs, so it is not a matched comparison with a full affine ECDLP estimate.

## Verification and formalization

**Status: bounded algebraic, circuit, uncomputation, lattice, and surface-code contracts checked AND arbitrary-$n$ Kuwakado–Morii 3-round Feistel periodicity mechanically proved in Lean 4.**

The 17 test cases in `tests/test_cryptography.py` verify:

- Exact agreement of our explicit `SWAP`/`CP`/`H` inverse QFT with the analytic DFT matrix up to $10^{-12}$ ($t=2,3,4$).
- Exact computational-basis permutation action of controlled modular-multiplication circuits with clean ancilla restoration.
- Exact 2D QFT probability grids for DLP mod 5 ($r=4$) and DLP mod 7 ($r=6, Q=16$) matching independent analytic DFT sums to $< 10^{-12}$, plus verified classical ridge recovery.
- Exhaustive affine and homogeneous projective elliptic-curve group-law checks across all pairs and triples for both $E(\mathbb{F}_5): y^2 \equiv x^3 + x + 1$ (order 9) and $E(\mathbb{F}_5): y^2 \equiv x^3 + 4x + 1$ (order 8), plus exact 2D QFT ECDLP scalar recovery on order-8 and order-4 curves.
- Exhaustive 2-round Feistel cipher invertibility, key uniqueness, and nonlinearity over all 256 pairs, exact Feistel–Grover oracle phase flips on all 16 keys, agreement with $\sin^2((2r+1)\arcsin(1/4))$ across $r=0\ldots 5$, complete uncomputation of all 7 auxiliary qubits, rotation-free Clifford+T OpenQASM 3 export, and QDK surface-code budget bounds.
- Exhaustive 3-round Keccak $\chi_3$ Feistel bijection and exact 2-to-1 Kuwakado–Morii period across multiple keys and $(\alpha_0, \alpha_1)$ pairs, exact basis-state truth-table match on all 16 inputs of the 13-qubit Simon oracle, uniform $1/8$ orthogonal support ($< 10^{-14}$ error), clean 6-qubit ancilla uncomputation, GF(2) recovery statistics, rotation-free Clifford+T OpenQASM 3 export (`126` T gates), and real QDK surface-code bounds.
- Exact pure-Python/NumPy LLL unimodularity ($\det U = \pm 1$), size-reduction ($\lvert\mu_{i,j}\rvert\le 0.5$), and Lovász invariants, exact Babai CVP recovery, LWE low-noise exact recovery vs. high-noise failure ($n=4, m=8, q=17$), noise-sweep phase transition, and BKZ-$\beta$ / ML-KEM-512/768/1024 exponent ordering.

**Lean 4 formalization:** `formal/OpenQuantumFormal/Primitives/QueryFoundations.lean` proves 3-round Feistel invertibility (`feistel3_inv`) and the Kuwakado–Morii XOR periodicity theorem (`kuwakado_morii_feistel_period`) symbolically for **all** half-block widths $n \in \mathbb{N}$ and arbitrary round functions $R_1, R_2, R_3$, while `Certificates/CircuitAudit.lean` instantiates it on the exact Keccak $\chi_3$ S-box (`cert_km_feistel_period_chi3`) cross-checked against `src/openquantum/cryptography.py` ([verification receipt](../../assets/generated/formal-primitives/verification.json)). DLP/ECDLP 2D QFT circuits, LLL reduction, and QDK physical models remain validated by unit tests rather than Lean.

## Reproduce and downloads

From a project checkout using the locked Python 3.12 environment:

```bash
python scripts/generate_cryptography.py
pytest tests/test_cryptography.py
```

- {download}`Executable notebook <../../notebooks/cryptography_beyond_factoring.ipynb>`
- [Feistel–Grover ($Q_1$) decomposed OpenQASM 3 circuit](../../assets/generated/cryptography/feistel-grover.qasm)
- [Kuwakado–Morii 3-round Feistel Simon ($Q_2$) decomposed OpenQASM 3 circuit](../../assets/generated/cryptography/km-feistel-simon.qasm)
- [QDK surface-code physical estimates (JSON)](../../assets/generated/cryptography/surface-code.json) · [CSV](../../assets/generated/cryptography/surface-code.csv)
- [Structured verification summary (JSON)](../../assets/generated/cryptography/summary.json)

## References

```{bibliography}
```
