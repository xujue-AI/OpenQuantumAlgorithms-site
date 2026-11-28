---
title: "Query foundations: Deutsch–Jozsa, Bernstein–Vazirani, Simon, hidden shift, and element distinctness"
description: "Explicit elementary-gate circuits for foundational black-box query separations, Rötteler's bent-function hidden shift, GF(2) post-processing, Ambainis/MNRS element distinctness on J(4,2), and surface-code resource baselines."
downloads:
  - file: ../notebooks/query_foundations.ipynb
    title: "Executable query-foundations notebook"
  - file: ../assets/generated/query-foundations/simon-n3.qasm
    title: "Simon n=3 OpenQASM 3 circuit"
  - file: ../assets/generated/query-foundations/hidden-shift-n4.qasm
    title: "Rötteler hidden-shift n=4 OpenQASM 3 circuit"
---

## Motivation and intuition

Before quantum factoring or amplitude amplification, a sequence of oracle problems established *how* coherent interference extracts global structure from a function using far fewer evaluations than any classical black-box algorithm. Deutsch and Jozsa showed that a single coherent query can decide a global parity promise exponentially faster than deterministic classical evaluation {cite:p}`qf_deutsch1985,qf_deutsch_jozsa1992`. Bernstein and Vazirani sharpened this into a polynomial separation for recovering a hidden $n$-bit linear string in one query instead of $n$ {cite:p}`qf_bernstein_vazirani1997`. Simon then proved the first **exponential separation** against *bounded-error randomized* classical query algorithms—$O(n)$ quantum queries versus $\Omega(2^{n/2})$ classical queries—by using Hadamard interference to sample linear constraints orthogonal to a hidden XOR period {cite:p}`qf_simon1997`. Rötteler extended this Fourier-duality principle to **highly nonlinear Boolean bent functions**, recovering an arbitrary hidden shift $s \in \{0,1\}^n$ in a single quantum query when the dual bent oracle is available {cite:p}`qf_roetteler2010`.

Simon's hidden-period structure directly inspired Shor's Fourier period finding over $\mathbb{Z}$ {cite:p}`survey2025` and later powered quantum symmetric cryptanalysis of Feistel and Even–Mansour constructions {cite:p}`qf_kuwakado_morii2010,qf_kaplan2016`. Meanwhile, removing the algebraic promise leads from structured period finding to unstructured **collision finding** and **element distinctness**, solved optimally via [Grover search](grover.md) and **Ambainis / MNRS [quantum walks](quantum-walks.md)** on Johnson graphs {cite:p}`qf_bht1998,qf_ambainis2007,qf_mnrs2011`.

```{note}
Implementation status

All five foundational query algorithms—Deutsch–Jozsa, Bernstein–Vazirani, Simon's algorithm, **Rötteler's Boolean bent-function hidden-shift algorithm**, and **Ambainis / MNRS element distinctness on the Johnson graph $J(4,2)$**—are implemented in `src/openquantum/query_foundations.py` using explicit reversible elementary gates (`H`, `X`, `Z`, `RY`, `CP`, `CX`, `CZ`, `CCX`, `SWAP`) with zero opaque unitary blocks. Circuit generators scale up to $n=16$ input bits (32 qubits for Simon, 16 qubits for bent hidden shift), while exact statevector checks are bounded to $n\le 8$ for DJ, BV, and hidden shift and $n\le 6$ for Simon. The [resource analysis](#end-to-end-resource-analysis) records decomposed logical counts across $n=2,\ldots,8$ and QDK rotated surface-code physical estimates for Simon ($n=3, 4$) including full serial repetition budgets.
```

## Problem contracts and input models

All structured Boolean query problems assume coherent reversible access to a Boolean or phase oracle

$$U_f \lvert x\rangle \lvert y\rangle = \lvert x\rangle \lvert y \oplus f(x)\rangle \qquad \text{or} \qquad O_f \lvert x\rangle = (-1)^{f(x)}\lvert x\rangle,$$

where $x \in \{0,1\}^n$ is the $n$-bit query register and $y$ is the target register. Throughout this chapter, Qiskit wire `x[0]` denotes the least significant bit and displayed bitstrings read most significant bit first (`x[n-1] ... x[0]`).

| Problem | Oracle signature and promise | Classical query complexity | Quantum query complexity | Post-processing |
|---|---|---|---|---|
| **Deutsch–Jozsa** | $f:\{0,1\}^n \to \{0,1\}$ is either constant or balanced ($\lvert f^{-1}(1)\rvert = 2^{n-1}$) | $2^{n-1}+1$ deterministic; $O(1)$ randomized | $1$ exact | Check whether output equals $0^n$ |
| **Bernstein–Vazirani** | $f(x) = s\cdot x \oplus b \pmod 2$ for hidden $s\in\{0,1\}^n$, $b\in\{0,1\}$ | $n$ deterministic and randomized | $1$ exact | Read bitstring $s$ directly |
| **Simon** | $f:\{0,1\}^n\to\{0,1\}^n$ satisfies $f(x)=f(x')\iff x'\in\{x, x\oplus s\}$ for hidden $s\in\{0,1\}^n$ | $\Theta(2^{n/2})$ randomized (birthday bound) | $O(n)$ bounded-error | $O(n^3)$ Gaussian elimination over $\mathbb{F}_2$ |
| **Boolean hidden shift (bent)** | Even $n=2k$; shifted bent function $f_s(x)=f(x\oplus s)$ with flat Walsh spectrum $\lvert W_f(y)\rvert = 2^{n/2}$ | $\Omega(2^{n/2})$ for random bent family {cite:p}`qf_roetteler2010` | $1$ exact (with dual $\tilde{f}$); $O(n)$ without $\tilde{f}$ | Read shift $s$ directly |
| **Collision (2-to-1)** | Arbitrary 2-to-1 function $f:\{0,1\}^n\to\{0,1\}^m$ (no algebraic period) | $\Theta(2^{n/2})$ | $\Theta(2^{n/3})$ {cite:p}`qf_bht1998,qf_aaronson_shi2004` | Verify $f(x_1)=f(x_2)$, $x_1\neq x_2$ |
| **Element distinctness** | Arbitrary $f:[N]\to\Sigma$; decide whether $\exists\, i\neq j$ with $f(i)=f(j)$ | $\Theta(N)$ | $\Theta(N^{2/3})$ {cite:p}`qf_ambainis2007,qf_aaronson_shi2004,qf_mnrs2011` | Verify colliding indices |

In our explicit implementations, every oracle is constructed from elementary gates rather than a black-box matrix. Because the concrete circuits expose their secret parameter to the generator, these examples validate circuit semantics, interference laws, and fault-tolerant compilation overhead rather than claiming an advantage on a known linear formula.

## Fundamental algorithms and interference mechanics

### Deutsch–Jozsa and phase kickback

Initialize $n$ input qubits to $\lvert 0\rangle^{\otimes n}$ and one ancilla qubit to $\lvert -\rangle = H X\lvert 0\rangle$. Applying $H^{\otimes n}$ prepares the uniform superposition over $\{0,1\}^n$. Querying the reversible oracle $U_f$ kicks the function value into a relative phase without entangling the ancilla:

$$U_f \left(\frac{1}{\sqrt{2^n}}\sum_{x\in\{0,1\}^n} \lvert x\rangle\right)\lvert -\rangle = \left(\frac{1}{\sqrt{2^n}}\sum_{x\in\{0,1\}^n} (-1)^{f(x)}\lvert x\rangle\right)\lvert -\rangle.$$

A second Hadamard transform $H^{\otimes n}$ on the input register yields amplitude

$$\alpha_{0^n} = \frac{1}{2^n}\sum_{x\in\{0,1\}^n} (-1)^{f(x)}$$

on $\lvert 0^n\rangle$. If $f$ is constant, $\lvert \alpha_{0^n}\rvert^2 = 1$; if $f$ is balanced, the $+1$ and $-1$ terms cancel identically and $\lvert \alpha_{0^n}\rvert^2 = 0$. Applying $X H$ to the unentangled ancilla restores it cleanly to $\lvert 0\rangle$.

Our explicit constant oracles use either identity (`constant_0`) or a single `X` on the target wire (`constant_1`), while balanced parity oracles implement $f(x) = m\cdot x \oplus b \pmod 2$ for any nonzero mask $m$ via `CX(x[i], y)` on each set bit of $m$.

### Bernstein–Vazirani

Using the exact same phase-kickback template with $f(x) = s\cdot x \oplus b \pmod 2$, the state before the final Hadamard layer is

$$(-1)^b \frac{1}{\sqrt{2^n}}\sum_{x\in\{0,1\}^n} (-1)^{s\cdot x}\lvert x\rangle \lvert -\rangle = (-1)^b \bigotimes_{i=0}^{n-1} H\lvert s_i\rangle \otimes \lvert -\rangle.$$

Applying $H^{\otimes n}$ maps every qubit directly to $\lvert s_i\rangle$, recovering the entire $n$-bit string $s$ in a single query with probability $1$, regardless of the constant offset $b$. Our module supports both the $(n+1)$-qubit reversible Boolean oracle (`CX` onto the phase ancilla) and the $n$-qubit direct phase oracle (`Z` on bits where $s_i=1$).

### Simon's algorithm and $\mathbb{F}_2$ linear algebra

Simon's circuit operates on an $n$-qubit input register `x` and an $n$-qubit output register `out`, initialized to $\lvert 0^n\rangle\lvert 0^n\rangle$:

1. Apply $H^{\otimes n}$ to `x` and query $U_f$ to form $\frac{1}{\sqrt{2^n}}\sum_{x} \lvert x\rangle \lvert f(x)\rangle$.
2. When $s \neq 0$, each image value $z = f(x_0)$ appears on the unique coset $\{x_0, x_0\oplus s\}$, so conditioning on `out` $= z$ collapses `x` to $\frac{1}{\sqrt{2}}(\lvert x_0\rangle + \lvert x_0\oplus s\rangle)$.
3. Applying $H^{\otimes n}$ to `x` produces

$$H^{\otimes n}\frac{\lvert x_0\rangle + \lvert x_0\oplus s\rangle}{\sqrt{2}} = \frac{1}{\sqrt{2^{n+1}}}\sum_{y\in\{0,1\}^n} (-1)^{x_0\cdot y}\bigl(1 + (-1)^{s\cdot y}\bigr)\lvert y\rangle.$$

Whenever $s\cdot y \equiv 1 \pmod 2$, the interference factor $1 + (-1)^{s\cdot y}$ vanishes identically. Every measured bitstring $y$ therefore lands uniformly on the $(n-1)$-dimensional orthogonal subspace

$$s^\perp = \{y \in \mathbb{F}_2^n : y\cdot s \equiv 0 \pmod 2\}, \qquad P(y) = 2^{-(n-1)} \text{ for all } y \in s^\perp.$$

When $s = 0$ ($f$ is one-to-one), no pairing occurs and $y$ is uniform over all $2^n$ bitstrings.

To construct a genuine reversible two-to-one oracle $f(x) = f(x\oplus s)$ with exact kernel $\{0, s\}$ and zero dense matrices, choose the lowest set bit $p$ of $s$:

- Copy every bit $i \neq p$ from `x[i]` to `out[i]` via `CX(x[i], out[i])`.
- For every bit $j \neq p$ with $s_j = 1$, apply `CX(x[p], out[j])`, so `out[j]` computes $x_j \oplus x_p$, which is invariant under $x \mapsto x\oplus s$.
- For $n \ge 2$, apply the invertible mixing gate `CX(out[(p+1) mod n], out[p])` so every output wire participates actively while preserving $\ker(f) = \{0, s\}$.

After $m \ge n - 1$ independent circuit executions yielding $y^{(1)}, \ldots, y^{(m)} \in s^\perp$, we form the $m \times n$ binary matrix $Y$ over $\mathbb{F}_2$ and compute its reduced row-echelon form (RREF) classically in $O(m n^2)$ bit operations. If $\operatorname{rank}(Y) = n - 1$, the nullspace of $Y$ is one-dimensional and uniquely recovers $s$. Because the $m$ rows are drawn independently and uniformly from the $(n-1)$-dimensional space $s^\perp$ (including the zero vector $0^n$), the exact probability that they achieve full rank $n - 1$ is

$$P_{\text{full rank}}(n, m) = \prod_{j=0}^{n-2} \left(1 - 2^{-(m - j)}\right) = \prod_{k = m - n + 2}^{m} \left(1 - 2^{-k}\right).$$

Taking $m = n - 1 + c$ extra samples guarantees failure probability at most $\sum_{k=c+1}^{c+n-1} 2^{-k} < 2^{-c}$, independent of $n$. In particular, $c = 8$ extra samples pushes ideal linear-independence failure below $0.5\%$ for every register width $n \ge 2$.

## Important variants and bridge to collision finding and element distinctness

Simon's exponential speedup relies crucially on the **algebraic XOR promise** $f(x) = f(x\oplus s)$. Dropping that structure leads immediately to two fundamental unstructured query problems that connect this chapter to [Grover search](grover.md) and [quantum walks](quantum-walks.md):

- **Cryptographic Simon attacks (symmetric primitives):** Kuwakado and Morii showed that a 3-round Feistel cipher defines a hidden-shift function whose XOR period can be extracted by Simon's algorithm in $O(n)$ quantum queries {cite:p}`qf_kuwakado_morii2010`, and Kaplan et al. extended this framework to Even–Mansour ciphers, CBC-MAC, PMAC, and authenticated encryption modes {cite:p}`qf_kaplan2016`. These attacks require superposition query access ($Q_2$ model) to the keyed cipher; when the adversary only holds classical plaintext–ciphertext pairs ($Q_1$ model), one must instead use Grover key search as analyzed in [Cryptography beyond factoring](cryptography/beyond-factoring.md).
- **BHT collision finding ($\Theta(2^{n/3})$ queries):** Suppose $f:\{0,1\}^n\to\{0,1\}^m$ is an arbitrary two-to-one function *without* a constant XOR period $s$. Brassard, Høyer, and Tapp combined a classical table of $K = 2^{n/3}$ queried inputs with [Grover search](grover.md) over the remaining domain to find a collision in $O(2^{n/3})$ queries {cite:p}`qf_bht1998`. Aaronson and Shi proved this query scaling is tight ($\Omega(2^{n/3})$) {cite:p}`qf_aaronson_shi2004`. In end-to-end physical costing, however, the BHT algorithm requires coherent access to a table of size $O(2^{n/3})$, so memory architecture and QROM/QRAM overhead dominate the practical trade-off {cite:p}`survey2025`.
- **Element distinctness via Ambainis's quantum walk ($\Theta(N^{2/3})$ queries):** Given $N$ arbitrary items $x_1, \ldots, x_N$ with no two-to-one promise, deciding whether any two indices collide cannot be solved in $O(N^{1/3})$ queries. Ambainis constructed a [quantum walk](quantum-walks.md) on the Johnson graph $J(N, r)$ whose vertices are subsets $S \subset [N]$ of size $r = \Theta(N^{2/3})$ storing queried pairs $(i, x_i)$ {cite:p}`qf_ambainis2007`. Setup costs $r$ queries, each walk step updates one stored element at $O(1)$ query cost, and spectral gap $\Theta(1/r)$ with marked fraction $\Theta((r/N)^2)$ gives total query complexity $O(r + (N/r)\sqrt{r}) = O(N^{2/3})$, matching the $\Omega(N^{2/3})$ lower bound {cite:p}`qf_aaronson_shi2004`.

## Worked circuits and independent classical checks

### Deutsch–Jozsa and Bernstein–Vazirani checks

Our default runnable checks confirm exact single-shot behavior and clean ancilla restoration:

- **Deutsch–Jozsa ($n=4$):** For `constant_1`, statevector simulation yields $P(0000) = 1.000000000000$ (error $1.55\times 10^{-15}$). For `balanced_parity` with mask `1011`, $P(0000) = 0$ (numerical value $1.73\times 10^{-102}$, full probability on `1011`). In both runs the phase ancilla returns to $\lvert 0\rangle$ with probability $1.0$.
- **Bernstein–Vazirani ($n=5, s=10110, b=1$):** One reversible query recovers `10110` with probability $1.000000000000$ (error $2.00\times 10^{-15}$), agreeing with an independent classical 5-query basis probe (`f(e_i) xor f(0)`).

### Simon's algorithm ($n=3, s=101$ and $n=4, s=1011$)

For $n=3$ and hidden period $s = 101$, the explicit four-`CX` linear oracle produces the exact two-to-one pairing:

| Input pair $\{x, x\oplus 101\}$ | Output $f(x)$ |
|---|---|
| `000`, `101` | `000` |
| `001`, `100` | `100` |
| `010`, `111` | `011` |
| `011`, `110` | `111` |

Every input pair differs by `101`, and every output occurs with multiplicity exactly $2$. The explicit six-qubit Simon circuit (input `x[0..2]` and output `out[0..2]`) is shown below:

![Explicit six-qubit Simon circuit for n=3 and hidden period s=101](../assets/generated/query-foundations/simon-circuit.svg)

Exact statevector simulation confirms that measuring `x` yields uniform probability $1/4$ on each of the four orthogonal bitstrings $\{000, 010, 101, 111\}$ satisfying $y\cdot 101 \equiv 0 \pmod 2$, with maximum discrepancy $2.22\times 10^{-16}$ from the analytic value $0.25$. Similarly, for $n=4$ and $s=1011$ (8 qubits), all eight orthogonal bitstrings $\{0000, 0011, 0100, 0111, 1001, 1010, 1101, 1110\}$ appear with exact probability $1/8$ (maximum discrepancy $1.94\times 10^{-16}$).

Sampling $m=10$ shots from the verified $n=3$ distribution across 5,000 seeded independent GF(2) elimination trials recovers `101` in **99.66%** of runs, closely matching the exact theoretical full-rank probability $\prod_{k=9}^{10}(1-2^{-k}) = 99.707\%$ (difference $0.00047$, within $0.62\sigma$). For $n=4, s=1011$ at $m=11$ shots, 5,000 seeded trials recover `1011` in **99.64%** of runs versus exact theory $\prod_{k=9}^{11}(1-2^{-k}) = 99.659\%$ (difference $0.00019$, within $0.23\sigma$).

### Rötteler's Boolean hidden-shift algorithm (bent functions)

A Boolean function $f:\{0,1\}^n \to \{0,1\}$ on even $n = 2k$ bits is **bent** if its Walsh–Hadamard transform is maximally flat: $\lvert W_f(y)\rvert = \left\lvert \sum_{x\in\{0,1\}^n} (-1)^{f(x)\oplus y\cdot x}\right\rvert = 2^{n/2}$ for every $y \in \{0,1\}^n$, defining a dual bent function $\tilde{f}(y) \in \{0,1\}$ via $W_f(y) = (-1)^{\tilde{f}(y)} 2^{n/2}$. Rötteler showed that given phase oracle access to a shifted bent function $O_{f_s}\lvert x\rangle = (-1)^{f(x\oplus s)}\lvert x\rangle$ and its dual $O_{\tilde{f}}$, a **single query** to $O_{f_s}$ recovers any shift $s \in \{0,1\}^n$ deterministically {cite:p}`qf_roetteler2010`:

$$H^{\otimes n} O_{\tilde{f}} H^{\otimes n} O_{f_s} H^{\otimes n} \lvert 0^n\rangle = H^{\otimes n} O_{\tilde{f}} \left(\frac{1}{\sqrt{2^n}}\sum_{y\in\{0,1\}^n} (-1)^{s\cdot y + \tilde{f}(y)} \lvert y\rangle\right) = H^{\otimes n} \left(\frac{1}{\sqrt{2^n}}\sum_{y} (-1)^{s\cdot y}\lvert y\rangle\right) = \lvert s\rangle.$$

For the canonical quadratic bent function $f(x) = \bigoplus_{j=0}^{k-1} x_{2j} x_{2j+1}$ (at $n=4$, $f(x) = x_0 x_1 \oplus x_2 x_3$), exact classical Walsh–Hadamard verification confirms that $f$ achieves the Rothaus nonlinearity bound $2^{n-1} - 2^{n/2-1}$ ($=6$ at $n=4$) and is **self-dual** ($\tilde{f} = f$, maximum Walsh error $0.0$). Its phase oracle $O_f$ requires only $n/2$ `CZ` gates (`CZ(0,1)`, `CZ(2,3)` at $n=4$), while $O_{f_s}$ sandwiches those `CZ` gates between `X` gates on the set bits of $s$.

- **Exhaustive 4-qubit verification:** Across all $16$ shifts $s \in \{0000,\ldots,1111\}$, exact statevector simulation recovers $s$ in one query with probability **$1.000000000000$** (minimum $P(s) = 0.9999999999999978$, maximum error $2.22\times 10^{-15}$, oracle phase discrepancy $3.33\times 10^{-16}$).
- **Higher widths:** Exact 8-qubit simulation recovers $s = 10110101$ with probability $0.9999999999999962$ (error $3.77\times 10^{-15}$), and the scalable builder emits clean $n=16$ circuits (`48 H`, `18 X`, `16 CZ`, depth `8`, valid custom-gate-free OpenQASM 3).
- **Scientific caveat:** Just as the linear XOR Simon oracle is Clifford-simulable as a white-box circuit, the specific quadratic bent function $x_0 x_1 \oplus \cdots$ has affine derivatives and is classically solvable if its quadratic formula is disclosed; Rötteler's $\Omega(2^{n/2})$ versus $O(1)$ exponential query separation applies to the black-box Maiorana–McFarland bent oracle family {cite:p}`qf_roetteler2010`.

### Ambainis / MNRS element distinctness quantum walk on $J(4, 2)$

To demonstrate unstructured element distinctness without any opaque unitary matrix, we implement the explicit **Johnson graph $J(4, 2)$** quantum walk for $N = 4$ items $v = (v_0, v_1, v_2, v_3)$ with subset size $r = 2$:

- **Explicit graph encoding:** The $\binom{4}{2} = 6$ two-element subsets $\{0,1\}, \{0,2\}, \{0,3\}, \{1,2\}, \{1,3\}, \{2,3\}$ form the vertices of the octahedron $J(4, 2)$ (4-regular, 12 edges), encoded on 3 vertex qubits `v[0..2]` ($\lvert 0\rangle\ldots\lvert 5\rangle$). The 4 neighbors of each vertex (degree $r(N-r)=4$) are encoded on a 2-qubit coin register `c[0..1]` via an exact 4-edge coloring (1-factorization) of $J(4, 2)$, so the flip-flop shift $S\lvert u\rangle\lvert c\rangle = \lvert \pi_c(u)\rangle\lvert c\rangle$ is an involution ($S^2 = I$) built solely from elementary `X`, `CX`, and `CCX` controlled transpositions.
- **Exact stationary preparation:** Six elementary gates (`RY`, `H`, `RY`, `CX`, `RY`, `CX`) prepare the exact uniform superposition $\lvert \pi\rangle = \frac{1}{\sqrt{6}}\sum_{u=0}^{5}\lvert u\rangle \otimes \lvert +\rangle^{\otimes 2}$ with zero amplitude leakage into invalid states $\lvert 6\rangle, \lvert 7\rangle$ ($< 10^{-33}$).
- **Coined walk vs. MNRS quantum walk search:** On the colliding instance $v = (0, 2, 1, 2)$ (unique colliding pair $\{1, 3\}$, vertex $\lvert 4\rangle$), we simulate both the 7-qubit direct coined walk $U_{\text{coined}} = S(I_V\otimes G_{\text{coin}})O_M$ and the 12-qubit **Magniez–Nayak–Roland–Santha (MNRS)** search walk $R_{\text{QPE}}(W) O_M$ {cite:p}`qf_mnrs2011` using 4-qubit QPE on the exact same elementary-gate walk operator $W = S(I_V\otimes G_{\text{coin}})$ (whose order satisfies $W^{12} = I$ identically). Clean work ancillas return to $\lvert 0\cdots 0\rangle$ with probability $1.000000000000$ at every step:

| Walk step $t$ | MNRS walk $P(\{1,3\})$ — colliding | Coined walk $S(I\otimes G)O_M$ — colliding | MNRS walk — distinct $v=(0,1,2,3)$ | Classical single random 2-subset |
|---:|---:|---:|---:|---:|
| 0 | 0.166667 | 0.166667 | 0.000000 | 0.166667 |
| 1 | **0.903971** | 0.166667 | 0.000000 | 0.166667 |
| 2 | 0.739761 | **0.666667** | 0.000000 | 0.166667 |
| 3 | 0.056059 | 0.166667 | 0.000000 | 0.166667 |
| 4 | 0.365328 | 0.166667 | 0.000000 | 0.166667 |
| 5 | **0.952012** | 0.166667 | 0.000000 | 0.166667 |
| 6 | 0.527387 | 0.166667 | 0.000000 | 0.166667 |
| 7 | 0.070151 | 0.666667 | 0.000000 | 0.166667 |
| 8 | 0.575944 | 0.166667 | 0.000000 | 0.166667 |

Every step matches the independent dense Johnson-graph walk matrix to $1.24\times 10^{-13}$ (MNRS) and $5.66\times 10^{-15}$ (direct coined walk). Notice why the two curves differ: on the octahedron $J(4,2)$, antipodal symmetry caps the unreflected local coined walk at $2/3 = 66.7\%$ ($t=2$), whereas MNRS phase-estimation reflection breaks the antipodal ceiling and amplifies the colliding subset to **90.40%** in 1 macro-step and **95.20%** at $t=5$ while staying strictly **0.000000** on the distinct instance $v=(0,1,2,3)$.

![Rötteler 4-qubit bent hidden-shift exhaustive recovery and Ambainis/MNRS J(4,2) quantum walk collision amplification](../assets/generated/query-foundations/hidden-shift-and-distinctness.svg)

### Scaling comparison: BHT collision vs. Ambainis distinctness vs. classical bounds

Comparing asymptotic query complexity $\log_2(\text{queries})$ across domain size $N = 2^n$ highlights the full hierarchy from unstructured linear search down to algebraic period and hidden-shift speedups:

| Bit width $n$ | Domain $\log_2 N$ | Classical distinctness ($N$) | Ambainis / MNRS ($N^{2/3}$) | Classical birthday ($N^{1/2}$) | BHT collision ($N^{1/3}$, $O(N^{1/3})$ mem) | Simon 99.5% samples $O(n)$ | Rötteler dual hidden shift |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 6 | 6.0 | 6.0 | 4.0 | 3.0 | 2.0 | 13 | 1 |
| 12 | 12.0 | 12.0 | 8.0 | 6.0 | 4.0 | 19 | 1 |
| 18 | 18.0 | 18.0 | 12.0 | 9.0 | 6.0 | 25 | 1 |
| 24 | 24.0 | 24.0 | 16.0 | 12.0 | 8.0 | 31 | 1 |
| 36 | 36.0 | 36.0 | 24.0 | 18.0 | 12.0 | 43 | 1 |
| 48 | 48.0 | 48.0 | 32.0 | 24.0 | 16.0 | 55 | 1 |
| 60 | 60.0 | 60.0 | 40.0 | 30.0 | 20.0 | 67 | 1 |

## End-to-end resource analysis

### Logical circuit scaling ($n=2,\ldots,8$)

Decomposing the complete measured Simon circuits into the elementary logical basis (`h, x, z, s, sdg, t, tdg, rx, ry, rz, cx`) across $n=2,\ldots,8$ shows strictly linear growth in width ($2n$ qubits), Hadamard count ($2n$), and oracle `CX` gates ($n + \operatorname{wt}(s) - 1$ for $n\ge 2$), with **zero** non-Clifford `T` or arbitrary-angle rotation gates for the canonical linear XOR oracle:

| $n$ | Secret $s$ | Total qubits | Decomposed depth | `H` gates | `CX` gates | `T` / `RZ` gates | Samples $R$ ($\ge 99.5\%$) | Full-rank prob. at $R$ |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 2 | `11` | 4 | 5 | 4 | 3 | 0 / 0 | 8 | 0.99609 |
| 3 | `101` | 6 | 5 | 6 | 4 | 0 / 0 | 10 | 0.99707 |
| 4 | `1011` | 8 | 6 | 8 | 6 | 0 / 0 | 11 | 0.99659 |
| 5 | `10101` | 10 | 6 | 10 | 7 | 0 / 0 | 12 | 0.99634 |
| 6 | `101011` | 12 | 7 | 12 | 9 | 0 / 0 | 13 | 0.99622 |
| 7 | `1010101` | 14 | 7 | 14 | 10 | 0 / 0 | 14 | 0.99616 |
| 8 | `10101011` | 16 | 8 | 16 | 12 | 0 / 0 | 15 | 0.99613 |

![Simon logical gate scaling across n=2..8 and exact vs empirical GF(2) recovery curves](../assets/generated/query-foundations/simon-scaling.svg)

### Surface-code physical resource estimates

We estimate the physical resources of the complete measured OpenQASM 3 circuits for $n=3$ ($s=101$) and $n=4$ ($s=1011$) using the local Microsoft QDK `qdk.qre` rotated surface-code estimator (100 ns gate time, 500 ns measurement time) at physical error rates $p = 10^{-3}$ and $p = 10^{-4}$. To enforce an overall failure target of at most $1\%$, we allocate $0.5\%$ to ideal GF(2) linear-independence sampling failure and $0.5\%$ to physical faults across all $R$ serial trials ($R=10$ for $n=3$, $R=11$ for $n=4$).

| Instance | Physical error $p$ | Serial trials $R$ | Canonical T / Meas | Code distance $d$ | Peak physical qubits | All-trial runtime (ms) | Full failure bound |
|---|---:|---:|---:|---:|---:|---:|---:|
| $n=3, s=101$ (6 logical) | $10^{-3}$ | 10 | 0 / 6 | 7 | 1,940 | 0.420 | 0.653% |
| $n=3, s=101$ (6 logical) | $10^{-4}$ | 10 | 0 / 6 | 3 | 340 | 0.180 | 0.653% |
| $n=4, s=1011$ (8 logical) | $10^{-3}$ | 11 | 0 / 8 | 9 | 4,025 | 0.792 | 0.407% |
| $n=4, s=1011$ (8 logical) | $10^{-4}$ | 11 | 0 / 8 | 5 | 1,225 | 0.440 | 0.348% |

**Why zero magic-state factories appear—and what changes for cryptographic oracles:** Because our linear GF(2) Simon oracle is constructed solely from `CX` gates (and the surrounding interference layers are Hadamards), the entire circuit lies inside the **Clifford group**. The QDK canonical trace therefore records zero `T` states and requires zero magic-state distillation factories; physical cost is driven purely by rotated surface-code data patches and logical measurement cycles. Two scientific caveats follow immediately:

1. If an adversary is given the *explicit white-box circuit* of a pure linear XOR oracle, stabilizer simulation (Gottesman–Knill) solves it classically in polynomial time. Simon's exponential speedup holds in the **black-box query model** (or for nonlinear cryptographic permutations such as 3-round Feistel or Even–Mansour, whose reversible S-boxes introduce non-Clifford `T`/Toffoli gates and magic-state factory overhead).
2. **Explicit exclusions:** The surface-code runtime above includes all $R$ serial quantum trials and measurements, but **excludes** classical $O(n^3)$ GF(2) Gaussian elimination post-processing, the classical verification queries $f(0) = f(s)$, circuit compilation, and hardware decoder/control latency outside the QDK model. See the [fault-tolerance appendix](../appendices/fault-tolerance.md) for the hardware model definitions.

## Verification and formalization

**Status: bounded circuit, GF(2) solver, Johnson-graph walk, and QDK contracts checked AND arbitrary-$n$ interference theorems mechanically proved in Lean 4 (`OpenQuantumFormal.Primitives.QueryFoundations`).**

The 44 unit tests in `tests/test_query_foundations.py` verify:

- Exact Deutsch–Jozsa constant and balanced parity classification across $n=1,2,4,6$, custom parity masks, offsets, and clean ancilla restoration to $\lvert 0\rangle$.
- Exact single-shot Bernstein–Vazirani string recovery up to $n=8$ for both reversible Boolean and direct phase oracles against classical basis probing.
- Exhaustive two-to-one pairing $f(x)=f(x\oplus s)$, exact basis-state agreement between quantum and classical Simon oracles, uniform support strictly inside $s^\perp$ up to $n=6$, independent GF(2) nullspace recovery (unique, trivial 1-to-1, and underdetermined cases), statistical agreement between empirical and theoretical linear-independence curves, separate $n=16$ generator vs. simulator bounds, valid custom-gate-free OpenQASM 3 export, and real QDK surface-code budget bounds.
- Exact Walsh–Hadamard flatness and self-duality of $f(x)=\bigoplus x_{2j} x_{2j+1}$ across $n=2,4,6,8$, exhaustive 16-shift 4-qubit Rötteler hidden-shift recovery ($P=1.0$, error $<10^{-12}$), 8-qubit simulation, and $n=16$ scalable elementary-gate circuit generation.
- Independent 4-regular octahedron $J(4,2)$ adjacency/1-factorization and $W^{12}=I$ spectral checks, exact step-by-step agreement ($<10^{-11}$) between elementary-gate 12-qubit MNRS and 7-qubit coined walk circuits and dense matrix evolution across $t=0\ldots 8$ for colliding and distinct instances, clean ancilla uncomputation, zero illegal-vertex leakage, custom-gate-free OpenQASM 3 export, and BHT/Ambainis scaling inequalities.

**Lean 4 formalization:** `formal/OpenQuantumFormal/Primitives/QueryFoundations.lean` (pinned `v4.34.0-rc2`, zero `sorry`, zero custom axioms) proves symbolically for **all** $n \in \mathbb{N}$ over $D_8 = \mathbb{Z}[\zeta_8, \tfrac{1}{2}]$: the $n$-qubit Walsh–Hadamard formula (`applyHAll_eq_walshSum`), Deutsch–Jozsa constant/balanced interference (`deutsch_jozsa_constant_circuit`, `deutsch_jozsa_balanced_circuit`), Bernstein–Vazirani single-query recovery (`bernstein_vazirani_exact`), Simon orthogonality and exact $2^{-(n-1)}$ probability (`simon_orthogonal_zero`, `simon_coset_constructive`), and Rötteler bent self-duality and exact hidden-shift recovery (`roetteler_bent_self_dual`, `roetteler_hidden_shift_state`), plus the concrete $n=3, s=101$ certificate in `Certificates/CircuitAudit.lean` ([verification receipt](../assets/generated/formal-primitives/verification.json)). The Johnson-graph walk circuit lowering, classical GF(2) elimination statistics, and QDK physical models remain validated by Python tests rather than Lean.

## Reproduce and downloads

From a project checkout using the locked Python 3.12 environment:

```bash
python scripts/generate_query_foundations.py
pytest tests/test_query_foundations.py
```

- {download}`Executable notebook <../notebooks/query_foundations.ipynb>`
- [Simon n=3 decomposed OpenQASM 3 circuit](../assets/generated/query-foundations/simon-n3.qasm)
- [Rötteler hidden-shift n=4 decomposed OpenQASM 3 circuit](../assets/generated/query-foundations/hidden-shift-n4.qasm)
- [Logical scaling table (n=2..8, CSV)](../assets/generated/query-foundations/logical-scaling.csv)
- [QDK surface-code physical estimates (JSON)](../assets/generated/query-foundations/surface-code.json) · [CSV](../assets/generated/query-foundations/surface-code.csv)
- [Structured verification summary (JSON)](../assets/generated/query-foundations/summary.json)

## References

```{bibliography}
```
