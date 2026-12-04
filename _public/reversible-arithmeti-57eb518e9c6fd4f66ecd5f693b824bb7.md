---
title: "Reversible quantum arithmetic"
description: "Elementary-gate Draper, Cuccaro MAJ/UMA, and Gidney 4-T temporary-AND adders, constant-threshold comparators, unary-iteration QROM with measurement-assisted unlookup, logical scaling to 32 bits, and matched 8-bit Microsoft QDK surface-code estimates."
downloads:
  - file: ../../notebooks/reversible_arithmetic.ipynb
    title: "Executable reversible-arithmetic notebook"
  - file: ../../assets/generated/primitives-arithmetic/summary.json
    title: "Verified arithmetic summary (JSON)"
  - file: ../../assets/generated/primitives-arithmetic/logical-scaling.csv
    title: "Logical scaling n=2..32 (CSV)"
  - file: ../../assets/generated/primitives-arithmetic/surface-code.csv
    title: "Matched 8-bit QDK 1.34.0 Pareto table (CSV)"
  - file: ../../assets/generated/primitives-arithmetic/draper-n8.qasm
    title: "Draper QFT 8-bit adder (OpenQASM 3)"
  - file: ../../assets/generated/primitives-arithmetic/cuccaro-n8.qasm
    title: "Cuccaro MAJ/UMA 8-bit adder (OpenQASM 3)"
  - file: ../../assets/generated/primitives-arithmetic/gidney-n8-dynamic.qasm
    title: "Gidney 4-T dynamic 8-bit adder (OpenQASM 3)"
  - file: ../../assets/generated/primitives-arithmetic/gidney-n8-qdk.qasm
    title: "Gidney 4-T static QDK trace 8-bit adder (OpenQASM 3)"
---

## Motivation: why arithmetic drives fault-tolerant cost

Quantum algorithms rarely operate directly on abstract phase oracles. Factoring requires modular exponentiation $x \mapsto a^x \bmod N$; financial pricing requires piecewise-linear payoff functions $\max(S - K, 0)$ and threshold comparators; block encodings and QROM loaders require address comparators and binary arithmetic. Every classical arithmetic step inside a coherent quantum superposition must be executed **reversibly** without discarding intermediate carries or temporary scratch bits.

In a fault-tolerant surface-code architecture, reversible arithmetic—rather than the surrounding quantum Fourier transform or amplitude estimation loop—typically dominates both logical width and total non-Clifford ($T$ and Toffoli) spacetime volume. Choosing the right arithmetic architecture is therefore a primary lever in algorithm–hardware co-design.

:::{note} Implementation status
`src/openquantum/reversible_arithmetic.py` implements all three in-place modular adders (Draper QFT, Cuccaro `MAJ`/`UMA`, and Gidney's optimized $4n - 4\,T$ temporary logical-AND adder), an $O(n)$-Toffoli constant-threshold comparator $[x < K]$, and Babbush–Gidney unary-iteration QROM with full-reversal and measurement-assisted unlookup purely from elementary gates (`h, x, s, sdg, t, tdg, cp, cx, cz, ccx, swap, measure, if_test`) with zero opaque `QFTGate` or `UnitaryGate` blocks. Exhaustive basis and coherent Kraus branch checks are bounded to $n \le 4$ (`MAX_DENSE_QUBITS = 11`), while scalable logical generation runs cleanly up to $n = 32$ bits (95 logical qubits) without allocating statevectors.
:::

## Reversibility and Bennett uncomputation

Any irreversible classical computation $f : \{0, 1\}^n \to \{0, 1\}^m$ can be embedded into a unitary map $U_f \lvert x\rangle\lvert 0\rangle\lvert 0\rangle_{\mathrm{work}} = \lvert x\rangle\lvert f(x)\rangle\lvert g(x)\rangle_{\mathrm{work}}$, where $g(x)$ collects intermediate carries and scratch bits. Leaving the garbage register $\lvert g(x)\rangle_{\mathrm{work}}$ entangled with $\lvert x\rangle$ destroys quantum interference between different computational branches whenever the algorithm later applies a Hadamard transform or inverse QFT.

Bennett's **compute–copy–uncompute** construction eliminates garbage cleanly {cite:p}`prim2_bennett_1973`:

1. **Compute:** Run the forward reversible network to obtain $\lvert x\rangle\lvert 0\rangle\lvert g(x)\rangle \mapsto \lvert x\rangle\lvert f(x)\rangle\lvert g(x)\rangle$.
2. **Copy out:** XOR the desired output $\lvert f(x)\rangle$ into a clean target register using transversal $CX$ gates: $\lvert x\rangle\lvert f(x)\rangle\lvert g(x)\rangle\lvert y\rangle \mapsto \lvert x\rangle\lvert f(x)\rangle\lvert g(x)\rangle\lvert y \oplus f(x)\rangle$.
3. **Uncompute:** Apply the exact inverse circuit $U_f^\dagger$ to restore every intermediate carry and scratch wire back to $\lvert 0\rangle$.

Uncomputation roughly doubles the logical gate count of naive reversible subroutines, which is why modern quantum arithmetic focuses heavily on **in-place** adders, **measurement-assisted uncomputation**, and **shared or lazy cleanup** that avoid full reversal of non-Clifford gates.

## Core arithmetic building blocks

All three adders below implement the exact in-place $n$-bit modular addition

$$
\lvert a\rangle_n \lvert b\rangle_n \lvert 0\rangle_{\mathrm{anc}} \longmapsto \lvert a\rangle_n \lvert (a + b) \bmod 2^n\rangle_n \lvert 0\rangle_{\mathrm{anc}},
$$

with little-endian wire ordering (`a[0]`, `b[0]` least significant) and guaranteed clean ancilla restoration.

### Fourier-basis addition (Draper)

Draper's adder performs addition in the phase domain {cite:p}`prim2_draper_2000`. Applying an explicit elementary QFT (`H`, `CP`, `SWAP`) to the target register maps $\lvert b\rangle \mapsto \frac{1}{\sqrt{2^n}}\sum_k e^{2\pi i b k / 2^n}\lvert k\rangle$. Adding a second quantum register $\lvert a\rangle$ then applies controlled phase rotations $\mathrm{CP}(\pi / 2^{j-k})$ from `a[k]` to `b[n-1-j]` for $0 \le k \le j \le n-1$, followed by the exact inverse QFT.

- **Strength:** Zero carry ancillas ($2n$ logical qubits total)—minimum logical qubit width.
- **Weakness:** Requires $\frac{3}{2}n^2 - \frac{1}{2}n$ controlled phase gates, producing $O(n^2)$ arbitrary-angle `RZ` rotations that explode into thousands of synthesized $T$ states under fault tolerance.

### Ripple-carry Boolean addition (Cuccaro `MAJ`/`UMA`)

Cuccaro, Draper, Kutin, and Moulton construct an in-place $n$-bit ripple-carry adder using only **one carry ancilla** ($2n+1$ wires total) by chaining two 3-qubit Boolean primitives: `MAJ(c, b, a)` (`CX(a,b), CX(a,c), CCX(c,b,a)`) sweeping from LSB to MSB, followed by `UMA(c, b, a)` (`CCX(c,b,a), CX(a,c), CX(c,b)`) sweeping back in reverse {cite:p}`prim2_cuccaro_2004`.

Each bit slice requires two Toffoli (`CCX`) gates, yielding **$2n$ Toffolis** ($14n$ literal $T/T^\dagger$ gates under the standard 7-$T$ Toffoli decomposition) and linear $O(n)$ depth—with **zero arbitrary-angle rotations**. (For modular $\bmod 2^n$ addition without carry-out, canceling the adjacent MSB `MAJ`/`UMA` Toffolis further trims $2n \to 2n-2$ Toffolis, or $14n-14\,T$; we retain the full $2n$ textbook sweep in our matched benchmark.)

### Temporary logical AND and measurement-assisted uncomputation (Gidney)

A standard Toffoli gate requires $7\,T$ gates on an arbitrary target state, or only **$4\,T$ gates** when writing into a clean $\lvert 0\rangle$ ancilla. Gidney combined this with the carry recurrence $c_{k+1} = c_k \oplus \bigl((a_k \oplus c_k) \wedge (b_k \oplus c_k)\bigr)$ so every bit slice needs only **one** temporary logical-AND compute–uncompute pair {cite:p}`prim2_gidney_2018`:

1. **Compute (`AND`):** Write $x \wedge y$ into a clean helper $\lvert 0\rangle_h$ via `H(h), T(h), CX(y,h), Tdg(h), CX(x,h), T(h), CX(y,h), Tdg(h), H(h), Sdg(h)`—strictly **$4\,T/T^\dagger$ gates**.
2. **Uncompute (`AND` $^\dagger$):** Apply `H(h)` and measure $h$ in the $Z$ basis. On outcome $m = 1$, apply the purely **Clifford** phase fixup `CZ(x, y)` and reset `X(h)`. Both branches $m \in \{0, 1\}$ yield the exact unitary erasure channel $\lvert x, y, x\wedge y\rangle \mapsto \lvert x, y, 0\rangle$ on arbitrary coherent superpositions.

Across an $n$-bit modular adder, $n - 1$ clean carry helpers achieve **exactly $4n - 4$ literal $T/T^\dagger$ gates** and **zero arbitrary rotations**—cutting Toffoli/$T$ cost by $3.5\times$–$4.0\times$ relative to Cuccaro at the cost of $n - 1$ clean ancillas and $n - 1$ mid-circuit measurements with classical Clifford feedforward.

![3-bit Cuccaro MAJ/UMA ripple-carry adder vs. 3-bit Gidney 4-T temporary logical-AND adder with measurement-assisted uncomputation](../../assets/generated/primitives-arithmetic/adder-circuits-comparison.svg)

### Constant-threshold comparators and unary-iteration QROM

- **Constant-threshold comparator $[x < K]$:** Using a ripple-borrow chain mirroring binary subtraction $x - K$, each bit $i \in \{1,\ldots,n-1\}$ propagates borrow $b_{i+1} = (\neg x_i \wedge b_i)$ when $K_i = 0$ or $b_{i+1} = 1 \oplus (x_i \wedge \neg b_i)$ when $K_i = 1$ using 1 Toffoli per bit, writes the final MSB borrow directly into the target flag, and uncomputes all $n - 1$ borrow ancillas cleanly back to $\lvert 0\rangle$ in at most $2n - 3$ Toffoli gates {cite:p}`prim2_stamatopoulos_2020`.
- **Unary-iteration QROM and measurement-assisted unlookup:** To load an $M = 2^k$-entry classical table $\lvert \ell\rangle_k \lvert 0\rangle_w \mapsto \lvert \ell\rangle_k \lvert T[\ell]\rangle_w$, Babbush–Gidney unary iteration walks a binary tree over the address bits using `CX(parent, elbow)` for zero-Toffoli left-to-right branch transitions, needing only $M - 2$ logical-AND compute/uncompute pairs ($4(M-2)\,T$ with Gidney temporary ANDs, vs. $14(M-2)\,T$ with unitary `CCX`) {cite:p}`prim2_babbush_qrom_2018`. To **uncompute (unlookup)** the $w$-bit data register, measuring `data` in the $X$ basis yields bitstring $m \in \{0, 1\}^w$ and kicks a known Boolean phase $(-1)^{m \cdot T[\ell]}$ onto the address register {cite:p}`prim2_gidney_2019,prim2_gidney_ekera_2021`. Expanding $m \cdot T[\ell] \pmod 2$ in its $\mathbb{F}_2$ algebraic normal form (ANF) corrects the phase with **zero $T$ gates** for $M = 4$ ($k = 2$, pure Clifford `Z`/`CZ`) and at most **one 4-$T$ `CCZ`** for $M = 8$ ($k = 3$).

## Worked circuits and independent classical checks

### 1. Exhaustive basis and coherent superposition verification ($n = 2, 3, 4$)

Every adder is verified exhaustively over all $2^{2n}$ basis inputs ($16, 64, 256$) **and** on deterministic random-phase uniform superpositions. Gidney's dynamic circuit is verified via exact recursive Kraus branch simulation across all $2^{n-1}$ measurement trajectories:

| Adder family | $n$ | Qubits | Basis inputs checked | Kraus branches | Max basis error | Max coherent branch error | Min $P(\text{anc} = 0)$ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Draper QFT | 2 | 4 | 16 | 1 | $4.06 \times 10^{-16}$ | $4.27 \times 10^{-16}$ | 1.0000000000 |
| Cuccaro `MAJ`/`UMA` | 2 | 5 | 16 | 1 | $0.00$ | $0.00$ | 1.0000000000 |
| Gidney 4-$T$ AND | 2 | 5 | 16 | 2 | $1.35 \times 10^{-16}$ | $1.97 \times 10^{-16}$ | 1.0000000000 |
| Draper QFT | 3 | 6 | 64 | 1 | $6.92 \times 10^{-16}$ | $6.04 \times 10^{-16}$ | 1.0000000000 |
| Cuccaro `MAJ`/`UMA` | 3 | 7 | 64 | 1 | $0.00$ | $0.00$ | 1.0000000000 |
| Gidney 4-$T$ AND | 3 | 8 | 64 | 4 | $2.25 \times 10^{-16}$ | $2.24 \times 10^{-16}$ | 1.0000000000 |
| Draper QFT | 4 | 8 | 256 | 1 | $1.00 \times 10^{-15}$ | $8.12 \times 10^{-16}$ | 1.0000000000 |
| Cuccaro `MAJ`/`UMA` | 4 | 9 | 256 | 1 | $0.00$ | $0.00$ | 1.0000000000 |
| Gidney 4-$T$ AND | 4 | 11 | 256 | 8 | $2.60 \times 10^{-16}$ | $2.60 \times 10^{-16}$ | 1.0000000000 |

Every measurement branch of Gidney's adder reproduces the exact coherent phase superposition to $\le 2.60 \times 10^{-16}$ with clean ancilla restoration probability $1.0000000000$ (zero garbage entanglement).

### 2. Constant-threshold comparator and QROM lookup / unlookup checks

- **Comparators:** Checked on $(n=3, K=5)$ (3 `CCX`), $(n=4, K=11)$ (5 `CCX`), $(n=4, K=8)$ (5 `CCX`), and edge thresholds $K=0, 16$ (0 `CCX`): coherent error is identically **$0.00$** with $P(\text{borrow} = 0) = 1.0$.
- **Unary-iteration QROM ($w = 4$-bit words):** Verified on 4-entry table `[5, 12, 3, 9]` and 8-entry table `[13, 6, 15, 2, 11, 4, 9, 1]`:

| QROM table size $M$ | Forward coherent error | Meas. unlookup max branch error | Lookup + full-rev (`CCX`) $T$ | Lookup + full-rev (4-$T$ AND) $T$ | Lookup + meas. unlookup (joint ANF) $T$ | Unlookup-only $T$ (meas. vs. rev.) |
|---:|---:|---:|---:|---:|---:|---|
| 4 ($k=2$) | $2.25 \times 10^{-16}$ | $3.10 \times 10^{-16}$ | 56 | 16 | **8** | **0** vs. 8 (Clifford only) |
| 8 ($k=3$) | $3.68 \times 10^{-16}$ | $5.71 \times 10^{-16}$ | 168 | 48 | **28** | **4** vs. 24 ($6\times$ cheaper) |

## End-to-end resource analysis

### Scalable logical circuit comparison ($n = 2 \ldots 32$ bits)

Compiling all three adder architectures to the elementary `ROTATION_BASIS` across $n \in \{2, 4, 6, 8, 12, 16, 24, 32\}$ without allocating statevectors above $n = 4$ exposes the sharp crossover between width, rotations, and non-Clifford gates:

| $n$ | Adder | Logical qubits | Ancillas | Compiled `CX` | Explicit `T+Tdg` | Arbitrary `RZ` | Mid-circuit meas. | Compiled depth |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 4 | Draper QFT | 8 | 0 | 56 | 0 | 66 | 0 | 78 |
| 4 | Cuccaro `MAJ`/`UMA` | 9 | 1 | 64 | 56 | 0 | 0 | 97 |
| 4 | Gidney 4-$T$ AND | 11 | 3 | 27 | 12 | 0 | 3 | 38 |
| 8 | Draper QFT | 16 | 0 | 208 | 0 | 276 | 0 | 174 |
| 8 | Cuccaro `MAJ`/`UMA` | 17 | 1 | 128 | 112 | 0 | 0 | 193 |
| 8 | Gidney 4-$T$ AND | 23 | 7 | 67 | 28 | 0 | 7 | 90 |
| 16 | Draper QFT | 32 | 0 | 800 | 0 | 1,128 | 0 | 366 |
| 16 | Cuccaro `MAJ`/`UMA` | 33 | 1 | 256 | 224 | 0 | 0 | 385 |
| 16 | Gidney 4-$T$ AND | 47 | 15 | 147 | 60 | 0 | 15 | 194 |
| 32 | Draper QFT | 64 | 0 | 3,136 | 0 | 4,560 | 0 | 750 |
| 32 | Cuccaro `MAJ`/`UMA` | 65 | 1 | 512 | 448 | 0 | 0 | 769 |
| 32 | Gidney 4-$T$ AND | 95 | 31 | 307 | 124 | 0 | 31 | 402 |

At $n = 32$ bits, Gidney uses $31$ extra clean ancillas ($95$ vs. $64$ logical qubits), yet cuts explicit $T$ gates by **$3.61\times$** versus Cuccaro ($448 \to 124$), cuts `CX` gates by **$10.2\times$** versus Draper ($3{,}136 \to 307$), cuts circuit depth nearly in half versus both ($769 \to 402$), and eliminates all $4{,}560$ arbitrary rotations of Draper.

![Logical scaling across n=2..32 bits for Draper, Cuccaro, and Gidney adders](../../assets/generated/primitives-arithmetic/arithmetic-logical-scaling.svg)

### Matched 8-bit Microsoft QDK 1.34.0 surface-code shootout

To measure how these logical tradeoffs translate into **physical** surface-code resources, we run the pinned Microsoft QDK 1.34.0 rotated surface-code estimator (`GateBased`, 100 ns gate / 500 ns measurement, `RoundBasedFactory`, `PSSPC`, `UnionBound` with synthesis allowance $\varepsilon_{\mathrm{syn}} = 10^{-4}$ and $1\%$ physical fault budget per execution) on the **exact same 8-bit addition task ($n = 8$)** across all three adders at $p = 10^{-3}$ and $p = 10^{-4}$ {cite:p}`ft_beverland_2022,ft_litinski_2019`:

| 8-bit adder | Physical error $p$ | Logical qubits | Canonical `T` / `RZ` / `Meas` | Total modeled $T$ states | Code distance $d$ (min-$q$) | Min peak physical qubits | Runtime at min-$q$ (ms) | Fastest runtime (ms) [qubits] |
|---|---:|---:|---|---:|---:|---:|---:|---|
| Draper QFT | $10^{-3}$ | 16 | 63 / 189 / 16 | 3,087 | 19 | 122,605 | 26.068 | 15.092 [171,845] |
| Cuccaro `MAJ`/`UMA` | $10^{-3}$ | 17 | 112 / 0 / 17 | 112 | 11 | 42,367 | 1.419 | 1.161 [46,367] |
| **Gidney 4-$T$ AND** | $10^{-3}$ | 23 | **28 / 0 / 23** | **28** | **9** | **17,661** | **0.459** | **0.357 [44,717]** |
| Draper QFT | $10^{-4}$ | 16 | 63 / 189 / 16 | 3,087 | 9 | 23,905 | 12.348 | 6.860 [31,605] |
| Cuccaro `MAJ`/`UMA` | $10^{-4}$ | 17 | 112 / 0 / 17 | 112 | 5 | 4,683 | 0.645 | 0.645 [4,683] |
| **Gidney 4-$T$ AND** | $10^{-4}$ | 23 | **28 / 0 / 23** | **28** | **3** | **4,437** | **0.153** | **0.153 [4,437]** |

**The central co-design takeaway:** Minimizing *logical* qubits is actively counterproductive under a rotated surface code. Although Gidney's 8-bit adder uses **44% more logical qubits** than Draper (23 vs. 16) and **35% more** than Cuccaro (23 vs. 17), its $110\times$ lower magic-state demand versus Draper ($28$ vs. $3{,}087$) and $4.0\times$ lower demand versus Cuccaro ($28$ vs. $112$) shrinks both distillation factories and the required surface-code distance ($d = 9$ vs. $11$ vs. $19$ at $p = 10^{-3}$). As a result, **Gidney wins simultaneously on physical qubits AND runtime**: $6.94\times$ fewer physical qubits and $56.8\times$ faster than Draper at $p = 10^{-3}$ ($2.40\times$ fewer physical qubits and $3.09\times$ faster than Cuccaro), and $80.7\times$ faster than Draper at $p = 10^{-4}$!

![Matched 8-bit Microsoft QDK 1.34.0 surface-code Pareto frontier and QROM unlookup T-count collapse](../../assets/generated/primitives-arithmetic/arithmetic-qdk-pareto.svg)

### Explicit QDK dynamic-circuit modeling note and exclusions

1. **Modeling Gidney's measurement-assisted uncomputation in QDK 1.34.0:** QDK's `OpenQASMApplication` / `PSSPC` static trace model accepts only final measurements and rejects mid-circuit `if_else` branching. Our exact dynamic 8-bit circuit with mid-circuit X-basis helper measurements and conditional `CZ`/`X` feedback is exported as `gidney-n8-dynamic.qasm` (and verified via full Kraus branch simulation up to $n = 4$). For QDK physical estimation, we supply the exact resource-matched static trace `gidney-n8-qdk.qasm` carrying identical logical width (23 qubits), identical non-Clifford count (28 literal `T`/`Tdg`, 0 `RZ`, 0 `CCX`), worst-case Clifford `CZ` fixups, and identical total measurement count (23 `MEAS_Z` = 16 final data readouts + 7 helper X-basis measurements). Because QDK PSSPC abstracts Clifford gates into Pauli frames and ignores dynamic control-flow scheduling, **classical feedforward reaction-time latency** between each helper measurement and conditional `CZ` fixup is **excluded** from the QDK runtime above and must be budgeted on real control hardware (typically $\sim 1$–$10\,\mu\text{s}$ per reaction, i.e., $7$–$70\,\mu\text{s}$ across $n - 1 = 7$ reactions—still far below Cuccaro's $1.419\,\text{ms}$ runtime at $p = 10^{-3}$).
2. **Additional exclusions:** The conditional surface-code projections exclude input state preparation of specific integers $(a, b)$, Qiskit compilation time, classical syndrome decoding hardware outside the QDK model, and synthesis sequence certification for Draper's 189 arbitrary `RZ` rotations (QDK models their cost via its mean random-angle `PSSPC` linear fit at $16\,T$/rotation).

## Comparative summary of reversible arithmetic families

| Arithmetic primitive | Extra ancilla width | Non-Clifford ($T$ / Toffoli) cost | Arbitrary rotations | Logical depth | Primary tradeoff & handbook chapter |
|---|---:|---:|---:|---:|---|
| Draper Fourier addition | $0$ | $0$ exact $T$ (before synthesis) | $O(n^2)$ | $O(n^2)$ | Minimal logical width; synthesis-dominated under FT ([Shor factoring](../shor.md)) |
| Cuccaro ripple-carry (`MAJ`/`UMA`) | $1$ carry | $2n$ Toffoli ($14n\,T$) | $0$ | $O(n)$ | Rotation-free Boolean arithmetic ([Ripple arithmetic](../shor/ripple-arithmetic.md)) |
| Gidney temporary / measured-AND | $n - 1$ clean helpers | $4n - 4\,T$ | $0$ | $O(n)$ | Lowest $T$, smallest physical qubits & fastest FT runtime ([Measured-AND](../shor/measured-and.md)) |
| Unary-iteration QROM + meas. unlookup | $k - 1$ elbows | $4(M-2)\,T$ lookup + $O(\sqrt{M})\,T$ unlookup | $0$ | $O(M)$ | Amortizes table loading; Clifford/cubic unlookup ([Windowed arithmetic](../shor/windowed-arithmetic.md)) |
| Constant-threshold comparator $[x < K]$ | $n - 1$ borrow | $\le 2n - 3$ Toffoli | $0$ | $O(n)$ | Drives threshold flags & payoffs ([Finance](../finance.md)) |
| SelectSwap QROM (`clean_xor` / `dirty_xor`) | $\lambda w + k_{\mathrm{hi}}-1$ | $O(M/\lambda + \lambda w)$ | $0$ | $O(\sqrt{Mw})$ | Cuts $M=256$ Toffolis by $2.89\times$ at $\lambda=8$ |

## Circuit-level SelectSwap QROM (clean and dirty ancillas)

Unary-iteration QROM minimizes qubit width ($k + w + k - 1$ logical qubits) at linear $O(M)$ Toffoli cost. **SelectSwap QROM** splits the $k$-bit address into $k - s$ upper select bits and $s = \log_2 \lambda$ lower swap bits, loading $\lambda$ parallel $w$-bit words per unary-iteration leaf and routing the target word into output slot $0$ through a binary controlled-SWAP network of $(\lambda - 1)w$ elementary Fredkin gates (`CX; CCX; CX`).

`build_select_swap_qrom` in `src/openquantum/reversible_arithmetic.py` implements both clean-ancilla XOR lookup (`mode="clean_xor"`) and the Low–Kliuchnikov–Schaeffer dirty-ancilla toggle protocol (`mode="dirty_xor"`), which preserves an *arbitrary unknown entangled state* on the $\lambda w$ borrowed bank ancillas:

- **Coherent & entangled dirty-ancilla verification ($M=8, w=2, \lambda=2$):** Exact Kraus/statevector simulation confirms coherent state error $\le 5.8 \times 10^{-16}$ and fidelity $1.000000000000$ for both `clean_xor` and `dirty_xor` (with both unitary `ccx` and Gidney 4-$T$ `measured_and` select steps).
- **Exact compiled space–time trade-off at $M = 256, w = 4$ (`clean_xor`):**

| Swap width $\lambda$ | Logical qubits | Bank ancillas | Exact `CCX` | $7T/\mathrm{CCX}$ equiv. | Depth | Reduction vs. unary ($\lambda=1$) |
|---:|---:|---:|---:|---:|---:|---:|
| $1$ (Unary QROM) | 19 | 0 | 508 | 3,556 | 1,283 | $1.00\times$ |
| $2$ | 26 | 8 | 512 | 3,584 | 1,798 | $0.99\times$ |
| $4$ | 33 | 16 | 272 | 1,904 | 1,424 | $1.87\times$ |
| **$8$ ($\approx \sqrt{M/w}$)** | **48** | **32** | **176** | **1,232** | **1,248** | **$2.89\times$** |
| $16$ | 79 | 64 | 176 | 1,232 | 1,176 | $2.89\times$ |
| $32$ | 142 | 128 | 272 | 1,904 | 1,168 | $1.87\times$ |

[Benchmark data (JSON)](../../assets/generated/frontiers-2026/selectswap-qrom.json)

![SelectSwap QROM Toffoli vs logical qubit trade-off across swap width lambda at M=256, w=4](../../assets/generated/frontiers-2026/selectswap-qrom-tradeoff.svg)

## Verification and formalization

**Status: bounded exhaustive/Kraus/QDK tests verified AND arbitrary-$n$ symbolic primitives mechanically proved in Lean 4 (`OpenQuantumFormal.Primitives.ReversibleArithmetic`).**

In addition to the 25 Python tests in `tests/test_reversible_arithmetic.py`, our standalone Lean 4 library (`formal/OpenQuantumFormal/Primitives/ReversibleArithmetic.lean`, pinned `v4.34.0-rc2`, zero `sorry`, zero custom axioms) proves symbolically for **all** $n, m, w \in \mathbb{N}$:

- Generic Bennett compute–copy–uncompute (`bennett_uncompute`, `bennett_circuit_uncompute`),
- Arbitrary-$n$-bit Cuccaro `MAJ`/`UMA` addition and exact $2n$ Toffoli count (`cuccaro_maj_uma_correct`, `cuccaro_toffoli_count`),
- Arbitrary-$n$-bit ripple-borrow threshold comparator with clean ancilla restoration (`comparator_lt_correct`),
- Arbitrary-width unary-iteration QROM lookup (`qrom_unary_lookup_correct`),
- Exact **quantum-amplitude** Gidney $4$-$T$ temporary logical-AND (`gidney_compute_and_quantum_exact`) and $0$-$T$ measurement-assisted $CZ$ phase fixup (`gidney_uncompute_and_measurement_exact`, `gidney_uncompute_and_branch_prob`) over $D_8 = \mathbb{Z}[\zeta_8, \tfrac{1}{2}]$, with the literal 10-gate sequence cross-checked against `append_compute_and` in `scripts/verify_lean_proofs.py` ([verification receipt](../../assets/generated/formal-primitives/verification.json)).

*Scope boundary:* The Lean proofs cover exact mathematical/quantum circuit semantics and checked gate lists; full Qiskit transpiler equivalence, Draper floating-point rotation synthesis, and QDK physical models remain validated by tests rather than Lean.

All 25 tests in `tests/test_reversible_arithmetic.py` pass and independently verify:

- Pure elementary-gate compliance across all adders, comparators, and QROM circuits up to $n = 16$ (zero `QFTGate`, `UnitaryGate`, `Initialize`, or custom opaque blocks).
- Exhaustive correctness on all $2^{2n}$ basis states AND random-phase coherent superpositions for Draper, Cuccaro, and Gidney at $n = 2, 3, 4$, confirming $\le 1.0 \times 10^{-15}$ error across all $2^{n-1}$ Kraus branches and $P(\text{anc} = 0) = 1.0$.
- Closed-form $14n\,T$ (Cuccaro) and $4n - 4\,T$ (Gidney) counts up to $n = 32$ bits, exact $[x < K]$ comparator correctness across interior and boundary thresholds, 4-entry and 8-entry QROM lookup + measurement-assisted ANF unlookup coherence to $< 10^{-14}$, strict dense-simulation guards (`MAX_DENSE_ADDER_BITS = 4`, `MAX_DENSE_QUBITS = 11`), and matched 8-bit Microsoft QDK 1.34.0 resource orderings.

All 5 code cells of `notebooks/reversible_arithmetic.ipynb` execute cleanly from a fresh kernel with zero errors.

## Reproduce and downloads

From a project checkout using the locked Python 3.12 environment:

```bash
.venv/bin/python scripts/generate_reversible_arithmetic.py
.venv/bin/python -m pytest -q tests/test_reversible_arithmetic.py
.venv/bin/python -m jupyter nbconvert --to notebook --execute --inplace notebooks/reversible_arithmetic.ipynb
```

## References

```{bibliography}
:filter: docname in docnames
```
