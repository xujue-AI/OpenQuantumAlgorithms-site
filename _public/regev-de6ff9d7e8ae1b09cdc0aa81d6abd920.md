---
title: "Regev sampling and lattice recovery"
description: "An original bounded Gaussian/modular-product/Fourier circuit, exact LLL recovery, and explicit limits on arithmetic and physical costs."
downloads:
  - file: ../../notebooks/regev_factoring.ipynb
    title: "Regev sampler notebook"
  - file: ../../assets/generated/openquantum-code.zip
    title: "Python implementation and tests"
---

:::{note} Executed scope

The fixed $N=35$ example has an actual **28-wire** Gaussian, reversible modular-product and Fourier circuit. Its complete ideal output law is checked by bounded sparse simulation of literal gates against an independent modular-fiber Fourier calculation. Seeded draws from that law feed exact integer/rational LLL, the Gram–Schmidt prefix rule, and modular/gcd certificates. Seed 7 returns factors 5 and 7 from its first six samples.

The implementation uses the book's slower ripple modular multipliers and an explicit Gaussian table loader. Regev's efficient approximate preparation and faster small-product arithmetic remain unimplemented. The tiny parameters do not admit the paper's full noisy-recovery regime. Continuous rotations remain unsynthesized; the original packet supplies no physical estimate; the separate source-matched study below evaluates conditional resources. Hardware measurements and a reproduced formal proof remain unavailable.
:::

## Motivation and intuition

A single modular-power period is one-dimensional. Regev replaces it with relations among several small integers: a vector of exponents can make their product equal one modulo the integer being factored. A Gaussian superposition and several Fourier transforms reveal approximate points of the dual relation lattice. Classical lattice reduction then seeks a useful relation {cite:p}`shor_regev2025`.

A relation among squares can expose a nontrivial square root of one. Let the supplied distinct primes be $b_1,\ldots,b_d$, and write $a_i=b_i^2$. Define

$$
h(u)=\prod_{i=1}^d a_i^{u_i}\bmod N,
\qquad \mathcal L=\{u\in\mathbb Z^d:h(u)=1\}.
$$

For a recovered $u\in\mathcal L$, the value $r=\prod_i b_i^{u_i}\bmod N$ obeys $r^2=1\pmod N$. A value outside $\{1,-1\}$ can give a factor through $\gcd(r-1,N)$. The implementation checks this certificate before accepting a factor. Even inputs and exact perfect powers are resolved classically; a gcd screen on each supplied prime also runs before quantum work. These branches retain zero quantum-sample costs. The nontrivial quantum factoring promise concerns odd composite inputs that are not perfect powers; prime inputs have no nontrivial factor.

## Fundamental sampler and complexity

The input includes $N$, the prime roots, grid width $\ell$, Gaussian radius $R$, a declared short-vector bound $T$, and a maximum batch count. Let $n=\lceil\log_2N\rceil$ and $D=2^\ell$. The supported sampling parameters satisfy

$$
R>\sqrt{2d},\qquad 2\sqrt d\,R\le D<4\sqrt d\,R.
$$

The Gaussian is an **amplitude** convention. With $x_i\in\{0,\ldots,D-1\}$ encoding the centered integer $z_i=x_i-D/2$, the input state is

$$
|G_R\rangle=C^{-1/2}\sum_x
  \exp\!\left(-\frac{\pi\|x-D\mathbf1/2\|^2}{R^2}\right)|x\rangle,
\quad
C=\sum_x \exp\!\left(-\frac{2\pi\|x-D\mathbf1/2\|^2}{R^2}\right).
$$

The loader therefore uses squared Gaussian amplitudes for its conditional probabilities. It constructs each coordinate with explicit controlled $R_Y$ gates; no dense state-preparation gate is appended. The modular register starts at one. The actual oracle computes

$$f(x)=\prod_i a_i^{x_i}\bmod N,$$

using only constants derived from the input. Adding $D/2$ to the centered exponents avoids negative quantum exponent registers. Each coordinate receives a **positive-sign** Fourier transform, with kernel $D^{-1/2}e^{2\pi ixy/D}$. The measured coordinate divided by $D$ is the classical lattice sample. All registers, including the modular result and arithmetic workspace, have terminal readouts; recovery uses the coordinate outcomes.

For the paper's efficient implementations, the circuit cost is

$$
O\!\left(\log D\,[d\log^3d+d\log\log D+n\log n]
+d\,\mathrm{poly}(\log d)\right).
$$

Taking $d$ near $\sqrt n$ and $R=\exp(C_0\sqrt n)$ gives the cited improved circuit scaling under the paper's number-theoretic assumption {cite:p}`shor_regev2025`. That cost requires its approximate Gaussian preparation and arithmetic construction. Our materialized counts pay for different implementations.

## Actual arithmetic and the important implementation distinction

The current circuit applies controlled multiplication by each
$a_i^{2^j}\bmod N$, then reverses the arithmetic workspace. It reuses the original [ripple arithmetic](ripple-arithmetic.md): compute the product, swap under the exponent control, and uncompute with the inverse multiplier. There is no modular lookup table or dense arithmetic gate.

Regev's faster construction instead processes exponent bits from most significant to least significant, squares an accumulator, and multiplies it by a binary-tree product of the selected **small raw** $a_i$. Its small-product tree and fast integer multiplication are not implemented here. Reducing $a_i$ modulo $N$ gives valid circuit constants, but does not justify transferring that faster arithmetic cost. Raw squared-prime bit lengths and reduced constants are recorded separately.

Each coordinate has $D-1$ Gaussian tree nodes before gate lowering. Their elementary decompositions and all modular calls are counted by the generator. The explicit loader pays for a classical Gaussian table and can grow exponentially in $\ell$; it does not inherit the paper's efficient preparation claim.

(regev-small-circuit)=
## Small circuit and independent answer

The fixed input is

$$N=35,\quad b=(2,3),\quad a=(4,9),\quad d=2,\quad D=8,\quad R=5/2,\quad T=2.$$

Neither supplied prime has a nontrivial gcd with 35. The source uses six coordinate wires, six modular-result wires and sixteen arithmetic-work wires. Initial resets, Gaussian loading, every controlled multiplication, workspace cleanup, both Fourier transforms and all 28 readouts are present.

```{figure} ../../assets/generated/shor/regev/overview.svg
:alt: Original macro view of the actual Gaussian registers, reversible modular multipliers, positive Fourier transforms, resets and readouts.

Original circuit overview. Boxes group gates for readability; the complete definitions are in the measured QASM and Python source.
```

```{figure} ../../assets/generated/shor/regev/gaussian-circuit.svg
:alt: Actual three-wire controlled-RY Gaussian preparation circuit generated from the fixed radius and grid.

One actual coordinate loader. The full sampler uses two copies.
```

The independent calculation groups centered Gaussian amplitudes by their classical modular image. It Fourier-transforms each fiber and sums squared amplitudes over the discarded image:

$$p(y)=\frac{1}{C D^d}\sum_e\left|
\sum_{x:f(x)=e}\exp\!\left(-\frac{\pi\|x-D\mathbf1/2\|^2}{R^2}\right)
 e^{2\pi i\langle y,x\rangle/D}\right|^2.$$

This reference evaluates modular powers directly and never imports the quantum arithmetic constructor. The source check retains complex gate phases and rejects dirty arithmetic workspace.

| Fixed observed check | Result |
|---|---|
| Complete source size | 18,241 primitives on 28 wires |
| Largest output-probability discrepancy | $2.78\times10^{-17}$ |
| Arithmetic workspace-zero probability | Within $9\times10^{-16}$ of one |
| Seeded recovery | First six ideal-law samples return factors 5 and 7 |

These are bounded CPU simulation and classical sampling results. No QPU shots were taken. Initial resets are included and checked from the declared zero input; this sparse pure-state validation does not model a general dirty-input reset or reset noise.

## Genuine lattice reduction and factor certificates

Recovery consumes exactly $m=d+4$ fresh coordinate samples per batch. Write the samples as $y_i/D$, put them into the rows of $Y$, and use the implementation's rational scale $S=R=s/t$. Its integer row basis is

$$
B_{\rm int}=\begin{pmatrix}
 tD I_d & sY^T\\
 0 & sD I_m
\end{pmatrix}.
$$

This clears the denominators of the lattice embedding in the paper. The code runs original exact-rational LLL with Lovász parameter $3/4$, using integer row operations and exact Gram–Schmidt coefficients. It then applies the published prefix rule rather than choosing only the shortest reduced row {cite:p}`shor_regev2025`.

For the supplied relation bound, use

$$T_{\rm lift}^2=T^2(1+mS^2\delta^2),\qquad
\delta^2=d/(2R^2),\qquad k=d+m.$$

The prefix stops before the first Gram–Schmidt squared norm reaching
$(tD)^2 2^k T_{\rm lift}^2$. Each selected row is projected onto its first $d$ coordinates and divided by $tD$. The implementation checks integrality, recomputes the modular relation, and verifies any resulting square root and gcd. Failed candidates and unsuccessful batches remain recorded. It neither enumerates relation vectors nor feeds known factors or orders into recovery.

For illustration, $u=(1,1)$ satisfies $4\cdot9=1\pmod{35}$ and gives $r=6$; $\gcd(5,35)=5$ and $\gcd(7,35)=7$. The actual selected prefix vectors and certificates are in [the complete result](../../assets/generated/shor/regev/results.json).

The small sampling parameters do not establish the paper's recovery theorem. The record keeps its sufficient-regime diagnostic separate from the unproved short-vector conjecture. A successful finite certificate validates those factors; a general factoring-success bound and the efficient-arithmetic claim remain unavailable for this implementation.

(regev-resource-scaling)=
## End-to-end resource analysis and fault tolerance

One complete sample occupies

$$q=d\ell+3n+4$$

quantum wires. A provision of $B$ batches charges all $B(d+4)$ fresh sample circuits, including unsuccessful batches and every reset/readout. The default $B=8$ provision reserves 48 samples and 875,568 source primitive applications, even though the recorded seeded run stops after six samples. Classical gcd screening, modular-power constants, exact lattice work and final certificate checks are separate costs.

The generator records actual source and lowered gate counts, depth, raw constants and classical wall times. The fixed Clifford+T part of the arithmetic is expanded, while remaining $P/R_Y/R_Z$ rotations are continuous. The proposed total synthesis allowance is divided across all provisioned rotation occurrences. That allocation has not been realized by a full set of checked approximants. The original physical-failure budget has no evaluated surface-code model in that packet; the new resource study below has a separate conditional allocation.

The [resource ledger](../../assets/generated/shor/regev/resources.json) and [size table](../../assets/generated/shor/regev/scaling.csv) vary the modulus width, coordinate count and grid. Rows label materialization, simulation and refusal separately. A larger materialization is not a factor-success observation. The present ripple oracle has $d\ell$ controlled-multiplier calls, with $O(d\ell n^2)$ ripple source work, plus $O(d\ell^2)$ Fourier gates and the explicitly paid Gaussian loader.

**The original packet contains no physical price; the separate source-matched study below evaluates conditional resources and preserves unsuccessful or unavailable target contracts.** Full rotation synthesis, factory selection, code distance, routing, controller/readout latency and physical faults must be evaluated at the same input, accuracy and success assumptions before comparison. The existing surface-code baseline remains frozen; this page borrows no physical runtime or advantage claim from another Shor or Regev report. Offline coefficient/circuit compilation wall time is reported separately from quantum runtime.

## Classical simulation and available formalization

The sparse validator follows the literal primitive stream from the zero state, with limits of 8,192 nonzero amplitudes and 20 million gate-state applications. The independent fiber reference is limited to 4,096 grid points. A separate Qiskit full-statevector comparison requires at most sixteen wires and its own work bound; it is not claimed for the 28-wire default. The notebook draws the three-wire loader and freshly executes the bounded full sampler, independent fiber check and seeded lattice recovery. This sparse replay has no large dense-state or native resource-estimation step.

LLL accepts bounded square integer bases up to dimension twenty, with integer/rational-size and arithmetic-work guards. These are execution limits, not a proof of efficient recovery for arbitrary instances. No Lean or Coq correspondence proof has been reproduced for this implementation; the [existing formalization map](../shor.md#available-external-formalization) states its separate coverage.

(regev-reproduction)=
## Reproduce, inspect and generate larger circuits
Use the [full public code package](../../assets/generated/openquantum-code.zip) and [locked environment](../../requirements-lock.txt), including the internal arithmetic modules. The individual Python downloads are for inspection and require that package context.

```bash
python scripts/generate_regev_factoring.py --seed 7 --max-batches 8 \
  --output-dir .cache/regev-fresh
pytest tests/test_regev_factoring.py
```

The Python generator separates source materialization from simulation:

```python
from fractions import Fraction
from openquantum.regev_factoring import RegevConfig, build_quantum_sample

cfg = RegevConfig(modulus=143, prime_roots=(2, 3, 5),
                  coordinate_bits=4, gaussian_radius=Fraction(3))
source = build_quantum_sample(cfg, measured=True, reset=True)
# This constructs actual gates; it does not simulate the larger circuit.
```

Source generation is capped at 64 wires and 250,000 recorded primitives; lowering has its own one-million-operation bound. The default generation retains any size-row refusal rather than silently enlarging a bound. Recorded hashes bind the implementation, arithmetic dependencies, generator and lock. A new uncommitted source is identified by file hashes and does not masquerade as the older base commit.

- [Full measured QASM](../../assets/generated/shor/regev/full-trial.qasm)
- [Fixed-Clifford/continuous-rotation QASM](../../assets/generated/shor/regev/clifford-rotation-trial.qasm)
- [Results, all selected lattice vectors and factor certificates](../../assets/generated/shor/regev/results.json)
- [Logical work, error allocations and exclusions](../../assets/generated/shor/regev/resources.json)
- [Implementation source](../../assets/generated/shor/regev/regev_factoring.py), [generation source](../../assets/generated/shor/regev/generate_regev_factoring.py) and [reproduction notes](../../assets/generated/shor/regev/README.md)
- [Companion notebook](../../notebooks/regev_factoring.ipynb)

The original circuit and validator code are MIT licensed. They use [Qiskit 2.6.2](https://github.com/Qiskit/qiskit) (Apache-2.0), [NumPy 2.5.4](https://github.com/numpy/numpy) (BSD-3-Clause) and [Matplotlib 3.11.2](https://github.com/matplotlib/matplotlib) for rendering, under the project lock. Runtime package versions are recorded by the generator. The algorithm reference is Regev's *An Efficient Quantum Factoring Algorithm*; the conventions and recovery rule above use its arXiv version 3 {cite:p}`shor_regev2025`.

```{include} ../../fragments/resources/20261125/shor-regev-surface.md
```

```{include} ../../fragments/resources/20261125/shor-regev-original-procedure-fidelity.md
```

## References

```{bibliography}
```
